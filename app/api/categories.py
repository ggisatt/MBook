from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.db import get_session
from app.deps import get_current_user
from app.errors import ApiError
from app.models import Category, User
from app.schemas.category import CategoryIn, CategoryOut, CategoryUpdate

router = APIRouter(prefix="/api/categories", tags=["categories"])

MAX_CUSTOM_CATEGORIES = 50


def _is_admin(user: User) -> bool:
    return user.role == "admin"


def _next_sort(session: Session, scope_ids: list[int]) -> int:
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
    if system_only:
        if not _is_admin(current):
            raise ApiError(403, "ADMIN_REQUIRED", "需要管理员权限")
        scope_ids = [0]
    elif user_id is not None:
        if user_id != current.id and not _is_admin(current):
            raise ApiError(403, "ADMIN_REQUIRED", "需要管理员权限")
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
        raise ApiError(422, "CATEGORY_NAME_EMPTY", "分类名不能为空")

    if payload.user_id is not None:
        if not _is_admin(current):
            raise ApiError(403, "CATEGORY_FORBIDDEN", "无权为其他用户创建分类")
        target_user_id = payload.user_id
    else:
        target_user_id = current.id

    scope_ids = [0, target_user_id]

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
            raise ApiError(
                422,
                "CATEGORY_LIMIT_REACHED",
                f"自定义分类已达上限（{MAX_CUSTOM_CATEGORIES} 个），可先归档不用的分类",
            )

    if _name_exists(session, name, payload.type, scope_ids):
        raise ApiError(409, "CATEGORY_NAME_TAKEN", "已存在同名分类")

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
        raise ApiError(409, "CATEGORY_NAME_TAKEN", "已存在同名分类")
    session.refresh(cat)
    return cat


def _get_manageable(session: Session, cid: int, current: User) -> Category:
    cat = session.get(Category, cid)
    if cat is None:
        raise ApiError(404, "CATEGORY_NOT_FOUND", "分类不存在")

    if cat.user_id == 0:
        if not _is_admin(current):
            raise ApiError(403, "CATEGORY_SYSTEM_READONLY", "系统分类不可修改")
        return cat

    if cat.user_id != current.id and not _is_admin(current):
        raise ApiError(404, "CATEGORY_NOT_FOUND", "分类不存在")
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
            raise ApiError(422, "CATEGORY_NAME_EMPTY", "分类名不能为空")
        if _name_exists(session, name, cat.type, [0, cat.user_id], exclude_id=cat.id):
            raise ApiError(409, "CATEGORY_NAME_TAKEN", "已存在同名分类")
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
        raise ApiError(409, "CATEGORY_NAME_TAKEN", "已存在同名分类")
    session.refresh(cat)
    return cat


@router.delete("/{cid}")
def delete_category(
    cid: int,
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> dict:
    """删除分类；被流水引用时降级为归档。"""
    cat = _get_manageable(session, cid, current)

    session.delete(cat)
    try:
        session.commit()
        return {"archived": False}
    except IntegrityError:
        session.rollback()
        cat = session.get(Category, cid)
        if cat is None:
            raise ApiError(404, "CATEGORY_NOT_FOUND", "分类不存在")
        cat.archived = 1
        session.commit()
        return {"archived": True}
