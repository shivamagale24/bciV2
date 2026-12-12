"""Billing schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, Field


PaymentStatus = Literal["pending", "paid", "cancelled"]


class BillingCreate(BaseModel):
    patient_id: int = Field(..., gt=0)
    amount: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2)
    payment_status: PaymentStatus = "pending"


class BillingUpdate(BaseModel):
    payment_status: PaymentStatus


class BillingOut(BaseModel):
    bill_id: int
    patient_id: int
    patient_name: Optional[str] = None
    amount: Decimal
    payment_status: str
    created_at: datetime

    model_config = {"from_attributes": True}
