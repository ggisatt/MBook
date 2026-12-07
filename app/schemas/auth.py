from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterIn(BaseModel):
    """注册请求体。username 可省略，服务端会自动生成。"""

    email: str = Field(pattern=EMAIL_PATTERN, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    username: str | None = Field(default=None, max_length=32)


class LoginIn(BaseModel):
    """登录请求体。"""

    email: str = Field(pattern=EMAIL_PATTERN, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    """登录成功后的响应。expires_in 单位为秒。"""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserOut(BaseModel):
    """对外暴露的用户信息，不含 password_hash。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str
    status: int
    created_at: datetime
