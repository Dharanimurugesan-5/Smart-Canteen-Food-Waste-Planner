# Model Evaluation Report (ML-05)

## 1. Training & Evaluation Protocol
- **Dataset Origin**: `SYNTHETIC` (`490` total rows across `49` calendar days, `5` menu items, `2` meal slots; `470` open service rows after excluding `20` documented closure-day rows per `NFR-03`).
- **Target Variable**: `estimated_unconstrained_demand` (applies a `1.18x` conservative right-censoring uplift when `units_sold >= units_prepared` and `leftover_units == 0` on open service days per `FR-03`).
- **Leakage-Free Chronological Split**:
  - **Train Split**: `350` open-service rows (`2026-10-01` to `2026-11-06`)
  - **Holdout Test Split**: `120` open-service rows (`2026-11-07` to `2026-11-18`)
  - **Lag/Rolling Features**: `lag_1_demand`, `rolling_3_mean_demand`, `rolling_7_mean_demand`, `rolling_7_std_demand` computed strictly from past open services (`shift(1)`).

## 2. Benchmark Comparison Table (Holdout Test Set)

| Model | Baseline? | Train MAE | Test MAE | Test RMSE | Test R² | Test MAPE |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **SeasonalRollingBaseline** | Yes | 12.510 | 8.906 | 12.042 | 0.9266 | 14.18% |
| **RidgeRegression** | No | 13.934 | 11.514 | 14.725 | 0.8903 | 23.34% |
| **RandomForest** | No | 8.449 | 9.300 | 12.022 | 0.9269 | 14.37% |
| **GradientBoosting (Selected)** | No | 9.728 | 9.140 | **12.002** | **0.9271** | 15.29% |

- **Selected Model**: `GradientBoosting` (`model_version: ml05-demand-v1.0`) achieved the lowest test `RMSE` (`12.002`) and highest test `R²` (`0.9271`).
- **Uncertainty Quantification (`FR-05`)**: Dual quantile `GradientBoostingRegressor` models (`alpha = 0.10`, `alpha = 0.90`) combined with holdout conformal absolute residual `q90 = 21.037`.

## 3. Per-Item Holdout Error Breakdown (CP-3)

| Item Code | Item Name | Test Samples | MAE | RMSE | Mean Actual | Mean Predicted |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `ITEM-01` | Masala Veg Thali | 24 | 9.415 | 12.458 | 77.42 | 75.24 |
| `ITEM-02` | Paneer Biryani Bowl | 24 | 7.464 | 10.691 | 56.71 | 57.22 |
| `ITEM-03` | Samosa & Chutney (2pc) | 24 | 10.355 | 12.849 | 97.33 | 95.56 |
| `ITEM-04` | Curd Rice & Pickle | 24 | 6.869 | 8.882 | 48.96 | 47.53 |
| `ITEM-05` | Grilled Sandwich Combo | 24 | 11.598 | 14.382 | 75.33 | 75.30 |

## 4. Top 3 Holdout Error Examples (`SYNTHETIC` Pipeline)
1. `2026-11-10` · `Lunch` · `ITEM-01 Masala Veg Thali`: Sold `148` (censored -> unconstrained est `175.0`), predicted `141.03`, abs error `33.97`.
2. `2026-11-11` · `Snacks` · `ITEM-03 Samosa & Chutney (2pc)`: Sold `157` (censored -> unconstrained est `186.0`), predicted `154.98`, abs error `31.02`.
3. `2026-11-17` · `Snacks` · `ITEM-05 Grilled Sandwich Combo`: Sold `115` (censored -> unconstrained est `136.0`), predicted `105.12`, abs error `30.88`.

---

## 5. Dedicated Kaggle Demand Benchmark (`KAGGLE_FOOD_DEMAND`)
Executed separately in `ml/kaggle_benchmark/pipeline.py` using `train.csv`, `meal_info.csv`, and `fulfilment_center_info.csv` (`456,548` rows, weeks `1–145`, strictly isolated from the synthetic canteen pipeline and MySQL DB).

- **Chronological Split**: `390,907` train rows (`weeks 1–125`) / `65,641` holdout test rows (`weeks 126–145`) with `shift(1)` per-`(center_id, meal_id)` lag and rolling averages.

| Model | Baseline? | Train MAE | Train RMSE | Test MAE | Test RMSE | Test R² | Fit Time |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **KaggleRollingBaseline** | Yes | 146.693 | 407.960 | 118.766 | 289.757 | 0.3399 | 0.12s |
| **RidgeRegression** | No | 106.930 | 241.400 | 91.559 | 201.771 | 0.6799 | 2.27s |
| **RandomForest** | No | 70.621 | 139.013 | 71.417 | 162.675 | 0.7919 | 45.60s |
| **HistGradientBoosting (Selected)** | No | 73.094 | 138.647 | **69.802** | **156.560** | **0.8073** | 16.62s |

- **Saved Artifacts**: `ml/kaggle_benchmark/outputs/kaggle_evaluation.json`, `kaggle_model_bundle.joblib`, and 3 comparison charts (`01_kaggle_model_comparison.png`, `02_kaggle_weekly_actual_vs_predicted.png`, `03_kaggle_category_error_breakdown.png`).
- **Dataset Limitations**: Because `KAGGLE_FOOD_DEMAND` lacks `units_prepared`, `leftover_units`, `service_date`, `meal_slot`, `day_type`, `event_flag`, `perishability`, and `shelf_life_hours`, it validates real-world demand forecasting (`FR-02`) but cannot drive waste reconciliation (`FR-01`) or shelf-life preparation rules (`NFR-01`).
