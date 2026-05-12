from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    TELEGRAM_API_ID: int
    TELEGRAM_API_HASH: str
    TELEGRAM_BOT_TOKEN: str
    AI_API_KEY: str
    ADMIN_USER_ID: int
    GROQ_API_KEY: Optional[str] = None
    # Agar .env da yozilmasa, default qiymat oladi
    DATABASE_URL: str = "sqlite+aiosqlite:///./telegram_monitor.db"
    TESSERACT_CMD: Optional[str] = None

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()