from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    APP_NAME: str = "TruthLens API"
    APP_TAGLINE: str = "Detect. Verify. Explain. Protect."
    APP_ENV: str = "development"
    DEBUG: bool = True

    JWT_SECRET_KEY: str = "dev-insecure-change-me-in-production-truthlens-2026"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'safenet.db').as_posix()}"

    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:8000,http://127.0.0.1:8000"

    MAX_IMAGE_SIZE_MB: int = 10
    MAX_VIDEO_SIZE_MB: int = 50
    MAX_VIDEO_DURATION_SECONDS: int = 60
    VIDEO_FRAME_INTERVAL_SECONDS: int = 1
    MAX_AUDIO_SIZE_MB: int = 25
    MAX_AUDIO_DURATION_SECONDS: int = 120
    FFMPEG_PATH: str = ""

    LLM_PROVIDER: str = "none"  # gemini | openai_compatible | none
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.1-flash-lite"
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"

    GOOGLE_SAFE_BROWSING_API_KEY: str = ""
    VIRUSTOTAL_API_KEY: str = ""

    DEEPFAKE_MODEL_ENABLED: bool = True
    DEEPFAKE_MODEL_NAME: str = "selimsef/DeepFakeClassifier_tf_efficientnet_b7_ns_0_36"
    DEEPFAKE_CHECKPOINT_PATH: str = str(BASE_DIR / "ml" / "checkpoints" / "selimsef_effnet_b7_0_36.pth")
    DEEPFAKE_SUSPICIOUS_THRESHOLD: float = 0.46
    DEEPFAKE_HIGH_RISK_THRESHOLD: float = 0.65
    DEEPFAKE_MIN_VALID_FACE_FRAMES: int = 3
    IMAGE_MANIPULATION_MODEL_NAME: str = "Organika/sdxl-detector"
    AUDIO_ANTISPOOF_MODEL_NAME: str = "aasist-asvspoof-pretrained"

    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 90

    MODEL_DIR: Path = BASE_DIR / "ml" / "saved_models"
    ML_MODELS_DIR: Path = BASE_DIR / "ml" / "models"
    ML_CHECKPOINTS_DIR: Path = BASE_DIR / "ml" / "checkpoints"
    EVAL_DIR: Path = BASE_DIR / "ml" / "evaluation"
    KB_DIR: Path = BASE_DIR / "knowledge_base"
    TEMP_MEDIA_DIR: Path = BASE_DIR / "temp_media"
    VECTOR_STORE_DIR: Path = BASE_DIR / "vector_store"
    DEMO_MEDIA_DIR: Path = BASE_DIR / "demo_media"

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
    for d in (
        settings.TEMP_MEDIA_DIR,
        settings.VECTOR_STORE_DIR,
        settings.MODEL_DIR,
        settings.ML_MODELS_DIR,
        settings.ML_CHECKPOINTS_DIR,
        settings.EVAL_DIR,
        settings.KB_DIR,
        settings.DEMO_MEDIA_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)
    return settings
