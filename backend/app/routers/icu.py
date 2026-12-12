"""ICU bed management endpoints."""

from typing import List

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session, joinedload

from backend.app.core.exceptions import AppError
from backend.app.core.security import require_roles
from backend.app.db.session import get_db
from backend.app.models.icu_bed import ICUBed
from backend.app.models.patient import Patient
from backend.app.models.user import User
from backend.app.schemas.icu_bed import ICUBedOut, ICUBedUpdate

router = APIRouter(prefix="/icu", tags=["ICU Beds"])


def _to_bed_out(bed: ICUBed) -> ICUBedOut:
    return ICUBedOut(
        bed_id=bed.bed_id,
        bed_number=bed.bed_number,
        status=bed.status,
        patient_id=bed.patient_id,
        patient_name=bed.patient.name if bed.patient else None,
    )


@router.get("/beds", response_model=List[ICUBedOut])
def list_icu_beds(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("staff")),
) -> List[ICUBedOut]:
    beds = (
        db.query(ICUBed)
        .options(joinedload(ICUBed.patient))
        .order_by(ICUBed.bed_number.asc())
        .all()
    )
    return [_to_bed_out(b) for b in beds]


@router.put("/beds/{bed_id}", response_model=ICUBedOut)
def update_icu_bed(
    payload: ICUBedUpdate,
    bed_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("staff")),
) -> ICUBedOut:
    bed = (
        db.query(ICUBed)
        .options(joinedload(ICUBed.patient))
        .filter(ICUBed.bed_id == bed_id)
        .first()
    )
    if bed is None:
        raise AppError(
            f"ICU bed with ID {bed_id} was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="BED_NOT_FOUND",
        )

    if payload.status in ("available", "maintenance"):
        bed.status = payload.status
        bed.patient_id = None
    elif payload.status == "occupied":
        target_patient_id = payload.patient_id if payload.patient_id is not None else bed.patient_id
        if target_patient_id is None:
            raise AppError(
                "An occupied ICU bed must be assigned a valid patient_id.",
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="PATIENT_REQUIRED_FOR_BED",
            )
        patient = db.query(Patient).filter(Patient.patient_id == target_patient_id).first()
        if patient is None:
            raise AppError(
                f"Patient with ID {target_patient_id} was not found.",
                status_code=status.HTTP_404_NOT_FOUND,
                error_code="PATIENT_NOT_FOUND",
            )
        bed.status = "occupied"
        bed.patient_id = target_patient_id

    db.commit()
    db.refresh(bed)
    bed = (
        db.query(ICUBed)
        .options(joinedload(ICUBed.patient))
        .filter(ICUBed.bed_id == bed_id)
        .first()
    )
    return _to_bed_out(bed)
