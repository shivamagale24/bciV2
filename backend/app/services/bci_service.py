"""Service wrapper bridging FastAPI backend and the BCI ML inference pipeline."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppError
from bci.src.loader import UnsupportedEEGInputError, list_available_datasets
from bci.src.predict import predict

logger = logging.getLogger("backend.bci_service")


def is_model_available() -> bool:
    settings = get_settings()
    return Path(settings.BCI_MODEL_PATH).exists()


def get_available_bci_datasets() -> list[dict[str, Any]]:
    settings = get_settings()
    return list_available_datasets(settings.BCI_DATA_DIR)


def process_offline_eeg(dataset_id: str) -> dict[str, Any]:
    """Run BCI prediction for an offline dataset_id and map BCI errors to clean HTTP errors."""
    settings = get_settings()
    model_path = Path(settings.BCI_MODEL_PATH)
    if not model_path.exists():
        raise AppError(
            "BCI classification model is not trained/loaded yet. Please run `make train` first.",
            status_code=503,
            error_code="BCI_MODEL_UNAVAILABLE",
        )

    try:
        return predict(
            dataset_id=dataset_id,
            raw_dir=settings.BCI_DATA_DIR,
            cache_dir=settings.BCI_CACHE_DIR,
            model_path=settings.BCI_MODEL_PATH,
            config_path=settings.BCI_CONFIG_PATH,
        )
    except UnsupportedEEGInputError as exc:
        raise AppError(
            str(exc),
            status_code=400,
            error_code="UNSUPPORTED_EEG_INPUT",
        ) from exc
    except Exception as exc:
        logger.error("BCI model processing failure for dataset_id=%s: %s", dataset_id, type(exc).__name__, exc_info=True)
        raise AppError(
            "Failed to process the requested EEG dataset through the BCI classifier.",
            status_code=500,
            error_code="BCI_PROCESSING_ERROR",
        ) from exc
