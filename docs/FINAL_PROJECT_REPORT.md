# Final Project Report — ML-05: Smart Canteen Food Waste Planner

## 1. Cover & Abstract
- **Project Code**: ML-05  
- **Project Title**: Smart Canteen Food Waste Planner  
- **Domain**: Demand Forecasting + Cost-Aware Decision Analytics  
- **Abstract**: Campus canteens face daily trade-offs between food waste from overproduction and student dissatisfaction from early stock-outs. Because observed point-of-sale counts understate true demand whenever an item sells out early (right-censoring), naive historical averages perpetuate shortages, while uncalibrated buffers create costly spoilage. This project delivers a complete full-stack web application (React + Tailwind CSS dark-mode dashboard, Python Flask REST API, MySQL 8.0 database, and Scikit-learn forecasting pipeline) that reconciles daily kitchen inventories (`FR-01`), detects stock-out censoring (`FR-03`), trains and evaluates a seasonal/rolling baseline against regularized Gradient Boosting (`FR-02`) with 90% prediction intervals (`FR-05`), and simulates Conservative, Balanced, and High-Service preparation policies (`FR-04`) under strict food-safety shelf-life constraints (`NFR-01`). Automated verification confirms all 11 unit, integration, and acceptance tests (`AT-01`, `AT-02`, `AT-03`) pass.

---

## 2. Problem & Objectives
- **Problem Statement**: *How much of each menu item should a campus canteen prepare to reduce waste without causing frequent stock-outs?*
- **Decision User**: Canteen Operations Manager.
- **Measurable Objectives**:
  - `FR-01`: Audit `units_prepared = units_sold + leftover_units` when no other disposal is documented.
  - `FR-02`: Build a seasonal/rolling baseline and ML demand model using a leakage-free chronological split.
  - `FR-03`: Flag stock-out censoring and estimate safe preparation quantities.
  - `FR-04`: Simulate expected waste cost and lost-sales cost across Conservative, Balanced, and High-Service policies.
  - `FR-05`: Display per-item prediction intervals and record manager overrides with reasons.
- **Exclusions**: No automated food-safety judgments (`NFR-01`); system enforces configurable shelf-life buffer caps and leaves final kitchen safety inspection to human staff.

---

## 3. Literature & Sources
1. Petropoulos, F., et al. (2022). *Forecasting: theory and practice*. International Journal of Forecasting — seasonal rolling baselines, prediction intervals, and intermittent/retail demand forecasting.
2. Arrow, K. J., Harris, T., & Marschak, J. (1951). *Optimal Inventory Policy*. Econometrica — Newsvendor critical-fractile formulation balancing overage (waste) cost vs. underage (shortage) penalty.
3. Conrad, S. A. (1976). *Sales Data and the Estimation of Demand*. Operational Research Quarterly — accounting for right-censored demand during stock-outs.
4. **Dataset License & Permission Statement**: Currently operates on a transparently labelled `SYNTHETIC` baseline (`490` rows, `seed=42`, `data_origin='SYNTHETIC'`) generated exclusively for development and testing. No fabricated real-world canteen observations are claimed. A raw Kaggle/canteen CSV inspector (`ml/pipeline/data_loader.py --inspect`) is built and ready for real data drop-in under `data/raw/`.

---

## 4. Data & Exploratory Data Analysis (EDA)
- **Minimum Official Schema**: `service_date`, `meal_slot`, `item_id`, `units_prepared`, `units_sold`, `leftover_units`, `price_band`, `event_flag`, `day_type`.
- **Cleaning & Audit Summary**:
  - `490` total records (`470` open services, `20` closure-day records across `2026-10-01` to `2026-11-18`).
  - `0` missing values after validation; `486` MATCHED, `2` DOCUMENTED_DISPOSAL, `2` MISMATCH (`FR-01`); `169` stock-out censored services (`FR-03`).
  - IQR Outlier Check: `0` outliers in `units_sold` (`upper_bound=193.38`), `24` high-leftover outliers (`> 25.0` units), reflecting overproduction before low-turnout services.
  - Seasonality (`units_sold` mean): `Exam` (`90.82`) > `Weekday` (`76.15`) > `Weekend` (`42.68`); `Lunch` (`78.42`) > `Snacks` (`57.06`); `Event=1` (`93.62`) vs `Event=0` (`65.33`).
