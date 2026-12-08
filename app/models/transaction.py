from datetime import date, datetime

from sqlalchemy import BigInteger, Column, DateTime, String
from sqlmodel import Field, SQLModel

from app.models.base import now


class Transaction(SQLModel, table=True):
    """流水表 transactions（核心业务表）。

    - amount: 单位分，恒为正，方向由 type 决定
    - occurred_day: 发生日期，只到天（统计按此分组）
    - client_uuid: 客户端生成的幂等键，防止弱网重试重复插入
    - deleted_at: 软删除标记，查询需过滤 deleted_at IS NULL
    """

    __tablename__ = "transactions"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    type: str = Field(default="expense")
    amount: int = Field(sa_column=Column(BigInteger, nullable=False))
    category_id: int = Field(index=True)
    occurred_day: date = Field(index=True)
    note: str | None = Field(default=None, max_length=255)
    client_uuid: str = Field(sa_column=Column(String(36), nullable=False))
    created_at: datetime = Field(
        default_factory=now, sa_column=Column(DateTime, nullable=False)
    )
    updated_at: datetime = Field(
        default_factory=now, sa_column=Column(DateTime, nullable=False)
    )
    deleted_at: datetime | None = Field(
        default=None, sa_column=Column(DateTime, nullable=True)
    )
