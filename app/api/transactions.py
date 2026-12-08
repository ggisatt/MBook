from datetime import date, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import bindparam, func, text, tuple_
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.db import get_session
from app.deps import get_current_user
from app.models import Category, Tag, Transaction, User
from app.models.base import now
from app.schemas.transaction import (
    CategoryBrief,
    TagBrief,
    TransactionIn,
    TransactionOut,
    TransactionPage,
    TransactionUpdate,
)

router = APIRouter(prefix="/api/transactions", tags=["transactions"])

MAX_TAGS_PER_TX = 3
MIN_DAY = date(2000, 1, 1)
MAX_LIMIT = 100
DEFAULT_LIMIT = 20


# ---------------------------------------------------------------- 校验工具


def _check_day(day: date) -> None:
    if day < MIN_DAY:
        raise HTTPException(status_code=422, detail="日期不能早于 2000-01-01")
    if day > date.today() + timedelta(days=1):
        raise HTTPException(status_code=422, detail="不能记录未来的日期")


def _check_category(session: Session, category_id: int, tx_type: str) -> Category:
    cat = session.get(Category, category_id)
    if cat is None or cat.archived == 1:
        raise HTTPException(status_code=422, detail="分类无效")
    if cat.type != tx_type:
        raise HTTPException(status_code=422, detail="分类与收支类型不符")
    return cat


def _check_tags(session: Session, tag_ids: list[int], user: User) -> list[int]:
    ids = list(dict.fromkeys(tag_ids))  # 去重且保持顺序
    if len(ids) > MAX_TAGS_PER_TX:
        raise HTTPException(
            status_code=422,
            detail=f"每条流水最多 {MAX_TAGS_PER_TX} 个标签",
        )
    if not ids:
        return []
    found = session.exec(
        select(Tag.id).where(Tag.id.in_(ids), Tag.user_id == user.id)
    ).all()
    if len(found) != len(ids):
        raise HTTPException(status_code=422, detail="标签无效或不属于当前用户")
    return ids


def _load_tags(session: Session, tx_ids: list[int]) -> dict[int, list[TagBrief]]:
    if not tx_ids:
        return {}
    stmt = text(
        "SELECT tt.transaction_id, tg.id, tg.name "
        "FROM transaction_tags tt JOIN tags tg ON tg.id = tt.tag_id "
        "WHERE tt.transaction_id IN :ids ORDER BY tg.id"
    ).bindparams(bindparam("ids", expanding=True))
    rows = session.execute(stmt, {"ids": tx_ids}).all()
    result: dict[int, list[TagBrief]] = {}
    for tx_id, tag_id, name in rows:
        result.setdefault(tx_id, []).append(TagBrief(id=tag_id, name=name))
    return result


def _serialize(
    session: Session, txs: list[Transaction]
) -> list[TransactionOut]:
    if not txs:
        return []
    cat_ids = {t.category_id for t in txs}
    cats = {
        c.id: c
        for c in session.exec(select(Category).where(Category.id.in_(cat_ids))).all()
    }
    tag_map = _load_tags(session, [t.id for t in txs])

    items: list[TransactionOut] = []
    for t in txs:
        cat = cats.get(t.category_id)
        items.append(
            TransactionOut(
                id=t.id,
                type=t.type,
                amount=t.amount,
                occurred_day=t.occurred_day,
                note=t.note,
                client_uuid=t.client_uuid,
                category=CategoryBrief(
                    id=cat.id if cat else 0,
                    name=cat.name if cat else "未知分类",
                    icon=cat.icon if cat else None,
                ),
                tags=tag_map.get(t.id, []),
            )
        )
    return items


def _encode_cursor(tx: Transaction, sort: str) -> str:
    if sort == "amount":
        return f"{tx.amount}_{tx.id}"
    return f"{tx.occurred_day.isoformat()}_{tx.id}"


def _decode_cursor(cursor: str, sort: str) -> tuple:
    try:
        left, right = cursor.rsplit("_", 1)
        tx_id = int(right)
        if sort == "amount":
            return int(left), tx_id
        return date.fromisoformat(left), tx_id
    except Exception:
        raise HTTPException(status_code=400, detail="cursor 无效")


