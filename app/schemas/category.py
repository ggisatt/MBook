from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CategoryType = Literal["expense", "income"]

# icon 只允许小写字母、数字、下划线，长度 1-32
ICON_PATTERN = r"^[a-z0-9_]{1,32}$"


class CategoryIn(BaseModel):
    """新建分类的请求体。

    user_id 只允许管理员传：
      省略   -> 自己
      0      -> 系统分类
      其它   -> 指定用户的私有分类
    """

    name: str = Field(min_length=1, max_length=32)
    type: CategoryType
    icon: str | None = Field(default=None, pattern=ICON_PATTERN)
    sort: int | None = Field(default=None, ge=0)
    user_id: int | None = Field(default=None, ge=0)


class CategoryUpdate(BaseModel):
    """修改分类的请求体，全部可选。"""

    name: str | None = Field(default=None, min_length=1, max_length=32)
    icon: str | None = Field(default=None, pattern=ICON_PATTERN)
    sort: int | None = Field(default=None, ge=0)
    archived: int | None = Field(default=None, ge=0, le=1)


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    type: str
    icon: str | None
    sort: int
    archived: int
