# Data Source, Provenance & Licensing Record (ML-05)

## 1. Official Data Policy
Per the **ML-05 Smart Canteen Food Waste Planner** specification (`Mini Project 1.pdf`, Section 05):
- **Minimum required schema (9 fields)**:
  `service_date`, `meal_slot`, `item_id`, `units_prepared`, `units_sold`, `leftover_units`, `price_band`, `event_flag`, `day_type`
- **Allowed dataset sources**:
  1. Canteen-approved manual daily log over 4+ weeks, OR
  2. Suitable Kaggle canteen/food-demand CSV dataset (with transparent column mapping and supplementary data plan for any missing fields), OR
  3. Transparently labelled synthetic demand + observed spot counts when real canteen data is not yet available.

## 2. Current Active Datasets & Strict Provenance Separation

### Track A — Kaggle Food Demand Benchmark (`KAGGLE_FOOD_DEMAND`)
- **Location**: `data/raw/` (left completely unchanged: `train.csv`, `test.csv`, `meal_info.csv`, `fulfilment_center_info.csv`, `sample_submission.csv`).
- **Origin Label**: `KAGGLE_FOOD_DEMAND` (`is_synthetic = False`).
- **Scope**: `456,548` joined weekly order rows across `145` weeks (`77` fulfilment centers × `51` meals).
- **SRS Limitations**: Contains weekly aggregate `num_orders`, pricing, and promotion flags (`emailer_for_promotion`, `homepage_featured`), **but lacks** `units_prepared`, `leftover_units`, `service_date`, `meal_slot`, `day_type`, `event_flag`, `perishability`, and `shelf_life_hours`. Therefore, it is benchmarked exclusively in `ml/kaggle_benchmark/` and **never merged into the canteen MySQL database**.

### Track B — ML-05 Canteen Operational Baseline (`SYNTHETIC`)
- **Location**: `data/synthetic/synthetic_canteen_demand.csv`.
- **Origin Label**: `SYNTHETIC` (`is_synthetic = True` in every record and in MySQL `demand_records`/`inventory_records`).
- **Row Count**: `490` records (`49` calendar days × `5` menu items × `2` meal slots), exceeding the `>= 60` minimum record rule.
- **License / Usage**: Internally generated deterministic synthetic benchmark (`seed=42`) created exclusively for operational reconciliation (`FR-01`), stock-out censoring (`FR-03`), three-policy simulation (`FR-04`), and shelf-life cap verification (`NFR-01`). **Never presented as actual observed canteen data.**

## 3. Kaggle / Canteen CSV Integration Workflow
When a Kaggle or canteen CSV is placed in `data/raw/<filename>.csv`:
1. Keep the original raw CSV file completely unchanged in `data/raw/`.
2. Inspect actual columns and missing fields before integration:
   ```bash
   python -m ml.pipeline.data_loader --inspect data/raw/<filename>.csv
   ```
3. Review `missing_required_fields` and `supplementary_data_plan` output.
4. Provide an explicit `column_mapping` dictionary to `load_raw_dataset(...)` and re-run `python -m ml.pipeline.preprocessing` and `python -m ml.training.train_models`.
