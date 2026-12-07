"""数据模型包（SQLModel 表映射）。

职责
----
只描述数据库表结构，不含业务逻辑、不做校验、不发请求。

拆分原则
--------
一张表一个文件：

    base.py         公共工具（时间来源）
    user.py         users
    category.py     categories
    tag.py          tags
    transaction.py  transactions

新增表时
--------
1. 新建文件，定义 `class Xxx(SQLModel, table=True)`
2. 在下方 import 并加入 `__all__`
3. 生成迁移：alembic revision --autogenerate -m "add xxx"

为什么必须在这里 import
----------------------
SQLModel 依赖 import 副作用把表注册到 `SQLModel.metadata`。
若某个模型未被导入，建表/自动迁移会漏掉它。
"""

from app.models.base import now
from app.models.category import Category
from app.models.tag import Tag
from app.models.transaction import Transaction
from app.models.user import User

__all__ = [
    "now",
    "User",
    "Category",
    "Tag",
    "Transaction",
]
