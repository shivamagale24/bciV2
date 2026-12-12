"""BCI EEG processing and results history endpoints."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session, joinedload

from backend.app.core.security import require_roles
from backend.app.db.session import get_db
from backend.app.models.bci_result import BCIResult
from backend.app.models.user import User
from backend.app.schemas.bci import (
    BCIDatasetOption,
    BCIPredictionDetail,
    BCIProcessRequest,
    BCIProcessResponse,
    BCIResultOut,
)
from backend.app.services.bci_service import get_available_bci_datasets, process_offline_eeg

router = APIRouter(prefix="/bci", tags=["BCI Processing"])


@router.get("/datasets", response_model=List[BCIDatasetOption])
def list_datasets(
    _: User = Depends(require_roles("technical_operator")),
) -> List[BCIDatasetOption]:
    items = get_available_bci_datasets()
    return [BCIDatasetOption(**item) for item in items]


@router.post("/process", response_model=BCIProcessResponse, status_code=status.HTTP_200_OK)
def process_eeg(
    payload: BCIProcessRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("technical_operator")),
) -> BCIProcessResponse:
    prediction = process_offline_eeg(payload.dataset_id)

    record = BCIResult(
        dataset_id=payload.dataset_id.strip(),
        predicted_label=str(prediction["label"]),
        confidence=float(prediction["confidence"]),
        processed_by=current_user.user_id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return BCIProcessResponse(
        status="completed",
        result_id=record.result_id,
        dataset_id=record.dataset_id,
        result=BCIPredictionDetail(
            label=record.predicted_label,
            confidence=record.confidence,
            model_name=prediction.get("model_name"),
            epochs_processed=prediction.get("epochs_processed"),
            class_probabilities=prediction.get("class_probabilities"),
            signal_summary=prediction.get("signal_summary"),
        ),
    )


@router.get("/results", response_model=List[BCIResultOut])
def list_bci_results(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("technical_operator")),
) -> List[BCIResultOut]:
    rows = (
        db.query(BCIResult)
        .options(joinedload(BCIResult.operator))
        .order_by(BCIResult.created_at.desc(), BCIResult.result_id.desc())
        .all()
    )
    return [
        BCIResultOut(
            result_id=r.result_id,
            dataset_id=r.dataset_id,
            predicted_label=r.predicted_label,
            confidence=r.confidence,
            processed_by=r.processed_by,
            processed_by_username=r.operator.username if r.operator else None,
            created_at=r.created_at,
        )
        for r in rows
    ]
