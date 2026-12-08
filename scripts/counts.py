"""快速查看各表行数，便于冒烟测试后核对数据是否干净。"""
import sqlalchemy as sa

from app.db import engine

TABLES = (
    "users",
    "categories",
    "tags",
    "transactions",
    "transaction_tags",
    "schema_version",
)

with engine.connect() as conn:
    for name in TABLES:
        count = conn.execute(sa.text(f"SELECT COUNT(*) FROM {name}")).scalar()
        print(f"{name:18} {count}")
