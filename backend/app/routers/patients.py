"""Patient management endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from backend.app.core.exceptions import AppError
from backend.app.core.security import require_roles
from backend.app.db.session import get_db
from backend.app.models.patient import Patient
from backend.app.models.user import User
from backend.app.schemas.patient import (
    PatientCreate,
    PatientCreateResponse,
    PatientOut,
    PatientUpdate,
)

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.get("", response_model=List[PatientOut])
def list_patients(
    search: Optional[str] = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("staff")),
) -> List[PatientOut]:
    query = db.query(Patient)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(Patient.name.ilike(term) | Patient.contact.ilike(term))
    patients = query.order_by(Patient.patient_id.desc()).all()
    return [PatientOut.model_validate(p) for p in patients]


@router.post("", response_model=PatientCreateResponse, status_code=status.HTTP_201_CREATED)
def create_patient(
    payload: PatientCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("staff")),
) -> PatientCreateResponse:
    patient = Patient(
        name=payload.name,
        date_of_birth=payload.date_of_birth,
        gender=payload.gender,
        contact=payload.contact,
        address=payload.address,
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return PatientCreateResponse(
        message="Patient registered successfully",
        patient_id=patient.patient_id,
        patient=PatientOut.model_validate(patient),
    )


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(
    patient_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("staff")),
) -> PatientOut:
    patient = db.query(Patient).filter(Patient.patient_id == patient_id).first()
    if patient is None:
        raise AppError(
            f"Patient with ID {patient_id} was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="PATIENT_NOT_FOUND",
        )
    return PatientOut.model_validate(patient)


@router.put("/{patient_id}", response_model=PatientOut)
def update_patient(
    payload: PatientUpdate,
    patient_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("staff")),
) -> PatientOut:
    patient = db.query(Patient).filter(Patient.patient_id == patient_id).first()
    if patient is None:
        raise AppError(
            f"Patient with ID {patient_id} was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="PATIENT_NOT_FOUND",
        )

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(patient, field, value)

    db.commit()
    db.refresh(patient)
    return PatientOut.model_validate(patient)
