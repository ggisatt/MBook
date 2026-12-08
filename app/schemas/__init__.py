"""接口的输入输出模型包（Pydantic）。

与 models 的区别
-----------------
models  对应数据库列，包含 password_hash 等内部字段；
schemas 对应 JSON 契约，只暴露允许客户端看到的内容。

拆分原则
--------
按业务域分文件，与 api/ 下的路由一一对应：

    auth.py         认证：注册 / 登录 / 用户信息
    category.py     分类：新建 / 修改 / 输出
    tag.py          标签：新建 / 输出
    transaction.py  流水：新建 / 修改 / 输出 / 分页
    stats.py        统计：月度构成 / 趋势

新增接口时
----------
1. 在本目录新建或补充对应文件
2. 在下方 import 并加入 `__all__`
"""

from app.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut
from app.schemas.category import CategoryIn, CategoryOut, CategoryUpdate
from app.schemas.stats import CategoryStat, MonthlyStats, TrendOut, TrendPoint
from app.schemas.tag import TagIn, TagOut
from app.schemas.transaction import (
    CategoryBrief,
    TagBrief,
    TransactionIn,
    TransactionOut,
    TransactionPage,
    TransactionUpdate,
)

__all__ = [
    # auth
    "RegisterIn",
    "LoginIn",
    "TokenOut",
    "UserOut",
    # category
    "CategoryIn",
    "CategoryUpdate",
    "CategoryOut",
    # tag
    "TagIn",
    "TagOut",
    # transaction
    "TransactionIn",
    "TransactionUpdate",
    "TransactionOut",
    "TransactionPage",
    "CategoryBrief",
    "TagBrief",
    # stats
    "MonthlyStats",
    "CategoryStat",
    "TrendOut",
    "TrendPoint",
]
