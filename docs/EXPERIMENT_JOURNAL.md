# Experiment Journal & Checkpoint Log (ML-05)

## Checkpoint 1 (CP-1): Inventory Reconciliation & Censoring Detection
- **Observation**: Initial synthetic run had `0` reconciliation mismatches because the injected mismatch subtracted from `leftover_units` on a day that happened to sell out (`leftover == 0`).
- **Action**: Updated `ml/pipeline/data_loader.py` to add `units_prepared += 4` on two designated mismatch rows (`2026-10-21` and `2026-10-30`) without recording disposal, and calibrated kitchen prep buffer (`0.94–1.24 × trend`).
- **Outcome**: Verified `486` MATCHED, `2` DOCUMENTED_DISPOSAL, `2` MISMATCH rows, and `169` stock-out censored services across `490` records.

## Checkpoint 2 (CP-2): Event Calendar & Synthetic Provenance
- **Action**: Separated synthetic data into `data/synthetic/` with explicit `data_origin='SYNTHETIC'` and `is_synthetic=True` columns, leaving `data/raw/` empty for real/Kaggle CSVs with a column inspector (`--inspect`).

## Checkpoint 3 (CP-3): Baseline vs Candidate Model Tuning
- **Run 1 (`35` days, unregularized `GradientBoosting max_depth=3, n_estimators=180`)**: Overfit training set (`train_mae=4.723` vs `test_mae=13.931`, `test_rmse=19.889`), slightly trailing `SeasonalRollingBaseline` (`test_rmse=19.351`).
- **Run 2 (`49` days, regularized `GradientBoosting max_depth=2, n_estimators=100, subsample=0.85, min_samples_leaf=4`)**: Eliminated overfitting (`train_mae=9.728`, `test_mae=9.140`, `test_rmse=12.002`, `test_r2=0.9271`), beating baseline RMSE (`12.042`).
- **Serialization Fix**: Moved `SeasonalRollingBaseline` from `train_models.py` into `ml/training/baseline.py` so `joblib.load` never fails on `__main__` resolution inside Flask/Pytest.

## Checkpoint 4 & 5 (CP-4, CP-5): Newsvendor Penalties, Shelf-Life Caps & Live Acceptance Tests
- **Outcome**: Verified `NFR-01` caps (`High` perishability / `<=4h` shelf life capped at `+12%` over forecast even under extreme shortage penalties) and verified `AT-01`, `AT-02`, and `AT-03` via automated `pytest` assertions.

## Checkpoint 6 (CP-6): Dedicated Real-World Kaggle Benchmark (`KAGGLE_FOOD_DEMAND`)
- **Context**: Added 5 Kaggle CSVs in `data/raw/` (`456,548` rows in `train.csv`). Schema audit confirmed `units_prepared`, `leftover_units`, `service_date`, `meal_slot`, `day_type`, and `event_flag` are missing in Kaggle, so merging with the canteen DB would require fabricating fields.
- **Design Decision**: Built an isolated benchmark pipeline (`ml/kaggle_benchmark/pipeline.py`) joining `train.csv` + `meal_info.csv` + `fulfilment_center_info.csv`, tagged `KAGGLE_FOOD_DEMAND` (`is_synthetic=False`), with strict chronological split (`weeks 1–125` train / `weeks 126–145` test).
- **Result**: `HistGradientBoosting` reduced holdout MAE from `118.766` (rolling baseline) to `69.802` (`-41.2%`) and RMSE from `289.757` to `156.560` (`R² = 0.8073`).
