"""Dashboard summary schemas."""

from typing import List

from pydantic import BaseModel

from backend.app.schemas.appointment import AppointmentOut
from backend.app.schemas.bci import BCIResultOut


class DashboardSummary(BaseModel):
    total_patients: int
    total_appointments: int
    scheduled_appointments: int
    icu_total_beds: int
    icu_available_beds: int
    icu_occupied_beds: int
    icu_maintenance_beds: int
    total_bills: int
    pending_bills: int
    total_bci_runs: int
    recent_appointments: List[AppointmentOut] = []
    recent_bci_results: List[BCIResultOut] = []
