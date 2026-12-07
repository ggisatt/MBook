from datetime import datetime


def now() -> datetime:
    """统一的时间来源。

    集中一处便于测试时 monkeypatch，也保证 created_at / updated_at
    使用同一个时区（当前为服务器本地时间）。
    """
    return datetime.now()
