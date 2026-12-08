from pydantic import BaseModel, Field


class CategoryStat(BaseModel):
    """某一分类在某个月内的合计。ratio 为占同类型总额的比例（0-1）。"""

    category_id: int
    name: str
    icon: str | None
    total: int
    count: int
    ratio: float


class MonthlyStats(BaseModel):
    month: str
    expense_total: int
    income_total: int
    balance: int = Field(description="收入 - 支出，可能为负")
    expense_by_category: list[CategoryStat]
    income_by_category: list[CategoryStat]


class TrendPoint(BaseModel):
    month: str
    expense: int
    income: int


class TrendOut(BaseModel):
    items: list[TrendPoint]
