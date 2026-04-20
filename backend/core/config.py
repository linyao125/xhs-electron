from pydantic_settings import BaseSettings
from typing import Optional
import secrets


class Settings(BaseSettings):
    # 应用
    APP_NAME: str = "小红书投流助手"
    DEBUG: bool = False
    SECRET_KEY: str = secrets.token_hex(32)

    # 数据库（云服务器 PostgreSQL）
    POSTGRES_USER: str = "xhs_user"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "xhs_ad"

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # 本地 Ollama（你的本地机器暴露的地址）
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "gemma4"
    # 如果本地机器通过内网穿透/公网访问，改成对应地址
    # OLLAMA_BASE_URL: str = "http://你的本地IP:11434"

    # 密码加密
    ENCRYPTION_KEY: str = ""  # 32字节hex，用于加密账户密码

    # 告警轮询间隔（秒）
    BALANCE_CHECK_INTERVAL: int = 300  # 5分钟

    # 允许的跨域来源
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

    # 字段加密密钥（与账户密码加密用不同的key，增加安全性）
    FIELD_ENCRYPTION_KEY: str = ""

    # IP白名单（逗号分隔，空=不限制）
    ALLOWED_IPS: list[str] = []

    @property
    def ALLOWED_IPS_LIST(self) -> list[str]:
        if isinstance(self.ALLOWED_IPS, str):
            return [ip.strip() for ip in self.ALLOWED_IPS.split(",") if ip.strip()]
        return self.ALLOWED_IPS
