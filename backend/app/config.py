from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    APP_NAME: str = "SafeNet API"
    APP_ENV: str = "development"
    DEBUG: bool = True

    JWT_SECRET_KEY: str = "dev-insecure-change-me-in-production-safenet-2026"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'safenet.db').as_posix()}"

    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"

    MAX_IMAGE_SIZE_MB: int = 10
    MAX_VIDEO_SIZE_MB: int = 50
    MAX_VIDEO_DURATION_SECONDS: int = 60
    VIDEO_FRAME_INTERVAL_SECONDS: int = 1
    FFMPEG_PATH: str = ""

    LLM_PROVIDER: str = "none"  # gemini | openai_compatible | none
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"

    GOOGLE_SAFE_BROWSING_API_KEY: str = ""
    VIRUSTOTAL_API_KEY: str = ""

    DEEPFAKE_MODEL_ENABLED: bool = True
    DEEPFAKE_MODEL_NAME: str = "dima806/deepfake_vs_real_image_detection"

    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 60

    MODEL_DIR: Path = BASE_DIR / "ml" / "saved_models"
    EVAL_DIR: Path = BASE_DIR / "ml" / "evaluation"
    KB_DIR: Path = BASE_DIR / "knowledge_base"
    TEMP_MEDIA_DIR: Path = BASE_DIR / "temp_media"
    VECTOR_STORE_DIR: Path = BASE_DIR / "vector_store"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()
    settings.TEMP_MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    settings.VECTOR_STORE_DIR.mkdir(parents=True, exist_ok=True)
    settings.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    settings.EVAL_DIR.mkdir(parents=True, exist_ok=True)
    settings.KB_DIR.mkdir(parents=True, exist_ok=True)
    return settings
