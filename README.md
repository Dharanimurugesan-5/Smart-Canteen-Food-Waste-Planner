# Smart Canteen Food Waste Planner

A full-stack campus canteen demand forecasting, inventory reconciliation, and shelf-life-safe preparation planning web application (**Project Code: ML-05**).

It helps canteen managers reduce daily food waste without causing frequent stock-outs by combining MySQL operational tracking, Scikit-learn demand forecasting with 90% prediction intervals, and Newsvendor cost-policy simulation.

---

## Features and Modules

### Frontend Pages (Dark-Mode SaaS Dashboard)
1. **Login Page** — Authenticated manager sign-in and session logout (`Bearer` token auth).
2. **Operations Overview (Dashboard)** — Real-time KPIs (total food items, prepared, sold, leftover, food waste %, next-service predicted demand, recommended prep quantity, estimated waste cost, lost-sales estimate), 14-day daily area chart, weekly bar chart, and next-service forecast table.
3. **Food Item Management** — Full CRUD for menu items, unit costs, selling prices, price bands, perishability levels, and safe shelf-life hours.
4. **Inventory & Reconciliation Audit** — Logs daily prepared, sold, leftover, and documented disposal quantities; detects reconciliation mismatches (`Prepared != Sold + Leftover + Disposal`) and early stock-out censoring.
5. **Demand Forecasting** — Runs live ML demand predictions with 90% prediction intervals, compares actual vs. predicted demand, and displays benchmark metrics (`MAE`, `RMSE`, `R²`, `MAPE`).
6. **Preparation Recommendations** — Computes cost-aware, shelf-life-capped preparation quantities with explanations and supports manager quantity overrides with audit reasons.
7. **Food Waste Analytics** — Daily, weekly, and item-wise waste percentages, financial waste costs, and high-wastage item alerts.
8. **Three-Policy Scenario Simulator** — Interactive sliders for shortage penalty, waste penalty, event status, and perishability comparing **Conservative**, **Balanced**, and **High-Service** policies.
9. **Reports** — Generates Daily, Weekly, Food Waste, and Demand Forecast reports with **CSV** and **PDF** export.
10. **Settings & Calendar** — Manages cost multipliers, shelf-life safety buffer caps, campus events calendar (including cancellations), unusual closure day corrections, and dataset status.

### Backend, Database & ML Modules
- **Flask REST API (`backend/`)** — Modular architecture (`routes/`, `services/`, `models/`, `utils/`) with input validation, centralized JSON error handling, and ReportLab PDF/CSV generation.
- **MySQL 8.0 Database (`database/`)** — 10 relational tables with primary/foreign keys and seed scripts.
- **ML Pipelines (`ml/`)** — Data loader & raw CSV schema inspector, EDA visualizations, operational demand model (`GradientBoosting` + quantile/conformal intervals), and an isolated Kaggle Food Demand benchmark (`ml/kaggle_benchmark/`).

---

## Technologies Used

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, Vite, Tailwind CSS (Dark Mode), Recharts, Lucide Icons, React Router |
| **Backend** | Python 3.13, Flask 3.0, Flask-SQLAlchemy, ReportLab, itsdangerous, Werkzeug, python-dotenv |
| **Database** | MySQL 8.0 (`mysql-connector-python`, SQLAlchemy 2.0) |
| **Machine Learning** | Pandas, NumPy, Scikit-learn, Matplotlib, Joblib |
| **Testing & Containers** | Pytest, Docker, Docker Compose, Nginx |

---

## Project Folder Structure

