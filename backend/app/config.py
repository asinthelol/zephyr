"""
Configuration settings for Zephyr Analytics Backend
"""

from typing import List
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    model_config = SettingsConfigDict(
        env_file=ENV_PATH,
        env_file_encoding="utf-8",
        case_sensitive=True,
    )
    
    # App Settings
    APP_NAME: str = "Zephyr Analytics"
    DEBUG: bool = False
    
    # Database (defaults to this if not in env)
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/test"
    
    # Allowed Origins
    CORS_ORIGINS: List[str] = ["*"]

    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"

    # Admin API key for dashboard and management endpoints.
    # Must be at least 32 characters long.
    # Generate a key with:
    # python -c "import secrets; print(secrets.token_urlsafe(32))"
    ADMIN_API_KEY: str = ""
    
    # API
    API_PREFIX: str = "/api"

settings = Settings()
