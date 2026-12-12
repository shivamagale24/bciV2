"""Dashboard overview summary endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from backend.app.core.security import get_current_user
from backend.app.db.session import get_db
from backend.app.models import Appointment, BCIResult, Billing, ICUBed, Patient, User
from backend.app.schemas.appointment import AppointmentOut
from backend.app.schemas.bci import BCIResultOut
from backend.app.schemas.dashboard import DashboardSummary

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardSummary:
    total_patients = db.query(Patient).count()
    total_appointments = db.query(Appointment).count()
    scheduled_appointments = db.query(Appointment).filter(Appointment.status == "scheduled").count()

    icu_total_beds = db.query(ICUBed).count()
    icu_available_beds = db.query(ICUBed).filter(ICUBed.status == "available").count()
    icu_occupied_beds = db.query(ICUBed).filter(ICUBed.status == "occupied").count()
    icu_maintenance_beds = db.query(ICUBed).filter(ICUBed.status == "maintenance").count()

    total_bills = db.query(Billing).count()
    pending_bills = db.query(Billing).filter(Billing.payment_status == "pending").count()
    total_bci_runs = db.query(BCIResult).count()

    recent_appts_out = []
    if current_user.role in ("staff", "admin"):
        appts = (
            db.query(Appointment)
            .options(joinedload(Appointment.patient))
            .order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc())
            .limit(5)
            .all()
        )
        recent_appts_out = [
            AppointmentOut(
                appointment_id=a.appointment_id,
                patient_id=a.patient_id,
                patient_name=a.patient.name if a.patient else None,
                appointment_date=a.appointment_date,
                appointment_time=a.appointment_time,
                status=a.status,
                created_at=a.created_at,
            )
            for a in appts
        ]

    recent_bci_out = []
    if current_user.role in ("technical_operator", "admin"):
        results = (
            db.query(BCIResult)
            .options(joinedload(BCIResult.operator))
            .order_by(BCIResult.created_at.desc())
            .limit(5)
            .all()
        )
        recent_bci_out = [
            BCIResultOut(
                result_id=r.result_id,
                dataset_id=r.dataset_id,
                predicted_label=r.predicted_label,
                confidence=r.confidence,
                processed_by=r.processed_by,
                processed_by_username=r.operator.username if r.operator else None,
                created_at=r.created_at,
            )
            for r in results
        ]

    return DashboardSummary(
        total_patients=total_patients,
        total_appointments=total_appointments,
        scheduled_appointments=scheduled_appointments,
        icu_total_beds=icu_total_beds,
        icu_available_beds=icu_available_beds,
        icu_occupied_beds=icu_occupied_beds,
        icu_maintenance_beds=icu_maintenance_beds,
        total_bills=total_bills,
        pending_bills=pending_bills,
        total_bci_runs=total_bci_runs,
        recent_appointments=recent_appts_out,
        recent_bci_results=recent_bci_out,
    )
