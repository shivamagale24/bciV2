"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "NeuroCare-BCI API"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"

    JWT_SECRET_KEY: str = "dev-only-insecure-secret-change-in-env-32chars"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    DATABASE_URL: str = f"sqlite:///{(ROOT_DIR / 'neurocare_dev.db').as_posix()}"

    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    BCI_MODEL_PATH: str = str(ROOT_DIR / "bci" / "models" / "best_model.joblib")
    BCI_DATA_DIR: str = str(ROOT_DIR / "bci" / "data" / "raw")
    BCI_CACHE_DIR: str = str(ROOT_DIR / "bci" / "data" / "cache")
    BCI_CONFIG_PATH: str = str(ROOT_DIR / "bci" / "configs" / "default.yaml")

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
