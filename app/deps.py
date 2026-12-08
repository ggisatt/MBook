from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session

from app.db import get_session
from app.errors import ApiError
from app.models import User
from app.security import decode_token

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    session: Session = Depends(get_session),
) -> User:
    """从 Authorization: Bearer <token> 解析出当前用户。"""
    if creds is None:
        raise ApiError(401, "TOKEN_MISSING", "未提供访问令牌", {"WWW-Authenticate": "Bearer"})

    user_id = decode_token(creds.credentials)
    if user_id is None:
        raise ApiError(
            401, "TOKEN_INVALID", "登录已过期，请重新登录", {"WWW-Authenticate": "Bearer"}
        )

    user = session.get(User, user_id)
    if user is None or user.status != 1:
        raise ApiError(401, "ACCOUNT_UNAVAILABLE", "账号不存在或已被禁用")

    return user


def get_current_admin(user: User = Depends(get_current_user)) -> User:
    """要求当前用户是管理员。"""
    if user.role != "admin":
        raise ApiError(403, "ADMIN_REQUIRED", "需要管理员权限")
    return user
