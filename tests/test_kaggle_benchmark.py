"""Tests for the dedicated Kaggle Food Demand Benchmark Pipeline (ml/kaggle_benchmark)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from ml.kaggle_benchmark.pipeline import (
    DATA_ORIGIN_LABEL,
    OUTPUT_DIR,
    chronological_split_and_impute,
    load_kaggle_joined,
)


def test_kaggle_data_loader_joins_and_tags_provenance():
    df = load_kaggle_joined()
    assert len(df) == 456548
    assert (df["data_origin"] == DATA_ORIGIN_LABEL).all()
    assert not bool(df["is_synthetic"].any())
    assert {"category", "cuisine", "center_type", "op_area", "lag_1_orders", "rolling_4_mean_orders"}.issubset(
        df.columns
    )

    train_df, test_df = chronological_split_and_impute(df, split_week=125)
    assert train_df["week"].max() <= 125
    assert test_df["week"].min() > 125
    assert len(train_df) + len(test_df) == len(df)


def test_kaggle_benchmark_artifacts_and_separation():
    eval_path = OUTPUT_DIR / "kaggle_evaluation.json"
    assert eval_path.exists(), "Run `python -m ml.kaggle_benchmark.pipeline` to generate benchmark outputs."
    report = json.loads(eval_path.read_text(encoding="utf-8"))

    assert report["data_origin"] == "KAGGLE_FOOD_DEMAND"
    assert report["is_synthetic"] is False
    assert report["dataset_summary"]["total_joined_rows"] == 456548
    assert len(report["evaluation_table"]) == 4

    for row in report["evaluation_table"]:
        assert "test_mae" in row
        assert "test_rmse" in row
        assert "test_r2" in row

    for chart_file in report["charts"]:
        assert Path(chart_file).exists()

    # Confirm synthetic canteen dataset remained separate & unmodified
    syn = pd.read_csv("data/synthetic/synthetic_canteen_demand.csv")
    assert len(syn) == 490
    assert (syn["data_origin"] == "SYNTHETIC").all()
