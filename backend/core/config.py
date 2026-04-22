from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    APP_NAME: str = "小红书投流助手"
    DEBUG: bool = False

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
            f"?ssl=disable"
        )

    ENCRYPTION_KEY: str = ""
    FIELD_ENCRYPTION_KEY: str = ""
    ALLOWED_IPS: str = ""
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "gemma3:4b"
    BALANCE_CHECK_INTERVAL: int = 300
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"
    SCREENSHOT_DIR: str = ""

    @property
    def ALLOWED_IPS_LIST(self) -> list:
        if not self.ALLOWED_IPS:
            return []
        return [ip.strip() for ip in self.ALLOWED_IPS.split(",") if ip.strip()]

    @property
    def CORS_ORIGINS_LIST(self) -> list:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    class Config:
        env_file = "backend/.env"
        env_file_encoding = "utf-8"


settings = Settings()
