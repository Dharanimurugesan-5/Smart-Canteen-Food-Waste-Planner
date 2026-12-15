"""Tests for Stage 1 & 2: Data Loader, Kaggle Schema Inspector, FR-01, FR-02, FR-03, NFR-01."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ml.pipeline.data_loader import (
    REQUIRED_FIELDS,
    inspect_raw_dataset,
    load_active_dataset,
)
from ml.pipeline.preprocessing import check_reconciliation, run_preprocessing
from ml.training.decision_engine import recommend_preparation
from ml.training.train_models import train_and_evaluate


def test_synthetic_dataset_has_60_plus_rows_and_clear_label():
    df = load_active_dataset()
    assert len(df) >= 60
    assert (df["data_origin"] == "SYNTHETIC").all()
    assert bool(df["is_synthetic"].all())
    for col in REQUIRED_FIELDS:
        assert col in df.columns


def test_kaggle_raw_csv_inspector_identifies_missing_fields(tmp_path: Path):
    sample_kaggle = tmp_path / "kaggle_partial.csv"
    pd.DataFrame(
        {
            "date": ["2026-10-01", "2026-10-02"],
            "item_name": ["Thali", "Samosa"],
            "qty_sold": [80, 120],
            "price": [75, 25],
        }
    ).to_csv(sample_kaggle, index=False)

    report = inspect_raw_dataset(sample_kaggle, column_mapping={"date": "service_date", "qty_sold": "units_sold"})
    assert report["is_schema_complete"] is False
    assert "units_prepared" in report["missing_required_fields"]
    assert "leftover_units" in report["missing_required_fields"]
    assert len(report["supplementary_data_plan"]) >= 2


def test_fr01_reconciliation_checks():
    ok = check_reconciliation(100, 82, 18, 0)
    assert ok["reconciliation_status"] == "MATCHED"
    assert ok["reconciliation_diff"] == 0

    disp = check_reconciliation(100, 80, 17, 3)
    assert disp["reconciliation_status"] == "DOCUMENTED_DISPOSAL"
    assert disp["reconciliation_diff"] == 0

    bad = check_reconciliation(100, 80, 15, 0)
    assert bad["reconciliation_status"] == "MISMATCH"
    assert bad["reconciliation_diff"] == 5


def test_preprocessing_and_model_training_artifacts():
    clean_df, summary = run_preprocessing()
    assert summary["total_records"] >= 60
    assert summary["reconciliation_counts"]["MISMATCH"] >= 1
    assert summary["stockout_censored_records"] >= 1

    eval_report = train_and_evaluate(clean_df)
    assert len(eval_report["evaluation_table"]) >= 4
    assert eval_report["split_info"]["train_rows"] > 0
    assert eval_report["split_info"]["test_rows"] > 0


def test_nfr01_shelf_life_cap_prevents_unsafe_overprep():
    # Even with huge shortage penalty, a High-perishability 4h shelf-life item must remain capped
    rec = recommend_preparation(
        predicted_demand=100.0,
        ci_lower=85.0,
        ci_upper=120.0,
        unit_cost=20.0,
        shortage_penalty=500.0,
        perishability="High",
        shelf_life_hours=4,
        policy="high_service",
    )
    assert rec["shelf_life_capped"] is True
    assert rec["recommended_qty"] <= rec["max_safe_qty"]
