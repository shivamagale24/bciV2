# Demo Walkthrough Script (`docs/DEMO_SCRIPT.md`)

This script walks through every role and module end-to-end.

## 1. Prerequisites & Startup

```bash
# 1. Place NEMAR nm000141 (v1.0.2) BIDS files in bci/data/raw/
#    (https://data.nemar.org/nm000141/v1.0.2.zip)

# 2. Train & evaluate BCI classifiers (generates bci/models/best_model.joblib + reports)
make train

# 3. Run migrations and seed dummy data
make seed

# 4. Start FastAPI backend (port 8000) and React frontend (port 5173)
make backend
make frontend
```

Open the web UI at `http://localhost:5173` and Swagger API docs at `http://localhost:8000/docs`.

## 2. Role 1: Administrator (`admin` / `AdminDemo@123`)
1. Log in on `/login` using the **Administrator** demo account.
2. Observe the **Dashboard Overview** counts (patients, ICU beds, appointments, billing, BCI runs) and the academic prototype disclaimer in the footer.
3. Navigate to **Users & System** (`/users`):
   - Verify Backend Health (`status: ok`, `database: connected`, `bci_model_loaded: Ready`).
   - Register a new test user (e.g., `demo_staff2` with role `staff`) and confirm it appears in the users table.
4. Sign out.

## 3. Role 2: Hospital Staff (`staff` / `StaffDemo@123`)
1. Log in as `staff`. Notice the navigation shows Dashboard, Patients, Appointments, ICU Beds, and Billing (BCI Processing and Admin Users are hidden/restricted).
2. **Patients (`/patients`)**: Click **Register Patient**, submit a new dummy patient, search for their name, and click **Edit** to update their address.
3. **Appointments (`/appointments`)**: Select the newly created patient, choose a future date and time, click **Create Appointment**, and toggle its status to `completed`.
4. **ICU Beds (`/icu-beds`)**: View the color-coded ICU bed grid. Select an `available` bed (e.g. `ICU-103`), pick a patient, click **Assign / Occupy**, then verify it turns rose (`occupied`). Click **Free Bed** to restore availability.
5. **Billing (`/billing`)**: Create a new bill (`1500.00`), then click **paid** to update `payment_status`.
6. Sign out.

## 4. Role 3: Technical Operator (`operator` / `OperatorDemo@123`)
1. Log in as `operator`.
2. Navigate to **BCI Processing (`/bci`)**.
3. Select `sub-1_run-0` from the Subject/Run dropdown and click **Run EEG Classification**.
4. Observe the predicted motor-execution class (`left_tap`, `right_tap`, or `rest`), confidence score, class probability bars, and signal metadata (`256 Hz`, `19 channels`).
5. Confirm the new run is persisted at the top of the **Stored BCI Results History** table (`bci_results`).
6. Navigate back to **Dashboard** (`/`) and verify **BCI Runs** incremented.
