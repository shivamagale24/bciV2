"""ICU Bed schemas."""

from typing import Literal, Optional

from pydantic import BaseModel, Field


BedStatus = Literal["available", "occupied", "maintenance"]


class ICUBedUpdate(BaseModel):
    status: BedStatus
    patient_id: Optional[int] = Field(default=None, gt=0)


class ICUBedOut(BaseModel):
    bed_id: int
    bed_number: str
    status: str
    patient_id: Optional[int] = None
    patient_name: Optional[str] = None

    model_config = {"from_attributes": True}
