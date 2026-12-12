"""ICU Bed SQLAlchemy model."""

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base


class ICUBed(Base):
    __tablename__ = "icu_beds"
    __table_args__ = (
        CheckConstraint(
            "status IN ('available', 'occupied', 'maintenance')",
            name="ck_icu_beds_status",
        ),
    )

    bed_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bed_number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="available")
    patient_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("patients.patient_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    patient = relationship("Patient", back_populates="icu_beds")
