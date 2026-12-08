from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TxType = Literal["expense", "income"]

UUID_PATTERN = (
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
    r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)

MAX_AMOUNT = 99_999_999


class TransactionIn(BaseModel):
    """新建流水的请求体。

    amount 单位为分；client_uuid 由客户端生成，用于幂等。
    """

    type: TxType
    amount: int = Field(gt=0, le=MAX_AMOUNT)
    category_id: int = Field(gt=0)
    occurred_day: date
    note: str | None = Field(default=None, max_length=255)
    tags: list[int] = Field(default_factory=list, max_length=3)
    client_uuid: str = Field(pattern=UUID_PATTERN)


class TransactionUpdate(BaseModel):
    """修改流水，全部可选；tags 传了就整体替换。"""

    type: TxType | None = None
    amount: int | None = Field(default=None, gt=0, le=MAX_AMOUNT)
    category_id: int | None = Field(default=None, gt=0)
    occurred_day: date | None = None
    note: str | None = Field(default=None, max_length=255)
    tags: list[int] | None = Field(default=None, max_length=3)


class CategoryBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    icon: str | None


class TagBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class TransactionOut(BaseModel):
    id: int
    type: str
    amount: int
    occurred_day: date
    note: str | None
    client_uuid: str
    category: CategoryBrief
    tags: list[TagBrief] = Field(default_factory=list)


class TransactionPage(BaseModel):
    """统一的分页响应：游标模式只填 next_cursor，页码模式填 total/page。"""

    items: list[TransactionOut]
    next_cursor: str | None = None
    total: int | None = None
    page: int | None = None
    size: int | None = None
