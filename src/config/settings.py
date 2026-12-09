"""Environment-backed application settings."""

import os

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


class Settings(BaseModel):
    """Validated application configuration."""

    app_env: str = "development"
    app_name: str = "Industrial Intelligence Hub"
    database_url: str
    migration_database_url: str
    auth_mode: str = "development"
    max_upload_size_mb: int = 20
    default_timezone: str = "UTC"
    log_level: str = "INFO"


settings = Settings(
    app_env=os.getenv("APP_ENV", "development"),
    app_name=os.getenv("APP_NAME", "Industrial Intelligence Hub"),
    database_url=os.environ["DATABASE_URL"],
    migration_database_url=os.environ["MIGRATION_DATABASE_URL"],
    auth_mode=os.getenv("AUTH_MODE", "development"),
    max_upload_size_mb=os.getenv("MAX_UPLOAD_SIZE_MB", "20"),
    default_timezone=os.getenv("DEFAULT_TIMEZONE", "UTC"),
    log_level=os.getenv("LOG_LEVEL", "INFO"),
)
