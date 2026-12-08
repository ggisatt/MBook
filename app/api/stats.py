from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlmodel import Session, select

from app.db import get_session
from app.deps import get_current_user
from app.errors import ApiError
from app.models import Category, User
from app.schemas.stats import CategoryStat, MonthlyStats, TrendOut, TrendPoint

router = APIRouter(prefix="/api/stats", tags=["stats"])

MAX_TREND_MONTHS = 24

_MONTHLY_SQL = text(
    """
    SELECT type, category_id, category_name, tx_count, total_amount
    FROM v_monthly_summary
    WHERE user_id = :uid AND month = :month
    ORDER BY total_amount DESC
    """
)

_TREND_SQL = text(
    """
    SELECT month, type, SUM(total_amount) AS total
    FROM v_monthly_summary
    WHERE user_id = :uid AND month BETWEEN :start AND :end
    GROUP BY month, type
    """
)


def _parse_month(month: str) -> tuple[int, int]:
    try:
        year_s, mon_s = month.split("-")
        y, m = int(year_s), int(mon_s)
        if not (1 <= m <= 12) or not (2000 <= y <= 2100):
            raise ValueError
        return y, m
    except Exception:
        raise ApiError(422, "MONTH_FORMAT_INVALID", "month 格式应为 YYYY-MM")


def _month_str(y: int, m: int) -> str:
    return f"{y:04d}-{m:02d}"


def _shift_month(y: int, m: int, delta: int) -> tuple[int, int]:
    index = y * 12 + (m - 1) + delta
    return index // 12, index % 12 + 1


def _icons(session: Session, ids: set[int]) -> dict[int, str | None]:
    if not ids:
        return {}
    rows = session.exec(
        select(Category.id, Category.icon).where(Category.id.in_(ids))
    ).all()
    return {cid: icon for cid, icon in rows}


def _build(
    rows, ctype: str, icon_map: dict[int, str | None]
) -> tuple[int, list[CategoryStat]]:
    picked = [r for r in rows if r[0] == ctype]
    total = sum(int(r[4]) for r in picked)
    stats = [
        CategoryStat(
            category_id=r[1],
            name=r[2],
            icon=icon_map.get(r[1]),
            total=int(r[4]),
            count=int(r[3]),
            ratio=round(int(r[4]) / total, 4) if total else 0.0,
        )
        for r in picked
    ]
    return total, stats


@router.get("/monthly", response_model=MonthlyStats)
def monthly_stats(
    month: str | None = Query(default=None, description="YYYY-MM，默认本月"),
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> MonthlyStats:
    """某个月的收支合计与分类构成。数据来自 v_monthly_summary 视图。"""
    if month is None:
        today = date.today()
        month = _month_str(today.year, today.month)
    _parse_month(month)

    rows = session.execute(_MONTHLY_SQL, {"uid": current.id, "month": month}).all()
    icon_map = _icons(session, {r[1] for r in rows})

    expense_total, expense_stats = _build(rows, "expense", icon_map)
    income_total, income_stats = _build(rows, "income", icon_map)

    return MonthlyStats(
        month=month,
        expense_total=expense_total,
        income_total=income_total,
        balance=income_total - expense_total,
        expense_by_category=expense_stats,
        income_by_category=income_stats,
    )


@router.get("/trend", response_model=TrendOut)
def trend(
    months: int = Query(default=6, ge=1, le=MAX_TREND_MONTHS),
    end_month: str | None = Query(default=None, description="YYYY-MM，默认本月"),
    current: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> TrendOut:
    """近 N 个月的收支趋势，按月份升序返回，缺失月份补 0。"""
    if end_month is None:
        today = date.today()
        ey, em = today.year, today.month
    else:
        ey, em = _parse_month(end_month)

    keys: list[str] = []
    for offset in range(months - 1, -1, -1):
        y, m = _shift_month(ey, em, -offset)
        keys.append(_month_str(y, m))

    rows = session.execute(
        _TREND_SQL, {"uid": current.id, "start": keys[0], "end": keys[-1]}
    ).all()

    bucket: dict[str, dict[str, int]] = {k: {"expense": 0, "income": 0} for k in keys}
    for month, ctype, total in rows:
        if month in bucket and ctype in ("expense", "income"):
            bucket[month][ctype] = int(total)

    return TrendOut(
        items=[
            TrendPoint(
                month=k,
                expense=bucket[k]["expense"],
                income=bucket[k]["income"],
            )
            for k in keys
        ]
    )
