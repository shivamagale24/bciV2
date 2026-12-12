# Design Assumptions & Decisions

This document records engineering choices made where `Stage_I_Report.pdf` or specifications left implementation details open.

## 1. Repository Layout
- The monorepo folders (`backend/`, `bci/`, `frontend/`, `docs/`, `.env.example`, `.gitignore`, `Makefile`, `README.md`) are placed directly at the workspace root (`NeuroCare-BCI/`).

## 2. Database Schema & Constraints
- **Users Table**: Added `users(user_id, username, password_hash, role, created_at)` with `role` constrained to `admin | staff | technical_operator` to implement the SRS User Classes (Section 3.4) and RBAC requirements.
- **Patients Table**: `date_of_birth` and `gender` are nullable, matching Table 4.2 ("if collected") and Appendix B.1 sample requests where only `name`, `contact`, and `address` are required.
- **Appointments Table**: Added `created_at` timestamp alongside `appointment_id`, `patient_id`, `appointment_date`, `appointment_time`, `status` (`scheduled | completed | cancelled`). Validation rejects past or malformed dates/times cleanly.
- **ICU Beds Table**: `bed_number` is unique; `status` is constrained to `available | occupied | maintenance`; `patient_id` is nullable FK (`ON DELETE SET NULL`). Assigning a patient automatically sets status to `occupied` unless explicitly overridden, and marking a bed `available` clears `patient_id`.
- **Billing Table**: `amount` uses `DECIMAL(10, 2)` (> 0), `payment_status` uses `pending | paid | cancelled`, linked to `patients.patient_id`.
- **BCI Results Table**: `bci_results(result_id, dataset_id, predicted_label, confidence, processed_by, created_at)` stores `processed_by` as a foreign key to `users.user_id` (nullable for automated/system runs) and returns both `processed_by` and `processed_by_username` in API responses.
- **SQLite Fallback & Test DB**: Local development defaults to `sqlite:///./neurocare.db` when a local MySQL 8 server is not configured (configurable via `DATABASE_URL` in `.env`), and unit/integration tests use an isolated in-memory SQLite database. Alembic migrations and SQLAlchemy models target both MySQL 8 (`mysql+pymysql`) and SQLite.

## 3. RBAC Policy
- `admin`: User management (`POST /auth/register`, `GET /users`), system health/info, and dashboard summary (`GET /dashboard/summary`).
- `staff`: Patient management, Appointment management, ICU Bed management, Billing management, and dashboard summary (`GET /dashboard/summary`).
- `technical_operator`: BCI EEG processing (`POST /bci/process`), dataset listing (`GET /bci/datasets`), BCI results history (`GET /bci/results`), and dashboard summary (`GET /dashboard/summary`).

## 4. BCI Signal Processing & Feature Extraction
- **Band Power Computation**: Because the main preprocessing pipeline applies an 8–30 Hz band-pass filter (mu + beta sensorimotor rhythms), computing delta (0.5–4 Hz), theta (4–8 Hz), and gamma (30–45 Hz) band powers *after* 8–30 Hz filtering would yield near-zero values. Therefore, Welch PSD band power for all five bands (`delta`, `theta`, `alpha_mu`, `beta`, `gamma`) is computed from the resampled/notched epochs (0.5–45 Hz) prior to the 8–30 Hz band-pass filter, while time-domain statistics (`mean`, `std`, `variance`, `rms`) and optional CSP features are computed on the 8–30 Hz band-passed epochs.
- **Artifact Rejection**: Peak-to-peak amplitude threshold rejection (`150 uV` default) is applied and logged; if a recording/run has all epochs rejected at the strict threshold, a logged fallback relaxation or warning ensures offline evaluation and API inference degrade gracefully instead of crashing silently, or raises a clear `EEGProcessingError` when configured strictly.
- **No Repeated ICA**: Per dataset documentation, NEMAR `nm000141` is already filtered and ICA-cleaned, so ICA is disabled by default (`run_ica: false`).

## 5. Offline Demo Credentials
- Default seeded dummy accounts are strictly for local academic demonstration and are documented in `README.md`.
