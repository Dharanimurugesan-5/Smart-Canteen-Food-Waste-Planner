# Smart Canteen Food Waste Planner

A full-stack campus canteen demand forecasting, inventory reconciliation, and shelf-life-safe food preparation planning web application.

The system helps canteen managers reduce daily food waste while avoiding frequent stock-outs through MySQL-based operational tracking, Scikit-learn demand forecasting with 90% prediction intervals, and Newsvendor cost-policy simulation.

## Features and Modules

### Frontend Modules

The application provides a dark-mode dashboard with the following modules:

1. **Login Page** – Secure manager login and session logout using Bearer token authentication.
2. **Operations Dashboard** – Displays key performance indicators such as total food items, prepared quantity, sold quantity, leftovers, food waste percentage, predicted demand, recommended preparation quantity, and estimated costs. Includes daily and weekly charts.
3. **Food Item Management** – Add, view, update, and delete food items with unit costs, selling prices, price bands, perishability levels, and shelf-life information.
4. **Inventory and Reconciliation Audit** – Records prepared, sold, leftover, and disposal quantities. Detects inventory mismatches and early stock-out situations.
5. **Demand Forecasting** – Predicts food demand using machine learning, displays 90% prediction intervals, and compares actual and predicted demand using evaluation metrics.
6. **Preparation Recommendations** – Suggests cost-aware preparation quantities while considering food perishability and shelf-life limits. Supports manager overrides with audit reasons.
7. **Food Waste Analytics** – Displays daily, weekly, and item-wise waste percentages, financial waste costs, and high-wastage item alerts.
8. **Scenario Simulator** – Compares Conservative, Balanced, and High-Service policies using shortage penalties, waste penalties, event status, and perishability settings.
9. **Reports** – Generates daily, weekly, food waste, and demand forecast reports with CSV and PDF export options.
10. **Settings and Calendar** – Manages cost multipliers, shelf-life safety buffers, campus events, event cancellations, unusual closure days, and dataset settings.

### Backend, Database, and Machine Learning Modules

- **Flask REST API:** Modular backend with routes, services, models, authentication, input validation, and centralized error handling.
- **MySQL Database:** Relational database with 10 tables, primary keys, foreign keys, and initialization scripts.
- **Machine Learning Pipelines:** Data loading, preprocessing, exploratory data analysis, model training, demand forecasting, and preparation decision-making.
- **Reporting:** Generates downloadable CSV and PDF reports.

## Technologies Used

| Layer | Technologies |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, Recharts, Lucide Icons, React Router |
| Backend | Python 3.13, Flask 3.0, Flask-SQLAlchemy, ReportLab, Werkzeug |
| Database | MySQL 8.0, mysql-connector-python, SQLAlchemy 2.0 |
| Machine Learning | Pandas, NumPy, Scikit-learn, Matplotlib, Joblib |
| Testing and Deployment | Pytest, Docker, Docker Compose, Nginx |

## Project Folder Structure

```text
Smart-Canteen-Food-Waste-Planner/
│
├── README.md
├── requirements.txt
├── environment.yml
├── .env.example
├── .gitignore
├── docker-compose.yml
│
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── extensions.py
│   ├── models/
│   ├── routes/
│   ├── services/
│   └── utils/
│
├── frontend/
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js
│   └── src/
│       ├── api/
│       ├── components/
│       ├── context/
│       └── pages/
│
├── database/
│   ├── schema.sql
│   ├── seed.sql
│   └── init_db.py
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── synthetic/
│
├── ml/
│   ├── pipeline/
│   ├── eda/
│   ├── training/
│   ├── artifacts/
│   └── kaggle_benchmark/
│
├── tests/
│
└── docs/
    ├── API_DOCUMENTATION.md
    ├── DATA_SOURCE_AND_LICENSING.md
    ├── DEPLOYMENT_GUIDE.md
    ├── EXPERIMENT_JOURNAL.md
    ├── FINAL_PROJECT_REPORT.md
    ├── MODEL_EVALUATION_REPORT.md
    ├── REQUIREMENTS_TRACEABILITY.md
    └── TEST_CASES_AND_RESULTS.md
```

## Installation Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/Dharanimurugesan-5/Smart-Canteen-Food-Waste-Planner.git

cd Smart-Canteen-Food-Waste-Planner
```

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

Alternatively, create the Conda environment:

```bash
conda env create -f environment.yml

