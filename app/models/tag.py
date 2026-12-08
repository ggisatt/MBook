from datetime import datetime

from sqlalchemy import Column, DateTime, String
from sqlmodel import Field, SQLModel

from app.models.base import now


class Tag(SQLModel, table=True):
    """标签表 tags。

    - 按用户隔离，不同用户可同名
    - 与流水通过 transaction_tags 多对多关联
    - 删除标签时会级联清除关联行，流水本身不受影响
    """

    __tablename__ = "tags"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    name: str = Field(sa_column=Column(String(32), nullable=False))
    created_at: datetime = Field(
        default_factory=now, sa_column=Column(DateTime, nullable=False)
    )
    updated_at: datetime = Field(
        default_factory=now, sa_column=Column(DateTime, nullable=False)
    )
