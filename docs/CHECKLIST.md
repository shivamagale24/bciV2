# Project Completion Checklist (`docs/CHECKLIST.md`)

Based on Appendix E of `Stage_I_Report.pdf`. Items are ticked only when implemented and verified in this repository.

- [x] Requirements finalized. *(Reviewed `Stage_I_Report.pdf` SRS, DB, API, security, and test cases; assumptions documented in `docs/ASSUMPTIONS.md`.)*
- [x] Literature survey completed. *(Documented in `Stage_I_Report.pdf` Chapter 2.)*
- [x] Dataset source verified. *(NEMAR `nm000141` `v1.0.2` downloaded automatically via `bci/scripts/download_data.py`.)*
- [x] Dataset metadata documented. *(Verified from actual BIDS `eeg.json`, `channels.tsv`, `events.tsv`, and `participants.tsv` in `bci/DATASET.md`.)*
- [x] EEG preprocessing implemented. *(Band-pass 8–30 Hz, 256 Hz resampling, epoching `[-1.0, +0.5] s`, 150 µV artifact rejection, and caching in `bci/src/preprocess.py`.)*
- [x] Feature extraction implemented. *(171 named features: mean, std, variance, RMS, and 5-band Welch PSD in `bci/src/features.py`.)*
- [x] Machine learning model trained. *(5 scikit-learn pipelines trained and saved in `bci/models/best_model.joblib` via `bci/src/train.py`.)*
- [x] Evaluation metrics recorded. *(Real GroupKFold cross-subject and 5-fold within-subject metrics + plots saved in `bci/reports/metrics.json` and `docs/MODEL_REPORT.md`.)*
- [x] FastAPI backend implemented. *(All CRUD, auth/RBAC, dashboard, health, and `/bci/process` endpoints in `backend/app/`.)*
- [ ] MySQL database configured. *(MySQL 8 schema, Alembic migrations, and seed script are implemented for `mysql+pymysql`, with a SQLite fallback in `.env.example`; live MySQL execution was not verified in this environment because no local MySQL server is running—verified locally against SQLite.)*
- [x] React dashboard implemented. *(Login, Dashboard, Patients, Appointments, ICU Beds, Billing, BCI Processing, and Admin Users pages in `frontend/src/` with Vite production build passing.)*
- [x] Patient module tested. *(TC01, TC02, TC10 passing.)*
- [x] Appointment module tested. *(TC03, TC04 passing.)*
- [x] ICU module tested. *(TC05 passing.)*
- [x] Billing module tested. *(TC06 passing.)*
- [x] BCI integration tested. *(TC07, TC08, and `/bci/process` → `bci_results` DB persistence passing.)*
- [x] Security checks performed. *(JWT auth, bcrypt hashing, RBAC 401/403 tests, Pydantic validation, ORM parameterization, `.env` secret isolation, and safe DB error masking tested.)*
- [x] Final documentation reviewed. *(README, ARCHITECTURE, API, MODEL_REPORT, DEMO_SCRIPT, TEST_COVERAGE, ASSUMPTIONS, and DATASET.md completed.)*
