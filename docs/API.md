# REST API Reference (`docs/API.md`)

Interactive OpenAPI/Swagger documentation is automatically served by FastAPI at `/docs` and ReDoc at `/redoc`.

## Authentication & RBAC

All protected endpoints require an `Authorization: Bearer <jwt_token>` header obtained from `POST /auth/login`.

| Role | Permitted Modules & Endpoints |
|---|---|
| `admin` | `POST /auth/register`, `GET /users`, `GET /dashboard/summary`, `GET /auth/me`, `GET /health` |
| `staff` | `GET/POST /patients`, `GET/PUT /patients/{id}`, `GET/POST/PUT /appointments*`, `GET/PUT /icu/beds*`, `GET/POST/PUT /billing*`, `GET /dashboard/summary` |
| `technical_operator` | `GET /bci/datasets`, `POST /bci/process`, `GET /bci/results`, `GET /dashboard/summary` |

## Endpoints

### Health & Auth
- `GET /health` — Service, database connectivity, and BCI model readiness check.
- `POST /auth/login` — Body: `{"username": "...", "password": "..."}` → returns `access_token` + `user`.
- `POST /auth/register` *(admin)* — Body: `{"username": "...", "password": "...", "role": "staff|technical_operator|admin"}` → `201 Created`.
- `GET /auth/me` — Current authenticated user profile.
- `GET /users` *(admin)* — List registered users.

### Dashboard
- `GET /dashboard/summary` — Aggregate counts for patients, appointments, ICU beds, billing, and BCI runs plus role-appropriate recent items.

### Patients (`staff`)
- `GET /patients?search=` — List or search patients by name/contact.
- `POST /patients` — Register patient (`name`, `contact`, `address`, optional `date_of_birth`, `gender`) → `201`:
  ```json
  {
    "message": "Patient registered successfully",
    "patient_id": 5,
    "patient": { "...": "..." }
  }
  ```
- `GET /patients/{id}` — Fetch single patient (`404 PATIENT_NOT_FOUND` if missing).
- `PUT /patients/{id}` — Update patient fields.

### Appointments (`staff`)
- `GET /appointments` — List all appointments ordered by date/time.
- `POST /appointments` — Create appointment (`patient_id`, `appointment_date` >= today, `appointment_time`, `status`).
- `PUT /appointments/{id}` — Update status (`scheduled`, `completed`, `cancelled`), date, or time.

### ICU Beds (`staff`)
- `GET /icu/beds` — List all ICU beds and assigned patient names.
- `PUT /icu/beds/{id}` — Update bed `status` (`available`, `occupied`, `maintenance`) and optional `patient_id`.

### Billing (`staff`)
- `GET /billing` — List billing records.
- `POST /billing` — Create billing record (`patient_id`, `amount` > 0, `payment_status`).
- `PUT /billing/{id}` — Update `payment_status` (`pending`, `paid`, `cancelled`).

### BCI Processing (`technical_operator`)
- `GET /bci/datasets` — List available offline subject/run identifiers (e.g. `sub-1_run-0`).
- `POST /bci/process` — Body:
  ```json
  { "dataset_id": "sub-1_run-0", "processing_mode": "offline" }
  ```
  Response (`200 OK`):
  ```json
  {
    "status": "completed",
    "result_id": 1,
    "dataset_id": "sub-1_run-0",
    "result": {
      "label": "rest",
      "confidence": 0.4049,
      "model_name": "RandomForest",
      "epochs_processed": 78,
      "class_probabilities": { "left_tap": 0.2907, "right_tap": 0.3044, "rest": 0.4049 },
      "signal_summary": { "subject": "sub-1", "sfreq_hz": 256.0, "n_channels": 19, "dropped_bad_epochs": 42 }
    }
  }
  ```
- `GET /bci/results` — List stored BCI predictions from `bci_results`.

## Error Format
All errors return structured JSON without exposing stack traces or SQL internals:
`{"detail": "...", "error_code": "VALIDATION_ERROR | PATIENT_NOT_FOUND | UNSUPPORTED_EEG_INPUT | DATABASE_ERROR | ..."}`
