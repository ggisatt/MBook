from datetime import datetime

from sqlalchemy import Column, DateTime, String
from sqlmodel import Field, SQLModel

from app.models.base import now


class User(SQLModel, table=True):
    """用户表 users。

    - email 为登录凭证，唯一，应用层统一小写存储
    - password_hash 存 argon2id 摘要，禁止明文
    - status: 1=正常 0=禁用（不物理删除用户，保护其流水数据）
    - role: 'admin' 可管理系统分类及所有用户分类；'user' 只能管自己的
    """

    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(sa_column=Column(String(255), nullable=False))
    password_hash: str = Field(sa_column=Column(String(255), nullable=False))
    username: str = Field(sa_column=Column(String(32), nullable=False))
    status: int = Field(default=1)
    role: str = Field(default="user", max_length=16)
    created_at: datetime = Field(
        default_factory=now, sa_column=Column(DateTime, nullable=False)
    )
    updated_at: datetime = Field(
        default_factory=now, sa_column=Column(DateTime, nullable=False)
    )
