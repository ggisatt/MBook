from datetime import datetime

from sqlalchemy import DateTime

# 统一使用不带时区的 DATETIME，与 MySQL 的 CURRENT_TIMESTAMP 行为一致
NaiveDateTime = DateTime


def now() -> datetime:
    """统一的时间来源（服务器本地时间，不带时区）。

    集中一处便于测试时 monkeypatch，也保证所有表的时间口径一致。
    """
    return datetime.now()
