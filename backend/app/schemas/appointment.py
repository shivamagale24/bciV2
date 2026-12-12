"""Appointment schemas."""

from datetime import date, datetime, time
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


AppointmentStatus = Literal["scheduled", "completed", "cancelled"]


class AppointmentCreate(BaseModel):
    patient_id: int = Field(..., gt=0)
    appointment_date: date
    appointment_time: time
    status: AppointmentStatus = "scheduled"

    @field_validator("appointment_date")
    @classmethod
    def validate_appointment_date(cls, v: date) -> date:
        if v < date.today():
            raise ValueError("appointment_date cannot be in the past.")
        return v


class AppointmentUpdate(BaseModel):
    appointment_date: Optional[date] = None
    appointment_time: Optional[time] = None
    status: Optional[AppointmentStatus] = None


class AppointmentOut(BaseModel):
    appointment_id: int
    patient_id: int
    patient_name: Optional[str] = None
    appointment_date: date
    appointment_time: time
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
