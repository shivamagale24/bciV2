# NeuroCare-BCI: BCI Enabled Smart Hospital Management System

> **Disclaimer:** Academic prototype. Not a medical device. No diagnosis or clinical decision-making. Does not replace medical professionals or control clinical equipment.

## Overview

**NeuroCare-BCI** is a modular academic software prototype developed at the Department of Computer Engineering, Indira College of Engineering & Management (SPPU, Pune), combining:

1. **Offline EEG Signal Processing & Machine Learning Pipeline (`bci/`)**: Loads public motor-execution EEG recordings (NEMAR `nm000141`, Wairagkar et al. 2018), applies band-pass filtering, resampling, epoching, artifact rejection, statistical + Welch band-power feature extraction, and scikit-learn classification (`left_tap`, `right_tap`, `rest`).
2. **Smart Hospital Management System (`backend/` + `frontend/`)**: Provides JWT-authenticated, role-based web workflows for patient records, appointment scheduling, ICU bed occupancy management, billing, admin user management, and BCI classification execution + history tracking.

## Features

- **Role-Based Access Control (RBAC)**: Separate workflows for `admin`, `staff`, and `technical_operator`.
- **Hospital Modules**:
  - Patient registration, search, and record updates
  - Appointment scheduling and status updates
  - Visual ICU bed occupancy grid and patient assignment
  - Patient billing and payment status tracking
- **Offline BCI Processing**:
  - Automated BIDS dataset download (`make data`)
  - Cached preprocessing for responsive API inference (`POST /bci/process`)
  - Cross-subject (`GroupKFold`) and within-subject (`StratifiedKFold`) evaluation reports and plots
- **Security & Validation**:
  - `bcrypt` password hashing, `HS256` JWT tokens, Pydantic v2 input validation, SQLAlchemy parameterized queries, environment-based secrets, and safe JSON error responses.

## Architecture Diagram

```mermaid
flowchart LR
    UI["React + Tailwind Dashboard"] <-->|"REST JSON + JWT"| API["FastAPI Backend"]
    API <-->|"SQLAlchemy + Alembic"| DB["MySQL 8 Database"]
    API <-->|"Offline Inference (predict)"| BCI["BCI Pipeline (MNE-BIDS + SciPy + scikit-learn)"]
    RAW["NEMAR nm000141 (BIDS .bdf)"] --> BCI
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed layer descriptions.

## Tech Stack

- **BCI / ML (Python 3.12)**: NumPy, SciPy, pandas, scikit-learn (`1.6.1`), MNE-Python, mne-bids, joblib, matplotlib
- **Backend**: FastAPI, SQLAlchemy (`2.0.36`), Alembic, Pydantic v2, Uvicorn, python-jose (JWT), passlib + bcrypt
- **Database**: MySQL 8 (SQLite supported for fast local sandbox tests)
- **Frontend**: React 18 (Vite), React Router, Axios, Tailwind CSS
- **Testing & DevOps**: pytest + pytest-cov, Vitest + React Testing Library, Git

## Prerequisites

- Python 3.11+ (tested on Python 3.12.10)
- Node.js 18+ and npm
- MySQL 8 (optional; SQLite fallback `sqlite:///./neurocare.db` is enabled by default in `.env.example`)

## Quick Start (Local Development)

### 1. Create Virtual Environment & Install Requirements

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r bci/requirements.txt -r backend/requirements.txt
cd frontend && npm install && cd ..
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r bci/requirements.txt -r backend/requirements.txt
cd frontend && npm install && cd ..
```

### 2. Configure Environment

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**
```bash
cp .env.example .env
```
*(Edit `.env` to set `JWT_SECRET_KEY`, and optionally uncomment the `mysql+pymysql://...` `DATABASE_URL` if using a local MySQL 8 server instead of the default SQLite fallback.)*

### 3. Download Dataset & Train BCI Model
```bash
# Download first 5 subjects of NEMAR nm000141 automatically (use --all for all 14 subjects)
python bci/scripts/download_data.py --max-subjects 5

# Train 5 classifiers, evaluate, and save best_model.joblib + plots
python -m bci.src.train --config bci/configs/default.yaml
python -m bci.src.evaluate --config bci/configs/default.yaml
```

### 4. Run Database Migrations & Seed Dummy Data

**Windows (PowerShell):**
```powershell
Push-Location backend; ..\.venv\Scripts\python.exe -m alembic upgrade head; Pop-Location
.\.venv\Scripts\python.exe -m backend.app.db.seed
```

**macOS / Linux:**
```bash
(cd backend && alembic upgrade head)
python -m backend.app.db.seed
```

