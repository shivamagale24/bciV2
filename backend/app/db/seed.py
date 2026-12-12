"""Idempotent database seed script with DUMMY academic demonstration data."""

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import logging

from sqlalchemy.orm import Session

from backend.app.core.security import get_password_hash
from backend.app.db.base import Base
from backend.app.db.session import SessionLocal, engine
from backend.app.models import Appointment, Billing, ICUBed, Patient, User

logger = logging.getLogger("backend.seed")

DEMO_USERS = [
    ("admin", "AdminDemo@123", "admin"),
    ("staff", "StaffDemo@123", "staff"),
    ("operator", "OperatorDemo@123", "technical_operator"),
]


def seed_database(db: Session) -> None:
    for username, raw_pw, role in DEMO_USERS:
        existing = db.query(User).filter(User.username == username).first()
        if existing is None:
            db.add(
                User(
                    username=username,
                    password_hash=get_password_hash(raw_pw),
                    role=role,
                    created_at=datetime.now(timezone.utc),
                )
            )
    db.flush()

    if db.query(Patient).count() == 0:
        dummy_patients = [
            Patient(
                name="Aarav Sharma (Demo)",
                date_of_birth=date(1988, 4, 15),
                gender="Male",
                contact="9000000001",
                address="101 Demo Lane, Pune",
            ),
            Patient(
                name="Meera Joshi (Demo)",
                date_of_birth=date(1992, 9, 22),
                gender="Female",
                contact="9000000002",
                address="202 Sample Avenue, Pune",
            ),
            Patient(
                name="Rohan Deshmukh (Demo)",
                date_of_birth=date(1975, 11, 3),
                gender="Male",
                contact="9000000003",
                address="303 Academic Block, Pune",
            ),
            Patient(
                name="Ananya Kulkarni (Demo)",
                date_of_birth=date(1999, 1, 19),
                gender="Female",
                contact="9000000004",
                address="404 Prototype Park, Pune",
            ),
        ]
        db.add_all(dummy_patients)
        db.flush()

        today = date.today()
        db.add_all(
            [
                Appointment(
                    patient_id=dummy_patients[0].patient_id,
                    appointment_date=today + timedelta(days=1),
                    appointment_time=time(10, 0),
                    status="scheduled",
                ),
                Appointment(
                    patient_id=dummy_patients[1].patient_id,
                    appointment_date=today + timedelta(days=2),
                    appointment_time=time(11, 30),
                    status="scheduled",
                ),
                Appointment(
                    patient_id=dummy_patients[2].patient_id,
                    appointment_date=today,
                    appointment_time=time(15, 0),
                    status="completed",
                ),
            ]
        )

        db.add_all(
            [
                ICUBed(bed_number="ICU-101", status="occupied", patient_id=dummy_patients[0].patient_id),
                ICUBed(bed_number="ICU-102", status="occupied", patient_id=dummy_patients[2].patient_id),
                ICUBed(bed_number="ICU-103", status="available", patient_id=None),
                ICUBed(bed_number="ICU-104", status="available", patient_id=None),
                ICUBed(bed_number="ICU-105", status="available", patient_id=None),
                ICUBed(bed_number="ICU-106", status="maintenance", patient_id=None),
            ]
        )

        db.add_all(
            [
                Billing(
                    patient_id=dummy_patients[0].patient_id,
                    amount=Decimal("4500.00"),
                    payment_status="paid",
                ),
                Billing(
                    patient_id=dummy_patients[1].patient_id,
                    amount=Decimal("1800.00"),
                    payment_status="pending",
                ),
                Billing(
                    patient_id=dummy_patients[2].patient_id,
                    amount=Decimal("7250.50"),
                    payment_status="pending",
                ),
            ]
        )
    elif db.query(ICUBed).count() == 0:
        for idx in range(1, 7):
            db.add(ICUBed(bed_number=f"ICU-{100 + idx}", status="available", patient_id=None))

    db.commit()


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        print("Database seeded successfully with dummy demo records.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
