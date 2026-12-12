"""Appointment management endpoints."""

from typing import List

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session, joinedload

from backend.app.core.exceptions import AppError
from backend.app.core.security import require_roles
from backend.app.db.session import get_db
from backend.app.models.appointment import Appointment
from backend.app.models.patient import Patient
from backend.app.models.user import User
from backend.app.schemas.appointment import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentUpdate,
)

router = APIRouter(prefix="/appointments", tags=["Appointments"])


def _to_appointment_out(appt: Appointment) -> AppointmentOut:
    return AppointmentOut(
        appointment_id=appt.appointment_id,
        patient_id=appt.patient_id,
        patient_name=appt.patient.name if appt.patient else None,
        appointment_date=appt.appointment_date,
        appointment_time=appt.appointment_time,
        status=appt.status,
        created_at=appt.created_at,
    )


@router.get("", response_model=List[AppointmentOut])
def list_appointments(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("staff")),
) -> List[AppointmentOut]:
    appts = (
        db.query(Appointment)
        .options(joinedload(Appointment.patient))
        .order_by(Appointment.appointment_date.asc(), Appointment.appointment_time.asc())
        .all()
    )
    return [_to_appointment_out(a) for a in appts]


@router.post("", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: AppointmentCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("staff")),
) -> AppointmentOut:
    patient = db.query(Patient).filter(Patient.patient_id == payload.patient_id).first()
    if patient is None:
        raise AppError(
            f"Patient with ID {payload.patient_id} was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="PATIENT_NOT_FOUND",
        )

    appt = Appointment(
        patient_id=payload.patient_id,
        appointment_date=payload.appointment_date,
        appointment_time=payload.appointment_time,
        status=payload.status,
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)
    appt.patient = patient
    return _to_appointment_out(appt)


@router.put("/{appointment_id}", response_model=AppointmentOut)
def update_appointment(
    payload: AppointmentUpdate,
    appointment_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("staff")),
) -> AppointmentOut:
    appt = (
        db.query(Appointment)
        .options(joinedload(Appointment.patient))
        .filter(Appointment.appointment_id == appointment_id)
        .first()
    )
    if appt is None:
        raise AppError(
            f"Appointment with ID {appointment_id} was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="APPOINTMENT_NOT_FOUND",
        )

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(appt, field, value)

    db.commit()
    db.refresh(appt)
    return _to_appointment_out(appt)
