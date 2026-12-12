"""Billing SQLAlchemy model."""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base


class Billing(Base):
    __tablename__ = "billing"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_billing_amount_positive"),
        CheckConstraint(
            "payment_status IN ('pending', 'paid', 'cancelled')",
            name="ck_billing_payment_status",
        ),
    )

    bill_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("patients.patient_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    payment_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    patient = relationship("Patient", back_populates="bills")
