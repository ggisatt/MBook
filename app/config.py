from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # 忽略 .env 中未声明的键，避免启动即崩
    )

    database_url: str
    jwt_secret: str
    jwt_expire_minutes: int = 10080


settings = Settings()
