"""BCI processing schemas."""

from datetime import datetime
from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, Field


class BCIProcessRequest(BaseModel):
    dataset_id: str = Field(..., min_length=2, max_length=128)
    processing_mode: Literal["offline"] = "offline"


class BCIPredictionDetail(BaseModel):
    label: str
    confidence: float
    model_name: Optional[str] = None
    epochs_processed: Optional[int] = None
    class_probabilities: Optional[Dict[str, float]] = None
    signal_summary: Optional[Dict[str, Any]] = None


class BCIProcessResponse(BaseModel):
    status: str
    result_id: int
    dataset_id: str
    result: BCIPredictionDetail


class BCIResultOut(BaseModel):
    result_id: int
    dataset_id: str
    predicted_label: str
    confidence: float
    processed_by: Optional[int] = None
    processed_by_username: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class BCIDatasetOption(BaseModel):
    dataset_id: str
    subject: str
    run: str
    task: Optional[str] = None
    source: str
