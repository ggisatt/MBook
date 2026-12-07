from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.config import settings

ALGORITHM = "HS256"

_password_hasher = PasswordHash.recommended()

# 用于登录失败时消耗等量时间，避免通过响应时间判断邮箱是否存在
_DUMMY_HASH = _password_hasher.hash("mbook-dummy-password")


def hash_password(raw: str) -> str:
    return _password_hasher.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    try:
        return _password_hasher.verify(raw, hashed)
    except Exception:
        return False


def burn_time() -> None:
    """执行一次无意义的哈希校验，用于抹平时序差异。"""
    verify_password("wrong-password", _DUMMY_HASH)


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
        return int(payload["sub"])
    except Exception:
        return None
