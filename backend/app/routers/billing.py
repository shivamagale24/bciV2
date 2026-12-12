"""Billing management endpoints."""

from typing import List

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session, joinedload

from backend.app.core.exceptions import AppError
from backend.app.core.security import require_roles
from backend.app.db.session import get_db
from backend.app.models.billing import Billing
from backend.app.models.patient import Patient
from backend.app.models.user import User
from backend.app.schemas.billing import BillingCreate, BillingOut, BillingUpdate

router = APIRouter(prefix="/billing", tags=["Billing"])


def _to_billing_out(bill: Billing) -> BillingOut:
    return BillingOut(
        bill_id=bill.bill_id,
        patient_id=bill.patient_id,
        patient_name=bill.patient.name if bill.patient else None,
        amount=bill.amount,
        payment_status=bill.payment_status,
        created_at=bill.created_at,
    )


@router.get("", response_model=List[BillingOut])
def list_bills(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("staff")),
) -> List[BillingOut]:
    bills = (
        db.query(Billing)
        .options(joinedload(Billing.patient))
        .order_by(Billing.bill_id.desc())
        .all()
    )
    return [_to_billing_out(b) for b in bills]


@router.post("", response_model=BillingOut, status_code=status.HTTP_201_CREATED)
def create_bill(
    payload: BillingCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("staff")),
) -> BillingOut:
    patient = db.query(Patient).filter(Patient.patient_id == payload.patient_id).first()
    if patient is None:
        raise AppError(
            f"Patient with ID {payload.patient_id} was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="PATIENT_NOT_FOUND",
        )

    bill = Billing(
        patient_id=payload.patient_id,
        amount=payload.amount,
        payment_status=payload.payment_status,
    )
    db.add(bill)
    db.commit()
    db.refresh(bill)
    bill.patient = patient
    return _to_billing_out(bill)


@router.put("/{bill_id}", response_model=BillingOut)
def update_bill(
    payload: BillingUpdate,
    bill_id: int = Path(..., gt=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("staff")),
) -> BillingOut:
    bill = (
        db.query(Billing)
        .options(joinedload(Billing.patient))
        .filter(Billing.bill_id == bill_id)
        .first()
    )
    if bill is None:
        raise AppError(
            f"Billing record with ID {bill_id} was not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="BILL_NOT_FOUND",
        )

    bill.payment_status = payload.payment_status
    db.commit()
    db.refresh(bill)
    return _to_billing_out(bill)