conda activate smart-canteen-ml05
```

### 3. Install Frontend Dependencies

```bash
cd frontend

npm install

cd ..
```

## MySQL Database Setup

1. Install and start MySQL Server 8.0.
2. Make sure MySQL is running on port 3306.
3. Create a local `.env` file from `.env.example`.

For Windows:

```bash
copy .env.example .env
```

4. Open `.env` and configure the following values:

```env
MYSQL_USER=your_mysql_username
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=smart_canteen_db

INITIAL_MANAGER_USERNAME=manager
INITIAL_MANAGER_PASSWORD=your_strong_manager_password

SECRET_KEY=your_strong_random_secret_key
```

Use your own strong passwords and secret key. Never upload the `.env` file to GitHub.

5. Initialize the database and seed the initial records:

```bash
python -m database.init_db
```

The initialization process creates the required database tables and initial records. The manager account is configured using the environment variables.

## Running the Application

### 1. Start the Flask Backend

From the project root directory:

```bash
python -m backend.app
```

Backend API:

```text
http://localhost:5000
```

Health check endpoint:

```text
http://localhost:5000/api/health
```

### 2. Start the React Frontend

Open a separate terminal:

```bash
cd frontend

npm run dev
```

Frontend application:

```text
http://localhost:5173
```

### 3. Login

Open:

```text
http://localhost:5173/login
```

Sign in using the manager username and password configured in your local `.env` file during database initialization.

## Dataset Information and Provenance

The project maintains separate datasets for canteen operations and external machine learning benchmarking.

### 1. Canteen Operational Dataset

- Location: `data/synthetic/synthetic_canteen_demand.csv`
- Contains 490 rows across 49 days, 5 food items, and 2 meal slots.
- Clearly labelled as synthetic data.
- Used for developing and validating inventory reconciliation, demand forecasting, stock-out handling, and preparation recommendations.
- Processed data is available in `data/processed/canteen_processed.csv`.

### 2. External Kaggle Food Demand Dataset

The project includes a separate benchmarking pipeline designed for the Kaggle Food Demand Forecasting dataset.

The original dataset contains weekly order records from 77 fulfilment centres and 51 meals.

The five original Kaggle CSV files are not included in this GitHub repository because of redistribution licensing considerations.

To run the benchmark:

1. Download the dataset directly from Kaggle.
2. Place the required CSV files inside `data/raw/`.
3. Run:

```bash
python -m ml.kaggle_benchmark.pipeline
```

Refer to `docs/DATA_SOURCE_AND_LICENSING.md` for more information.

## Machine Learning Model Details

### 1. Canteen Operational Demand Model

The operational demand forecasting pipeline uses historical canteen data to predict future food demand.

Key techniques include:

- Chronological train-test splitting to avoid data leakage.
- Lagged and rolling demand features.
- Censoring-aware demand adjustment for early stock-outs.
- Gradient Boosting regression for demand prediction.
- Quantile regression and conformal calibration for 90% prediction intervals.
- Newsvendor optimization for cost-aware preparation recommendations.

**Selected Model:** GradientBoosting

| Metric | Holdout Result |
|---|---:|
| MAE | 9.140 |
| RMSE | 12.002 |
| R² | 0.9271 |

### 2. Kaggle Food Demand Benchmark

A separate benchmarking pipeline evaluates machine learning models using the external Kaggle Food Demand dataset.

**Selected Model:** HistGradientBoosting

| Metric | Test Result |
|---|---:|
| MAE | 69.802 |
| RMSE | 156.560 |
| R² | 0.8073 |

The Kaggle benchmark results are separate from the campus canteen operational model results.

Detailed evaluation results are available in `docs/MODEL_EVALUATION_REPORT.md`.

## Testing

The project uses Pytest for automated testing.

Run the test suite:

```bash
pytest -v
```

The tests cover:

- Authentication and protected API routes.
- Food item CRUD operations.
- Inventory reconciliation.
- Demand forecasting and waste analytics.
- Reports and exports.
- Manager overrides.
- Closure day corrections.
- Kaggle benchmark evaluation.
- Acceptance tests AT-01, AT-02, and AT-03.

**Latest local verification:** 13 tests passed.



## Future Scope

- Integration with real-time campus canteen sales data.
- Improved demand forecasting with additional historical records.
- Mobile-friendly manager interface.
- Integration with inventory and billing systems.
- Advanced analytics for long-term food waste reduction.