### 5. Start Backend & Frontend

**Terminal 1 — FastAPI Backend (port 8000):**
```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 — React Frontend (port 5173):**
```bash
cd frontend && npm run dev
```

- Frontend Dashboard: `http://localhost:5173`
- Backend API & Swagger Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

## Default Demo Logins (Dummy Academic Data Only)

| Role | Username | Password | Permitted Modules |
|---|---|---|---|
| `admin` | `admin` | `AdminDemo@123` | Users & System Info, Dashboard |
| `staff` | `staff` | `StaffDemo@123` | Patients, Appointments, ICU Beds, Billing, Dashboard |
| `technical_operator` | `operator` | `OperatorDemo@123` | BCI Processing, Results History, Dashboard |

## API Overview

- `GET /health` — API, DB, and BCI model status
- `POST /auth/login`, `POST /auth/register` *(admin)*, `GET /auth/me`, `GET /users` *(admin)*
- `GET /dashboard/summary`
- `GET/POST /patients`, `GET/PUT /patients/{id}`
- `GET/POST /appointments`, `PUT /appointments/{id}`
- `GET /icu/beds`, `PUT /icu/beds/{id}`
- `GET/POST /billing`, `PUT /billing/{id}`
- `GET /bci/datasets`, `POST /bci/process`, `GET /bci/results`

Full specification in [docs/API.md](docs/API.md).

## Model Results (Real Experimental Runs)

Evaluated on `sub-1` through `sub-5` of NEMAR `nm000141` (`v1.0.2`), 3-class motor execution (`left_tap`, `right_tap`, `rest`; 386 clean epochs after 150 µV peak-to-peak rejection; 171 features; chance accuracy = `0.3333`):

| Model | Cross-Subject Acc (GroupKFold) | Cross-Subject Macro F1 | Within-Subject Mean Acc (5-Fold) | Within-Subject Mean Macro F1 |
|---|---:|---:|---:|---:|
| **RandomForest** *(selected)* | **0.3964** | **0.3967** | 0.4156 (±0.1090) | 0.3510 (±0.1134) |
| LogisticRegression | 0.3756 | 0.3715 | **0.4325 (±0.0595)** | **0.4157 (±0.0499)** |
| SVM_RBF | 0.3627 | 0.3568 | 0.4303 (±0.1032) | 0.3292 (±0.0719) |
| KNN | 0.3446 | 0.3442 | 0.3738 (±0.0807) | 0.3223 (±0.0923) |
| DecisionTree | 0.3394 | 0.3387 | 0.3761 (±0.0662) | 0.3422 (±0.0707) |

See [docs/MODEL_REPORT.md](docs/MODEL_REPORT.md) and plots in `bci/reports/`.

## Dataset Citation & Licence

- **Dataset**: NEMAR `nm000141`, Version `v1.0.2` (Motor execution — voluntary finger tapping & rest, NOT motor imagery)
- **Licence**: `CC-BY-4.0` (DOI: `10.82901/nemar.nm000141`)
- **Citation**:
  > Wairagkar, M., Hayashi, Y., & Nasuto, S. J. (2026). Motor execution dataset from Wairagkar et al 2018 (Version v1.0.2) [Data set]. NEMAR. https://doi.org/10.82901/nemar.nm000141

Verified metadata and class counts are documented in [bci/DATASET.md](bci/DATASET.md).

## Testing Instructions

```bash
# BCI pipeline tests + coverage
pytest bci/tests -v --cov=bci/src --cov-report=term-missing

# FastAPI backend tests + coverage (TC01-TC10, RBAC, integration)
pytest backend/tests -v --cov=backend/app --cov-report=term-missing

# React frontend tests
cd frontend && npm test -- --run
```
See [docs/TEST_COVERAGE.md](docs/TEST_COVERAGE.md) and [docs/CHECKLIST.md](docs/CHECKLIST.md).

## Limitations & Disclaimer

- **Not a medical device**: This software is strictly an academic research prototype. It provides no medical diagnosis, clinical decision-making, or control of clinical/life-support equipment.
- **Offline EEG only**: Classifies pre-recorded public BIDS datasets rather than live EEG headset streams.
- **Modest generalization**: Cross-subject accuracy (`39.64%`) reflects realistic inter-subject EEG variability on 19-channel recordings with statistical/Welch features.

## Project Team & Guide

- **Team Members**: Sparsh Bhalerao, Ayush Bhat, Shivam Agale, Atharva Shevate
- **Project Guide**: Dr. Rajesh Singh
- **Institution**: Department of Computer Engineering, Indira College of Engineering & Management, Pune (Affiliated to SPPU, 2026–27)
