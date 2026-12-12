"""Patient schemas."""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class PatientCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    date_of_birth: Optional[date] = None
    gender: Optional[str] = Field(default=None, max_length=32)
    contact: str = Field(..., min_length=5, max_length=32)
    address: str = Field(..., min_length=2, max_length=255)

    @field_validator("name", "contact", "address")
    @classmethod
    def strip_non_empty(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace.")
        return cleaned

    @field_validator("date_of_birth")
    @classmethod
    def validate_dob(cls, v: Optional[date]) -> Optional[date]:
        if v is not None and v > date.today():
            raise ValueError("date_of_birth cannot be in the future.")
        return v


class PatientUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    date_of_birth: Optional[date] = None
    gender: Optional[str] = Field(default=None, max_length=32)
    contact: Optional[str] = Field(default=None, min_length=5, max_length=32)
    address: Optional[str] = Field(default=None, min_length=2, max_length=255)

    @field_validator("name", "contact", "address")
    @classmethod
    def strip_optional_non_empty(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace.")
        return cleaned

    @field_validator("date_of_birth")
    @classmethod
    def validate_dob(cls, v: Optional[date]) -> Optional[date]:
        if v is not None and v > date.today():
            raise ValueError("date_of_birth cannot be in the future.")
        return v


class PatientOut(BaseModel):
    patient_id: int
    name: str
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    contact: str
    address: str
    created_at: datetime

    model_config = {"from_attributes": True}


class PatientCreateResponse(BaseModel):
    message: str
    patient_id: int
    patient: PatientOut