def _month_range(month: str) -> tuple[date, date]:
    try:
        year, mon = month.split("-")
        y, m = int(year), int(mon)
        start = date(y, m, 1)
        end = date(y + (m == 12), (m % 12) + 1, 1) - timedelta(days=1)
    except Exception:
        raise HTTPException(status_code=422, detail="month 格式应为 YYYY-MM")
    return start, end


# ---------------------------------------------------------------- 接口


@router.get("", response_model=TransactionPage)
def list_transactions(
    month: str | None = Query(default=None),
    from_day: date | None = Query(default=None),
    to_day: date | None = Query(default=None),
    type: Literal["expense", "income"] | None = Query(default=None),
    category_id: int | None = Query(default=None, gt=0),
    tag_id: int | None = Query(default=None, gt=0),
    q: str | None = Query(default=None, max_length=64),
    min_amount: int | None = Query(default=None, ge=0),
    max_amount: int | None = Query(default=None, ge=0),
    sort: Literal["date", "amount"] = Query(default="date"),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    cursor: str | None = Query(default=None),
    page: int | None = Query(default=None, ge=1),
    size: int | None = Query(default=None, ge=1, le=MAX_LIMIT),
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> TransactionPage:
    """流水列表：游标分页（默认）或页码分页（传 page）。"""
    conds = [
        Transaction.user_id == current.id,
        Transaction.deleted_at.is_(None),
    ]

    if month is not None:
        start, end = _month_range(month)
        conds.append(Transaction.occurred_day >= start)
        conds.append(Transaction.occurred_day <= end)
    else:
        if from_day is not None:
            conds.append(Transaction.occurred_day >= from_day)
        if to_day is not None:
            conds.append(Transaction.occurred_day <= to_day)

    if type is not None:
        conds.append(Transaction.type == type)
    if category_id is not None:
        conds.append(Transaction.category_id == category_id)
    if tag_id is not None:
        conds.append(
            text(
                "EXISTS (SELECT 1 FROM transaction_tags tt "
                "WHERE tt.transaction_id = transactions.id AND tt.tag_id = :tag_id)"
            ).bindparams(tag_id=tag_id)
        )
    if q:
        conds.append(Transaction.note.like(f"%{q}%"))
    if min_amount is not None:
        conds.append(Transaction.amount >= min_amount)
    if max_amount is not None:
        conds.append(Transaction.amount <= max_amount)

    order_cols = (
        [Transaction.amount.desc(), Transaction.id.desc()]
        if sort == "amount"
        else [Transaction.occurred_day.desc(), Transaction.id.desc()]
    )

    # 页码模式
    if page is not None:
        page_size = size or limit
        total = session.exec(
            select(func.count()).select_from(Transaction).where(*conds)
        ).one()
        rows = session.exec(
            select(Transaction)
            .where(*conds)
            .order_by(*order_cols)
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return TransactionPage(
            items=_serialize(session, list(rows)),
            total=total,
            page=page,
            size=page_size,
        )

    # 游标模式
    if cursor is not None:
        if sort == "amount":
            amount, tx_id = _decode_cursor(cursor, "amount")
            conds.append(
                tuple_(Transaction.amount, Transaction.id) < (amount, tx_id)
            )
        else:
            day, tx_id = _decode_cursor(cursor, "date")
            conds.append(
                tuple_(Transaction.occurred_day, Transaction.id) < (day, tx_id)
            )

    page_size = size or limit
    rows = list(
        session.exec(
            select(Transaction).where(*conds).order_by(*order_cols).limit(page_size + 1)
        ).all()
    )

    has_more = len(rows) > page_size
    rows = rows[:page_size]
    next_cursor = _encode_cursor(rows[-1], sort) if has_more and rows else None

    return TransactionPage(
        items=_serialize(session, rows),
        next_cursor=next_cursor,
        size=page_size,
    )


@router.get("/{tid}", response_model=TransactionOut)
def get_transaction(
    tid: int,
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> TransactionOut:
    tx = session.get(Transaction, tid)
    if tx is None or tx.user_id != current.id or tx.deleted_at is not None:
        raise HTTPException(status_code=404, detail="流水不存在")
    return _serialize(session, [tx])[0]


@router.post("", response_model=TransactionOut)
def create_transaction(
    payload: TransactionIn,
    response: Response,
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """新建流水。

    幂等：client_uuid 已存在时直接返回已有记录（200），
    新建成功返回 201。
    """
    existing = session.exec(
        select(Transaction).where(
            Transaction.client_uuid == payload.client_uuid,
            Transaction.user_id == current.id,
        )
    ).first()
    if existing is not None:
        response.status_code = status.HTTP_200_OK
        return _serialize(session, [existing])[0]

    _check_day(payload.occurred_day)
    _check_category(session, payload.category_id, payload.type)
    tag_ids = _check_tags(session, payload.tags, current)

    note = payload.note.strip() if payload.note else None
    if note == "":
        note = None

    tx = Transaction(
        user_id=current.id,
        type=payload.type,
        amount=payload.amount,
        category_id=payload.category_id,
        occurred_day=payload.occurred_day,
        note=note,
        client_uuid=payload.client_uuid,
    )
    session.add(tx)
    try:
        session.flush()
        for tag_id in tag_ids:
            session.execute(
                text(
                    "INSERT INTO transaction_tags (transaction_id, tag_id) "
                    "VALUES (:tx, :tag)"
                ),
                {"tx": tx.id, "tag": tag_id},
            )
        session.commit()
    except IntegrityError:
        session.rollback()
        # 并发下另一请求先插入了同一 client_uuid
        existing = session.exec(
            select(Transaction).where(Transaction.client_uuid == payload.client_uuid)
        ).first()
        if existing is not None:
            response.status_code = status.HTTP_200_OK
            return _serialize(session, [existing])[0]
        raise HTTPException(status_code=409, detail="流水创建失败")
    session.refresh(tx)
    response.status_code = status.HTTP_201_CREATED
    return _serialize(session, [tx])[0]


@router.patch("/{tid}", response_model=TransactionOut)
def update_transaction(
    tid: int,
    payload: TransactionUpdate,
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> TransactionOut:
    tx = session.get(Transaction, tid)
    if tx is None or tx.user_id != current.id or tx.deleted_at is not None:
        raise HTTPException(status_code=404, detail="流水不存在")

    new_type = payload.type or tx.type

    if payload.type is not None:
        tx.type = payload.type
    if payload.amount is not None:
        tx.amount = payload.amount
    if payload.occurred_day is not None:
        _check_day(payload.occurred_day)
        tx.occurred_day = payload.occurred_day
    if payload.note is not None:
        note = payload.note.strip()
        tx.note = note or None

    if payload.category_id is not None:
        _check_category(session, payload.category_id, new_type)
        tx.category_id = payload.category_id
    elif payload.type is not None:
        # 只改类型时，原分类必须与新类型匹配
        _check_category(session, tx.category_id, new_type)

    if payload.tags is not None:
        tag_ids = _check_tags(session, payload.tags, current)
        session.execute(
            text("DELETE FROM transaction_tags WHERE transaction_id = :tx"),
            {"tx": tx.id},
        )
        for tag_id in tag_ids:
            session.execute(
                text(
                    "INSERT INTO transaction_tags (transaction_id, tag_id) "
                    "VALUES (:tx, :tag)"
                ),
                {"tx": tx.id, "tag": tag_id},
            )

    session.commit()
    session.refresh(tx)
    return _serialize(session, [tx])[0]


@router.delete("/{tid}")
def delete_transaction(
    tid: int,
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> dict:
    """软删除流水，重复删除仍返回 200（幂等）。"""
    tx = session.get(Transaction, tid)
    if tx is None or tx.user_id != current.id:
        raise HTTPException(status_code=404, detail="流水不存在")

    if tx.deleted_at is None:
        tx.deleted_at = now()
        session.commit()
    return {"deleted": True}