```text
Smart-Canteen-Food-Waste-Planner/
├── README.md
├── requirements.txt
├── environment.yml
├── .env.example
├── .gitignore
├── docker-compose.yml
├── data/
│   ├── raw/                        # Drop-in folder for external Kaggle/canteen CSVs (raw CSVs excluded from Git)
│   ├── processed/                  # Cleaned & reconciled dataset + validation summary
│   └── synthetic/                  # Clearly labelled SYNTHETIC baseline dataset (490 rows)
├── database/
│   ├── schema.sql                  # Full MySQL 8.0 DDL (10 tables)
│   ├── seed.sql                    # Initial manager user, cost settings, menu items, events, closures
│   └── init_db.py                  # Automated MySQL initializer and seeder
├── ml/
│   ├── pipeline/                   # data_loader.py (raw CSV inspector + synthetic generator), preprocessing.py
│   ├── eda/                        # eda_analysis.py + generated Matplotlib charts (outputs/)
│   ├── training/                   # baseline.py, train_models.py, decision_engine.py
│   ├── artifacts/                  # Saved demand_model_bundle.joblib + model_evaluation.json
│   └── kaggle_benchmark/           # Isolated Kaggle Food Demand benchmark (pipeline.py + outputs/)
├── backend/
│   ├── app.py                      # Flask application factory
│   ├── config.py                   # Environment-based MySQL & app config
│   ├── extensions.py               # SQLAlchemy instance
│   ├── models/                     # ORM entity models
│   ├── routes/                     # 10 modular REST API blueprints
│   ├── services/                   # ML inference, reconciliation, recommendations, reports, seeding
│   └── utils/                      # Auth tokens, validators, error handlers
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── src/
│       ├── api/                    # Fetch client with Bearer auth & report export
│       ├── components/             # Layout shell, KPI cards, ProtectedRoute
│       ├── context/                # AuthContext, ToastContext
│       └── pages/                  # All 10 application pages
├── tests/                          # Unit, API CRUD, Kaggle benchmark, and Acceptance Tests (AT-01..AT-03)
└── docs/                           # SRS report, API docs, model evaluation, experiment journal, deployment guide
```

---

## Installation Instructions

1. **Clone the repository**:
   ```bash
   git clone https://github.com/Dharanimurugesan-5/Smart-Canteen-Food-Waste-Planner.git
   cd Smart-Canteen-Food-Waste-Planner
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
   *(Optional Conda environment: `conda env create -f environment.yml && conda activate smart-canteen-ml05`)*

3. **Install Frontend dependencies**:
   ```bash
   cd frontend
   npm install
   cd ..
   ```

---

## MySQL Database Setup

1. Ensure **MySQL Server 8.0** is installed and running on port `3306`.
2. Create a local `.env` file from `.env.example` (never commit `.env` to GitHub):
   ```bash
   copy .env.example .env
   ```
3. Open `.env` and set your actual `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE` (`smart_canteen_db`), `INITIAL_MANAGER_PASSWORD`, and a strong random `SECRET_KEY`.
4. Initialize the schema and seed initial records:
   ```bash
   python -m database.init_db
   ```
   *(Alternatively, run `database/schema.sql` followed by `database/seed.sql` directly in MySQL Workbench or CLI.)*

---

## Running the Backend & Frontend

### 1. Start the Flask Backend
```bash
python -m backend.app
```
- API runs on `http://localhost:5000` (health endpoint: `GET http://localhost:5000/api/health`).

### 2. Start the React Frontend
In a separate terminal:
```bash
cd frontend
npm run dev
```
- Application opens at `http://localhost:5173`.

### 3. Run Automated Tests
```bash
pytest -v
```
*(Runs unit, integration, Kaggle benchmark, and acceptance tests `AT-01`, `AT-02`, and `AT-03` using an isolated test database.)*

---

## Login Instructions

- Open `http://localhost:5173/login`.
- Sign in using the canteen manager account initialized in your local MySQL `users` table during `python -m database.init_db` (or `database/seed.sql`).
- Default credentials are **not** published in documentation for security; check your local database initialization setup or reset/create a manager password hash locally via `werkzeug.security.generate_password_hash` and update the `users` table before deployment.

---

## Dataset Information & Provenance

