"""Backend unit, integration, RBAC, and Stage-I Report test cases (TC01-TC10)."""

from datetime import date, timedelta
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.main import app
from backend.tests.conftest import auth_headers


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["bci_model_loaded"] is True


def test_auth_and_rbac_boundaries(client):
    # Unauthenticated requests rejected
    assert client.get("/patients").status_code == 401
    assert client.post("/bci/process", json={"dataset_id": "sub-1_run-0", "processing_mode": "offline"}).status_code == 401

    staff_hdrs = auth_headers(client, "staff", "StaffDemo@123")
    op_hdrs = auth_headers(client, "operator", "OperatorDemo@123")
    admin_hdrs = auth_headers(client, "admin", "AdminDemo@123")

    # Staff cannot register users or run BCI
    assert client.post("/auth/register", json={"username": "x", "password": "Password1", "role": "staff"}, headers=staff_hdrs).status_code == 403
    assert client.post("/bci/process", json={"dataset_id": "sub-1_run-0", "processing_mode": "offline"}, headers=staff_hdrs).status_code == 403

    # Technical operator cannot access clinical patients or billing
    assert client.get("/patients", headers=op_hdrs).status_code == 403
    assert client.get("/billing", headers=op_hdrs).status_code == 403

    # Admin can register a new user and list users
    reg_resp = client.post(
        "/auth/register",
        json={"username": "new_nurse", "password": "NursePass123", "role": "staff"},
        headers=admin_hdrs,
    )
    assert reg_resp.status_code == 201
    assert reg_resp.json()["role"] == "staff"
    assert len(client.get("/users", headers=admin_hdrs).json()) >= 4


