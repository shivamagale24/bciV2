# Test & Coverage Summary (`docs/TEST_COVERAGE.md`)

## Test Suite Execution Summary

| Component | Command | Result | Coverage |
|---|---|---|---|
| **BCI Pipeline** | `pytest bci/tests -v --cov=bci/src --cov-report=term-missing` | **6 passed** | **42%** total (`features.py`: 93%, `loader.py`: 67%, `predict.py`: 67%, `preprocess.py`: 53%; `train.py`/`evaluate.py` exercised directly via CLI) |
| **FastAPI Backend** | `pytest backend/tests -v --cov=backend/app --cov-report=term-missing` | **9 passed** | **92%** total across `backend/app` (769 statements, 63 missed) |
| **React Frontend** | `npm test -- --run` (Vitest + React Testing Library) | **3 passed** | Functional UI, form validation, auth, and BCI workflow verified |

*Note: Backend integration tests run against an isolated in-memory SQLite database via FastAPI `dependency_overrides[get_db]`, as a live MySQL server is not running in this local sandbox. Production and Docker Compose configurations target MySQL 8 via `mysql+pymysql` and Alembic.*

## Stage-I Report Test Cases (TC01–TC10)

| ID | Module | Test Scenario | Implemented Test | Status |
|---|---|---|---|---|
| **TC01** | Patient | Register valid patient | `test_tc01_tc02_tc10_patient_register_validation_and_retrieve` | PASSED |
| **TC02** | Patient | Submit missing required field | `test_tc01_tc02_tc10_patient_register_validation_and_retrieve` | PASSED |
| **TC03** | Appointment | Create valid appointment | `test_tc03_tc04_appointments_valid_and_invalid_date` | PASSED |
| **TC04** | Appointment | Submit invalid date | `test_tc03_tc04_appointments_valid_and_invalid_date` | PASSED |
| **TC05** | ICU | Retrieve bed information | `test_tc05_icu_beds_retrieve_and_update` | PASSED |
| **TC06** | Billing | Create valid billing record | `test_tc06_billing_valid_and_invalid` | PASSED |
| **TC07** | EEG | Load supported EEG file | `test_tc07_load_supported_bids_and_bdf_file` & `test_tc07_tc08_bci_process_and_unsupported_error` | PASSED |
| **TC08** | EEG | Submit unsupported file | `test_tc08_reject_unsupported_eeg_file_and_dataset_id` & `test_tc07_tc08_bci_process_and_unsupported_error` | PASSED |
| **TC09** | API | Send invalid request | `test_tc09_invalid_requests_and_safe_db_error` | PASSED |
| **TC10** | Database | Retrieve stored patient | `test_tc01_tc02_tc10_patient_register_validation_and_retrieve` | PASSED |
