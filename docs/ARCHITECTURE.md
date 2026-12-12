# System Architecture (`docs/ARCHITECTURE.md`)

NeuroCare-BCI follows a modular layered architecture separating offline EEG signal processing and machine learning classification from hospital administrative operations, connected via a FastAPI REST backend and backed by MySQL 8 and a React dashboard.

## High-Level Architecture Diagram

```mermaid
flowchart TD
    A["Public EEG Dataset (NEMAR nm000141 v1.0.2 / BIDS .bdf)"] --> B["BCI Loader (mne-bids, validation)"]
    B --> C["Preprocessing Layer (8-30 Hz BP, 256 Hz resample, epochs, artifact rejection, cache)"]
    C --> D["Feature Extraction (Mean, Std, Variance, RMS, 5-Band Welch PSD)"]
    D --> E["ML Classification Pipeline (StandardScaler + RandomForest / LR / SVM / DT / KNN)"]
    E --> F["FastAPI Backend (Auth/JWT, RBAC, Validation, REST Endpoints)"]
    G["React + Tailwind Staff Dashboard"] <-->|"HTTPS / JSON + Bearer JWT"| F
    F <-->|"SQLAlchemy ORM + Alembic"| H["MySQL 8 Database (users, patients, appointments, icu_beds, billing, bci_results)"]
```

## Layer Responsibilities

1. **EEG Input & Validation Layer (`bci/src/loader.py`)**:
   - Reads BIDS recordings using `mne-bids` (`read_raw_bids`, `find_matching_paths`).
   - Resolves `dataset_id` values such as `sub-1_run-0` and rejects missing or unsupported formats with `UnsupportedEEGInputError`.
2. **Preprocessing Layer (`bci/src/preprocess.py`)**:
   - Configurable via `bci/configs/default.yaml`.
   - Resamples from `1024 Hz` to `256 Hz`, optionally applies a `50 Hz` notch filter, computes broadband epochs (`[-1.0, +0.5] s`) and `8–30 Hz` band-passed epochs, rejects epochs exceeding `150 µV` peak-to-peak, and caches processed epochs in `bci/data/cache/`.
3. **Feature Extraction Layer (`bci/src/features.py`)**:
   - Extracts `171` named features across 19 EEG channels (`4` statistical time-domain features on `8–30 Hz` epochs + `5` Welch PSD log-bandpower features across delta, theta, alpha/mu, beta, and gamma on broadband epochs).
4. **Classification Layer (`bci/src/train.py`, `evaluate.py`, `predict.py`)**:
   - Compares 5 scikit-learn pipelines (`LogisticRegression`, `SVM_RBF`, `RandomForest`, `DecisionTree`, `KNN`) using both cross-subject (`GroupKFold`) and within-subject (`StratifiedKFold`) validation.
   - Persists the selected pipeline (`bci/models/best_model.joblib`) and exposes `predict(dataset_id)` for fast cached inference.
5. **Backend Layer (`backend/app/`)**:
   - FastAPI application with Pydantic v2 validation, bcrypt password hashing, JWT authentication, role-based access control (`admin`, `staff`, `technical_operator`), structured JSON logging, and safe error handlers.
6. **Database Layer (`backend/app/models/`, `backend/alembic/`)**:
   - MySQL 8 relational schema managed via Alembic (`0001_initial_schema.py`) with foreign keys and check constraints across `users`, `patients`, `appointments`, `icu_beds`, `billing`, and `bci_results`.
7. **Frontend Layer (`frontend/src/`)**:
   - React 18 + Vite + Tailwind CSS single-page application with role-protected routes, interactive forms, ICU bed grid, BCI execution panel, and persistent academic prototype disclaimer.
