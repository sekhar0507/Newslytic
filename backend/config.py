"""
Newslytic – centralised configuration loaded from environment variables.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Newslytic"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # MongoDB
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "newslytic"

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"

    # News APIs
    NEWSAPI_KEY: str = ""
    GNEWS_API_KEY: str = ""

    # AI Models
    SUMMARIZER_MODEL: str = "facebook/bart-large-cnn"
    CLASSIFIER_MODEL: str = "distilbert-base-uncased"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    DUPLICATE_THRESHOLD: float = 0.85
    SUMMARY_MAX_LENGTH: int = 160
    SUMMARY_MIN_LENGTH: int = 80

    # JWT Auth
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day

    # TTS
    TTS_OUTPUT_DIR: str = "audio_files"

    # OTP / SMTP
    OTP_EXPIRY_MINUTES: int = 5
    OTP_RESEND_LIMIT: int = 3
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