This project maintains strict separation between operational synthetic data and external benchmark data (see [docs/DATA_SOURCE_AND_LICENSING.md](docs/DATA_SOURCE_AND_LICENSING.md)):

1. **Canteen Operational Baseline (`SYNTHETIC`)**:
   - Located at `data/synthetic/synthetic_canteen_demand.csv` (`490` rows across `49` days, `5` items, `2` meal slots) and processed into `data/processed/canteen_processed.csv`.
   - Explicitly labelled `data_origin = "SYNTHETIC"` (`is_synthetic = True`) for development and validation of inventory reconciliation, stock-out censoring, and policy simulation.
2. **External Kaggle Food Demand Benchmark (`KAGGLE_FOOD_DEMAND`)**:
   - Designed for Kaggle's *Food Demand Forecasting* dataset (`train.csv`, `test.csv`, `meal_info.csv`, `fulfilment_center_info.csv`, `sample_submission.csv` — `456,548` weekly order rows across `77` centers and `51` meals).
   - **Licensing Notice**: Raw Kaggle CSV files (`data/raw/*.csv`) are **excluded from this GitHub repository** via `.gitignore` because third-party competition datasets are not redistributed here. To run the Kaggle benchmark locally, download the dataset directly from Kaggle into `data/raw/` and run:
     ```bash
     python -m ml.kaggle_benchmark.pipeline
     ```

---

## Machine Learning Model Details

### 1. Canteen Operational Demand Model (`ml/training/`)
- **Leakage-Free Chronological Split**: `350` training rows (`2026-10-01`–`2026-11-06`) and `120` holdout rows (`2026-11-07`–`2026-11-18`), excluding closure days and using `shift(1)` lagged/rolling features.
- **Censoring-Aware Target**: Applies a `1.18x` conservative uplift when `units_sold >= units_prepared` and `leftover_units == 0` so early stock-outs are not mistaken for unconstrained demand.
- **Models Evaluated (Holdout Set)**:
  - `SeasonalRollingBaseline`: MAE `8.906`, RMSE `12.042`, R² `0.9266`
  - `RidgeRegression`: MAE `11.514`, RMSE `14.725`, R² `0.8903`
  - `RandomForest`: MAE `9.300`, RMSE `12.022`, R² `0.9269`
  - **`GradientBoosting` (Selected)**: MAE `9.140`, **RMSE `12.002`**, **R² `0.9271`**
- **Uncertainty & Decision Engine**: Dual quantile `GradientBoostingRegressor` (`alpha = 0.10`, `0.90`) + conformal `q90 = 21.037` produce 90% prediction intervals, feeding a Newsvendor optimizer capped by perishability shelf-life limits (`High: +12%`, `Medium: +25%`, `Low: +40%`).

### 2. Isolated Kaggle Benchmark (`ml/kaggle_benchmark/`)
- **Chronological Split**: `390,907` train rows (`Weeks 1–125`) vs. `65,641` holdout rows (`Weeks 126–145`).
- **Models Evaluated**:
  - `KaggleRollingBaseline`: Test MAE `118.766`, RMSE `289.757`, R² `0.3399`
  - `RidgeRegression`: Test MAE `91.559`, RMSE `201.771`, R² `0.6799`
  - `RandomForest`: Test MAE `71.417`, RMSE `162.675`, R² `0.7919`
  - **`HistGradientBoosting` (Selected)**: **Test MAE `69.802`**, **RMSE `156.560`**, **R² `0.8073`**

---

## Documentation
- [Final Project Report](docs/FINAL_PROJECT_REPORT.md)
- [Model Evaluation Report](docs/MODEL_EVALUATION_REPORT.md)
- [Experiment Journal](docs/EXPERIMENT_JOURNAL.md)
- [Test Cases & Results](docs/TEST_CASES_AND_RESULTS.md)
- [Requirements Traceability](docs/REQUIREMENTS_TRACEABILITY.md)
- [Data Source & Licensing](docs/DATA_SOURCE_AND_LICENSING.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
