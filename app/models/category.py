from datetime import datetime

from sqlalchemy import Column, DateTime, String
from sqlmodel import Field, SQLModel

from app.models.base import now


class Category(SQLModel, table=True):
    """分类表 categories。

    - user_id = 0 表示系统预置分类（所有用户可见）
    - user_id > 0 表示该用户自建的私有分类
    - type: expense / income，和流水保持一致
    - archived: 1=停用，历史流水仍可引用
    - sort: 显示顺序，用 10/20/30 留间隔便于插入
    """

    __tablename__ = "categories"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(default=0, index=True)
    name: str = Field(sa_column=Column(String(32), nullable=False))
    type: str = Field(default="expense")
    icon: str | None = Field(default=None, max_length=32)
    sort: int = Field(default=0)
    archived: int = Field(default=0)
    created_at: datetime = Field(
        default_factory=now, sa_column=Column(DateTime, nullable=False)
    )
    updated_at: datetime = Field(
        default_factory=now, sa_column=Column(DateTime, nullable=False)
    )
