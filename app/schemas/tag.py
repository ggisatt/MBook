from datetime import date

from pydantic import BaseModel, Field


class TagIn(BaseModel):
    """新建标签的请求体。"""

    name: str = Field(min_length=1, max_length=32)


class TagOut(BaseModel):
    """标签输出。

    usage_count / last_used_day 由 v_tag_usage 视图算出，
    客户端可用 last_used_day 做「最近使用」排序。
    """

    id: int
    name: str
    usage_count: int = 0
    last_used_day: date | None = None
