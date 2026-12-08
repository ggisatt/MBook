from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.db import get_session
from app.deps import get_current_user
from app.models import Category, User
from app.schemas.category import CategoryIn, CategoryOut, CategoryUpdate

router = APIRouter(prefix="/api/categories", tags=["categories"])

# 每个用户最多可拥有的「未归档」自定义分类数量
MAX_CUSTOM_CATEGORIES = 50


def _is_admin(user: User) -> bool:
    return user.role == "admin"


def _next_sort(session: Session, scope_ids: list[int]) -> int:
    """取当前可见范围内最大的 sort，再加 10，保证新项排在最后。"""
    current = session.exec(
        select(func.max(Category.sort)).where(Category.user_id.in_(scope_ids))
    ).one()
    return (current or 0) + 10


def _name_exists(
    session: Session,
    name: str,
    ctype: str,
    scope_ids: list[int],
    exclude_id: int | None = None,
) -> bool:
    stmt = select(Category.id).where(
        Category.type == ctype,
        Category.name == name,
        Category.user_id.in_(scope_ids),
    )
    if exclude_id is not None:
        stmt = stmt.where(Category.id != exclude_id)
    return session.exec(stmt).first() is not None


@router.get("", response_model=list[CategoryOut])
def list_categories(
    type: Literal["expense", "income"] | None = Query(default=None),
    user_id: int | None = Query(default=None, ge=0),
    system_only: bool = Query(default=False),
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[Category]:
    """列出可见分类：系统分类 + 指定用户（默认自己）的私有分类。

    管理员可通过 user_id 查看任意用户的分类，或用 system_only 只看系统分类。
    """
    if system_only:
        if not _is_admin(current):
            raise HTTPException(status_code=403, detail="需要管理员权限")
        scope_ids = [0]
    elif user_id is not None:
        if user_id != current.id and not _is_admin(current):
            raise HTTPException(status_code=403, detail="需要管理员权限")
        scope_ids = [0, user_id]
    else:
        scope_ids = [0, current.id]

    stmt = (
        select(Category)
        .where(
            Category.user_id.in_(scope_ids),
            Category.archived == 0,
        )
        .order_by(Category.sort, Category.id)
    )
    if type is not None:
        stmt = stmt.where(Category.type == type)

    return list(session.exec(stmt).all())


@router.post("", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryIn,
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Category:
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="分类名不能为空")

    # 决定归属
    if payload.user_id is not None:
        if not _is_admin(current):
            raise HTTPException(status_code=403, detail="无权为其他用户创建分类")
        target_user_id = payload.user_id
    else:
        target_user_id = current.id

    scope_ids = [0, target_user_id]

    # 数量上限（只算未归档的自定义分类，不含系统分类）
    if target_user_id != 0:
        count = session.exec(
            select(func.count())
            .select_from(Category)
            .where(
                Category.user_id == target_user_id,
                Category.archived == 0,
            )
        ).one()
        if count >= MAX_CUSTOM_CATEGORIES:
            raise HTTPException(
                status_code=422,
                detail=f"自定义分类已达上限（{MAX_CUSTOM_CATEGORIES} 个），可先归档不用的分类",
            )

    if _name_exists(session, name, payload.type, scope_ids):
        raise HTTPException(status_code=409, detail="已存在同名分类")

    sort = payload.sort
    if sort is None:
        sort = _next_sort(session, scope_ids)

    cat = Category(
        user_id=target_user_id,
        name=name,
        type=payload.type,
        icon=payload.icon,
        sort=sort,
        archived=0,
    )
    session.add(cat)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="已存在同名分类")
    session.refresh(cat)
    return cat


def _get_manageable(session: Session, cid: int, current: User) -> Category:
    """取出分类并校验管理权限。

    - 不存在       -> 404
    - 别人的分类   -> 404（不暴露存在性）
    - 系统分类     -> 仅管理员可管理，否则 403
    """
    cat = session.get(Category, cid)
    if cat is None:
        raise HTTPException(status_code=404, detail="分类不存在")

    if cat.user_id == 0:
        if not _is_admin(current):
            raise HTTPException(status_code=403, detail="系统分类不可修改")
        return cat

    if cat.user_id != current.id and not _is_admin(current):
        raise HTTPException(status_code=404, detail="分类不存在")
    return cat


@router.patch("/{cid}", response_model=CategoryOut)
def update_category(
    cid: int,
    payload: CategoryUpdate,
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> Category:
    cat = _get_manageable(session, cid, current)

    if payload.name is not None:
        name = payload.name.strip()
        if not name:
            raise HTTPException(status_code=422, detail="分类名不能为空")
        if _name_exists(
            session,
            name,
            cat.type,
            [0, cat.user_id],
            exclude_id=cat.id,
        ):
            raise HTTPException(status_code=409, detail="已存在同名分类")
        cat.name = name

    if payload.icon is not None:
        cat.icon = payload.icon
    if payload.sort is not None:
        cat.sort = payload.sort
    if payload.archived is not None:
        cat.archived = payload.archived

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="已存在同名分类")
    session.refresh(cat)
    return cat


@router.delete("/{cid}")
def delete_category(
    cid: int,
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> dict:
    """删除分类。

    被流水引用时无法物理删除（外键 RESTRICT），自动降级为归档。
    返回 {"archived": true} 表示只是停用，{"archived": false} 表示已删除。
    """
    cat = _get_manageable(session, cid, current)

    session.delete(cat)
    try:
        session.commit()
        return {"archived": False}
    except IntegrityError:
        session.rollback()
        cat = session.get(Category, cid)
        if cat is None:
            raise HTTPException(status_code=404, detail="分类不存在")
        cat.archived = 1
        session.commit()
        return {"archived": True}