def test_tc01_tc02_tc10_patient_register_validation_and_retrieve(client):
    """TC01: Register valid patient | TC02: Missing required field | TC10: Retrieve stored patient."""
    staff_hdrs = auth_headers(client, "staff", "StaffDemo@123")

    # TC01: Register valid patient
    create_resp = client.post(
        "/patients",
        json={
            "name": "Priya Nair",
            "date_of_birth": "1994-06-12",
            "gender": "Female",
            "contact": "9876543210",
            "address": "12 MG Road, Pune",
        },
        headers=staff_hdrs,
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["message"] == "Patient registered successfully"
    pid = created["patient_id"]

    # TC10: Retrieve stored patient
    get_resp = client.get(f"/patients/{pid}", headers=staff_hdrs)
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Priya Nair"
    assert get_resp.json()["contact"] == "9876543210"

    # Update patient
    put_resp = client.put(f"/patients/{pid}", json={"address": "Updated Address, Pune"}, headers=staff_hdrs)
    assert put_resp.status_code == 200
    assert put_resp.json()["address"] == "Updated Address, Pune"

    # TC02: Missing required field (contact missing) -> validation error
    bad_resp = client.post(
        "/patients",
        json={"name": "Incomplete Patient", "address": "Pune"},
        headers=staff_hdrs,
    )
    assert bad_resp.status_code == 422
    assert bad_resp.json()["error_code"] == "VALIDATION_ERROR"


def test_tc03_tc04_appointments_valid_and_invalid_date(client):
    """TC03: Create valid appointment | TC04: Submit invalid date -> validation error."""
    staff_hdrs = auth_headers(client, "staff", "StaffDemo@123")
    patients = client.get("/patients", headers=staff_hdrs).json()
    pid = patients[0]["patient_id"]

    future_date = (date.today() + timedelta(days=3)).isoformat()
    # TC03: Valid appointment
    ok_resp = client.post(
        "/appointments",
        json={
            "patient_id": pid,
            "appointment_date": future_date,
            "appointment_time": "14:30:00",
            "status": "scheduled",
        },
        headers=staff_hdrs,
    )
    assert ok_resp.status_code == 201
    appt = ok_resp.json()
    assert appt["patient_id"] == pid
    assert appt["status"] == "scheduled"

    # TC04: Invalid date (past date & malformed date)
    past_date = (date.today() - timedelta(days=5)).isoformat()
    past_resp = client.post(
        "/appointments",
        json={
            "patient_id": pid,
            "appointment_date": past_date,
            "appointment_time": "10:00:00",
        },
        headers=staff_hdrs,
    )
    assert past_resp.status_code == 422
    assert past_resp.json()["error_code"] == "VALIDATION_ERROR"

    malformed_resp = client.post(
        "/appointments",
        json={
            "patient_id": pid,
            "appointment_date": "2026-99-99",
            "appointment_time": "10:00:00",
        },
        headers=staff_hdrs,
    )
    assert malformed_resp.status_code == 422


def test_tc05_icu_beds_retrieve_and_update(client):
    """TC05: Retrieve ICU bed information -> displayed, and update status."""
    staff_hdrs = auth_headers(client, "staff", "StaffDemo@123")
    beds_resp = client.get("/icu/beds", headers=staff_hdrs)
    assert beds_resp.status_code == 200
    beds = beds_resp.json()
    assert len(beds) >= 4

    avail = next(b for b in beds if b["status"] == "available")
    patients = client.get("/patients", headers=staff_hdrs).json()
    pid = patients[0]["patient_id"]

    upd = client.put(
        f"/icu/beds/{avail['bed_id']}",
        json={"status": "occupied", "patient_id": pid},
        headers=staff_hdrs,
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "occupied"
    assert upd.json()["patient_id"] == pid


def test_tc06_billing_valid_and_invalid(client):
    """TC06: Create valid billing record -> saved."""
    staff_hdrs = auth_headers(client, "staff", "StaffDemo@123")
    pid = client.get("/patients", headers=staff_hdrs).json()[0]["patient_id"]

    resp = client.post(
        "/billing",
        json={"patient_id": pid, "amount": "2499.50", "payment_status": "pending"},
        headers=staff_hdrs,
    )
    assert resp.status_code == 201
    bill = resp.json()
    assert float(bill["amount"]) == 2499.50
    assert bill["payment_status"] == "pending"

    mark_paid = client.put(f"/billing/{bill['bill_id']}", json={"payment_status": "paid"}, headers=staff_hdrs)
    assert mark_paid.status_code == 200
    assert mark_paid.json()["payment_status"] == "paid"

    bad_amt = client.post(
        "/billing",
        json={"patient_id": pid, "amount": "-50.00"},
        headers=staff_hdrs,
    )
    assert bad_amt.status_code == 422


def test_tc07_tc08_bci_process_and_unsupported_error(client):
    """TC07/Integration: Classifier output -> API response & DB storage; TC08: unsupported input -> 400."""
    op_hdrs = auth_headers(client, "operator", "OperatorDemo@123")

    ds_resp = client.get("/bci/datasets", headers=op_hdrs)
    assert ds_resp.status_code == 200
    assert any(d["dataset_id"] == "sub-1_run-0" for d in ds_resp.json())

    proc_resp = client.post(
        "/bci/process",
        json={"dataset_id": "sub-1_run-0", "processing_mode": "offline"},
        headers=op_hdrs,
    )
    assert proc_resp.status_code == 200
    body = proc_resp.json()
    assert body["status"] == "completed"
    assert body["result"]["label"] in {"left_tap", "right_tap", "rest"}
    assert 0.0 <= body["result"]["confidence"] <= 1.0

    # Stored in bci_results
    hist_resp = client.get("/bci/results", headers=op_hdrs)
    assert hist_resp.status_code == 200
    assert len(hist_resp.json()) >= 1
    assert hist_resp.json()[0]["dataset_id"] == "sub-1_run-0"

    # TC08: Unsupported EEG input
    bad_eeg = client.post(
        "/bci/process",
        json={"dataset_id": "unsupported_file.csv", "processing_mode": "offline"},
        headers=op_hdrs,
    )
    assert bad_eeg.status_code == 400
    assert bad_eeg.json()["error_code"] == "UNSUPPORTED_EEG_INPUT"


def test_tc09_invalid_requests_and_safe_db_error(client):
    """TC09: Invalid API request -> proper error (never leaking internals)."""
    staff_hdrs = auth_headers(client, "staff", "StaffDemo@123")

    not_found = client.get("/patients/999999", headers=staff_hdrs)
    assert not_found.status_code == 404
    assert not_found.json()["error_code"] == "PATIENT_NOT_FOUND"

    neg_id = client.get("/patients/-1", headers=staff_hdrs)
    assert neg_id.status_code == 422

    # Verify DB error handler masks internal SQL details
    class BrokenSession(Session):
        def query(self, *args, **kwargs):
            raise OperationalError("SELECT * FROM secret_table", {}, Exception("conn refused"))

    def broken_db():
        yield BrokenSession()

    prev = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = broken_db
    try:
        resp = client.get("/patients", headers=staff_hdrs)
        assert resp.status_code == 503
        body = resp.json()
        assert body["error_code"] == "DATABASE_ERROR"
        assert "SELECT" not in body["detail"]
    finally:
        if prev is not None:
            app.dependency_overrides[get_db] = prev
        else:
            app.dependency_overrides.pop(get_db, None)


def test_system_smoke_dashboard_summary(client):
    """End-to-end dashboard summary verifies integration across all tables."""
    staff_hdrs = auth_headers(client, "staff", "StaffDemo@123")
    op_hdrs = auth_headers(client, "operator", "OperatorDemo@123")

    client.post("/bci/process", json={"dataset_id": "sub-1_run-0", "processing_mode": "offline"}, headers=op_hdrs)
    summary = client.get("/dashboard/summary", headers=staff_hdrs).json()
    assert summary["total_patients"] >= 4
    assert summary["icu_total_beds"] >= 6
    assert summary["total_bci_runs"] >= 1