- **Labelled Visualizations (`ml/eda/outputs/`)**:
  1. `01_daily_demand_trend_and_events.png`
  2. `02_item_waste_and_stockout_rate.png`
  3. `03_seasonality_daytype_mealslot.png`
  4. `04_outliers_and_reconciliation.png`

---

## 5. Design & Methods
- **System Architecture**: React 18 + Vite + Tailwind CSS (dark-mode SaaS UI) -> Flask REST API (`routes/`, `services/`, `models/`, `utils/`) -> MySQL 8.0 (`database/schema.sql`, 10 relational tables) + Scikit-learn `.joblib` inference bundle.
- **Train/Test Strategy**: Strict chronological split (`350` train rows `2026-10-01`..`2026-11-06`, `120` holdout test rows `2026-11-07`..`2026-11-18`) excluding closure days (`NFR-03`), with strictly lagged `shift(1)` rolling demand features.
- **Model & Policy Rationale**: `GradientBoostingRegressor` captures non-linear interactions across `item_id`, `meal_slot`, `day_type`, and `event_flag`, paired with quantile (`0.10`/`0.90`) + conformal uncertainty bounds and Newsvendor optimization capped by `PERISHABILITY_MAX_OVERPREP_CAP` (`+12%` High, `+25%` Medium, `+40%` Low).

---

## 6. Results & Experiments
- **Model Comparison (Holdout Test Set — Canteen `SYNTHETIC` Pipeline)**:
  - `SeasonalRollingBaseline`: MAE `8.906`, RMSE `12.042`, R² `0.9266`
  - `RidgeRegression`: MAE `11.514`, RMSE `14.725`, R² `0.8903`
  - `RandomForest`: MAE `9.300`, RMSE `12.022`, R² `0.9269`
  - `GradientBoosting (Selected)`: MAE `9.140`, **RMSE `12.002`**, **R² `0.9271`**
- **Dedicated Real-World Kaggle Benchmark (`KAGGLE_FOOD_DEMAND`, `456,548` rows, Weeks `1–125` Train / `126–145` Test)**:
  - `KaggleRollingBaseline`: MAE `118.766`, RMSE `289.757`, R² `0.3399`
  - `RidgeRegression`: MAE `91.559`, RMSE `201.771`, R² `0.6799`
  - `RandomForest`: MAE `71.417`, RMSE `162.675`, R² `0.7919`
  - `HistGradientBoosting (Selected)`: **MAE `69.802`**, **RMSE `156.560`**, **R² `0.8073`**
- **Top 3 Error Examples (`SYNTHETIC` Holdout)**: Largest holdout residuals (`33.97`, `31.02`, `30.88`) all occurred on stock-out censored services where unconstrained demand jumped above historical averages.
- **Acceptance Test Results (`tests/logs/acceptance_test_results.json`)**: `AT-01`, `AT-02`, and `AT-03` all **PASSED**.

---

## 7. Safety & Limitations
- **Data Suitability & Separation**: Canteen operational metrics (`FR-01`, `FR-03`, `FR-04`, `NFR-01`) run on the clearly labelled `SYNTHETIC` dataset (`490` rows), while real-world demand forecasting (`FR-02`) is additionally validated on `KAGGLE_FOOD_DEMAND` (`456,548` rows). The two datasets are kept strictly separate because Kaggle provides weekly center-level `num_orders` and lacks daily `units_prepared`, `leftover_units`, `service_date`, `meal_slot`, `day_type`, `event_flag`, `perishability`, and `shelf_life_hours`.
- **Censoring Approximation**: The `1.18x` right-censoring uplift is a conservative heuristic; true unconstrained demand requires 2+ days of observed spot counts during stock-outs.
- **Food Safety (`NFR-01`)**: Software never certifies food safety; shelf-life buffer caps constrain overproduction, while managers retain override control and responsibility.
- **Privacy**: No student personal data is collected; all records are aggregate item-slot counts.

---

## 8. Conclusion & Appendix
- **Practical Findings**: Combining censoring-aware demand forecasting with Newsvendor cost simulation and shelf-life caps provides transparent, auditable daily preparation plans and exposes waste vs. stock-out trade-offs clearly to canteen managers.
- **Future Improvements**: Integrate real canteen POS exports into `data/raw/`, incorporate weather/temperature features, and retrain periodically via scheduled pipelines.
- **Key Artifacts**: `database/schema.sql`, `ml/artifacts/demand_model_bundle.joblib`, `ml/eda/outputs/*.png`, `tests/logs/acceptance_test_results.json`.
