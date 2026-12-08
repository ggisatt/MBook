from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, text
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.db import get_session
from app.deps import get_current_user
from app.models import Tag, User
from app.schemas.tag import TagIn, TagOut

router = APIRouter(prefix="/api/tags", tags=["tags"])

# 每个用户最多可创建的标签数量
MAX_TAGS_PER_USER = 100

# 复用 v_tag_usage 视图：带上使用次数与最近使用日期
_LIST_SQL = text(
    """
    SELECT id, name, usage_count, last_used_day
    FROM v_tag_usage
    WHERE user_id = :uid
    ORDER BY last_used_day IS NULL, last_used_day DESC, name
    """
)


@router.get("", response_model=list[TagOut])
def list_tags(
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> list[TagOut]:
    """列出自己的标签，最近使用过的排在前面，未使用过的排最后。"""
    rows = session.execute(_LIST_SQL, {"uid": current.id}).all()
    return [
        TagOut(id=r[0], name=r[1], usage_count=r[2], last_used_day=r[3])
        for r in rows
    ]


@router.post("", response_model=TagOut, status_code=status.HTTP_201_CREATED)
def create_tag(
    payload: TagIn,
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> TagOut:
    """新建标签。同一用户下不允许重名。"""
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="标签名不能为空")

    exists = session.exec(
        select(Tag.id).where(Tag.user_id == current.id, Tag.name == name)
    ).first()
    if exists:
        raise HTTPException(status_code=409, detail="已存在同名标签")

    count = session.exec(
        select(func.count())
        .select_from(Tag)
        .where(Tag.user_id == current.id)
    ).one()
    if count >= MAX_TAGS_PER_USER:
        raise HTTPException(
            status_code=422,
            detail=f"标签数量已达上限（{MAX_TAGS_PER_USER} 个）",
        )

    tag = Tag(user_id=current.id, name=name)
    session.add(tag)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="已存在同名标签")
    session.refresh(tag)

    return TagOut(id=tag.id, name=tag.name, usage_count=0, last_used_day=None)


@router.delete("/{tid}")
def delete_tag(
    tid: int,
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> dict:
    """删除自己的标签。

    关联表 transaction_tags 上的 ON DELETE CASCADE 会自动清理关联行，
    流水本身不受影响。
    """
    tag = session.get(Tag, tid)
    if tag is None or tag.user_id != current.id:
        raise HTTPException(status_code=404, detail="标签不存在")

    session.delete(tag)
    session.commit()
    return {"deleted": True}
