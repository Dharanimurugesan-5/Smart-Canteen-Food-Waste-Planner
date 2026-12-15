# Test Cases & Verification Results (ML-05)

## 1. Automated Pytest Suite Summary
- **Command Executed**: `pytest -v --tb=short`
- **Result**: **13 passed, 0 failed** (`16.69s`)
- **Log Files**: `tests/logs/pytest_report.txt` and `tests/logs/acceptance_test_results.json`

## 2. Official Acceptance Tests (`AT-01`, `AT-02`, `AT-03`)

| Test ID | Instructor / Input Condition | Observed Evidence (from `tests/logs/acceptance_test_results.json`) | Status |
| :--- | :--- | :--- | :---: |
| **AT-01** | Popular item sells out early (`prepared=100, sold=100, leftover=0`) | `stockout_censored=true`, `estimated_unconstrained_demand=118.0` (> `100` observed sales) | **PASS** |
| **AT-02** | Planned event on `2026-11-28` is cancelled | Before cancel: `event_flag=1`, `predicted_demand=122.51`, `recommended_qty=125`. After cancel: `event_flag=0`, `predicted_demand=80.2`, `recommended_qty=81`. | **PASS** |
| **AT-03** | Shortage penalty increased from `₹20.0` to `₹180.0` | Balanced `recommended_qty` rises `75 -> 89`; `expected_waste_cost` rises `₹87.36 -> ₹418.74`; `total_expected_cost` shifts `₹232.96 -> ₹629.34`. | **PASS** |

## 3. Unit & Integration Test Coverage
1. `test_synthetic_dataset_has_60_plus_rows_and_clear_label` — Verified `490 >= 60` rows, `SYNTHETIC` tags, and all 9 required fields.
2. `test_kaggle_raw_csv_inspector_identifies_missing_fields` — Verified missing field detection & supplementary plan on partial CSV.
3. `test_fr01_reconciliation_checks` — Verified `MATCHED`, `DOCUMENTED_DISPOSAL`, and `MISMATCH` logic.
4. `test_preprocessing_and_model_training_artifacts` — Verified chronological split, model bundle creation, and metrics.
5. `test_nfr01_shelf_life_cap_prevents_unsafe_overprep` — Verified safety cap under extreme shortage penalty (`500.0`).
6. `test_auth_and_protected_routes` — Verified `401` when unauthenticated and `200` on `/api/auth/me`.
7. `test_dashboard_kpis_and_series` — Verified live KPIs and daily/weekly series.
8. `test_food_items_crud` — Verified `POST`, `PUT`, `DELETE` persistence.
9. `test_inventory_mismatch_and_analytics_and_reports` — Verified mismatch flag + CSV/PDF binary generation (`%PDF`).
10. `test_manager_override_and_closure_correction` — Verified saved manager override and `0` demand on closed date.
11. `test_kaggle_data_loader_joins_and_tags_provenance` — Verified `456,548` joined Kaggle rows, `KAGGLE_FOOD_DEMAND` tag (`is_synthetic=False`), and leakage-free chronological split (`weeks <= 125` vs `> 125`).
12. `test_kaggle_benchmark_artifacts_and_separation` — Verified saved Kaggle metrics, 3 benchmark PNG charts, and untouched `490`-row `SYNTHETIC` dataset.

## 4. Frontend Production Build Verification
- **Command**: `cd frontend && npm.cmd run build`
- **Result**: Exit code `0`, `2012 modules transformed`, built `dist/index.html`, CSS (`23.79 kB`), and JS (`686.87 kB`) with zero build errors.
