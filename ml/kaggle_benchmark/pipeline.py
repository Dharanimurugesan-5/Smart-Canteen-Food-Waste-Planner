"""
Kaggle Food Demand Benchmark Pipeline (KAGGLE_FOOD_DEMAND).

Uses data/raw/{train.csv, meal_info.csv, fulfilment_center_info.csv} in read-only mode.
Completely separate from the ML-05 canteen operational database and synthetic dataset.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from ml.eda.eda_analysis import _apply_dark_theme
from ml.training.train_models import _compute_metrics

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"
DATA_ORIGIN_LABEL = "KAGGLE_FOOD_DEMAND"

CATEGORICAL_COLS = ["category", "cuisine", "center_type"]
NUMERIC_COLS = [
    "week",
    "center_id",
    "meal_id",
    "city_code",
    "region_code",
    "op_area",
    "checkout_price",
    "base_price",
    "discount_amount",
    "discount_pct",
    "emailer_for_promotion",
    "homepage_featured",
    "lag_1_orders",
    "rolling_4_mean_orders",
    "rolling_8_mean_orders",
    "rolling_8_std_orders",
]
FEATURE_COLS = CATEGORICAL_COLS + NUMERIC_COLS


class KaggleRollingBaseline:
    """
    Leakage-free baseline using item-center rolling_4_mean_orders scaled by empirical
    promotion multipliers learned strictly on the training partition.
    """

    def __init__(self) -> None:
        self.global_mean: float = 200.0
        self.emailer_mult: float = 1.0
        self.homepage_mult: float = 1.0

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "KaggleRollingBaseline":
        self.global_mean = float(y.mean())
        ref = X["rolling_4_mean_orders"].replace(0, np.nan).fillna(self.global_mean)
        ratio = y / ref

        em1 = ratio[X["emailer_for_promotion"] == 1]
        em0 = ratio[X["emailer_for_promotion"] == 0]
        if not em1.empty and not em0.empty:
            self.emailer_mult = float(np.clip(em1.mean() / max(0.1, em0.mean()), 0.8, 2.0))

        hp1 = ratio[X["homepage_featured"] == 1]
        hp0 = ratio[X["homepage_featured"] == 0]
        if not hp1.empty and not hp0.empty:
            self.homepage_mult = float(np.clip(hp1.mean() / max(0.1, hp0.mean()), 0.8, 2.0))
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        base = X["rolling_4_mean_orders"].fillna(self.global_mean).values.astype(float)
        base = np.where(base <= 0, self.global_mean, base)
        em = np.where(X["emailer_for_promotion"].values == 1, self.emailer_mult, 1.0)
        hp = np.where(X["homepage_featured"].values == 1, self.homepage_mult, 1.0)
        return np.maximum(1.0, base * em * hp)


def load_kaggle_joined(raw_dir: Path | None = None) -> pd.DataFrame:
    """
    Read train.csv, meal_info.csv, and fulfilment_center_info.csv without mutating raw files,
    join metadata, and engineer strictly chronological (shift-1) lag & rolling features.
    """
    rdir = raw_dir or RAW_DATA_DIR
    train_path = rdir / "train.csv"
    meal_path = rdir / "meal_info.csv"
    center_path = rdir / "fulfilment_center_info.csv"

    for p in (train_path, meal_path, center_path):
        if not p.exists():
            raise FileNotFoundError(f"Required Kaggle CSV not found: {p}")

    train_df = pd.read_csv(train_path)
    meal_df = pd.read_csv(meal_path)
    center_df = pd.read_csv(center_path)

    df = train_df.merge(meal_df, on="meal_id", how="left").merge(
        center_df, on="center_id", how="left"
    )
    df["data_origin"] = DATA_ORIGIN_LABEL
    df["is_synthetic"] = False

    # Derived pricing & discount features (known before weekly demand occurs)
    df["discount_amount"] = (df["base_price"] - df["checkout_price"]).astype(float)
    df["discount_pct"] = np.where(
        df["base_price"] > 0, df["discount_amount"] / df["base_price"], 0.0
    )

    # Sort chronologically per (center_id, meal_id, week) to guarantee zero future leakage
    df = df.sort_values(["center_id", "meal_id", "week"]).reset_index(drop=True)
    grp = df.groupby(["center_id", "meal_id"], sort=False)["num_orders"]
    shifted = grp.shift(1)

    df["lag_1_orders"] = shifted
    df["rolling_4_mean_orders"] = (
        shifted.groupby([df["center_id"], df["meal_id"]], sort=False)
        .rolling(4, min_periods=1)
        .mean()
        .reset_index(level=[0, 1], drop=True)
    )
    df["rolling_8_mean_orders"] = (
        shifted.groupby([df["center_id"], df["meal_id"]], sort=False)
        .rolling(8, min_periods=1)
        .mean()
        .reset_index(level=[0, 1], drop=True)
    )
    df["rolling_8_std_orders"] = (
        shifted.groupby([df["center_id"], df["meal_id"]], sort=False)
        .rolling(8, min_periods=2)
        .std()
        .reset_index(level=[0, 1], drop=True)
    )

    return df


def chronological_split_and_impute(
    df: pd.DataFrame, split_week: int = 125
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split strictly by week (train: week <= split_week, test: week > split_week) and
    impute cold-start lags using ONLY training-split statistics (zero leakage).
    """
    train_df = df[df["week"] <= split_week].copy()
    test_df = df[df["week"] > split_week].copy()

    train_global_mean = float(train_df["num_orders"].mean())
    train_global_std = float(train_df["num_orders"].std())

    for col in ("lag_1_orders", "rolling_4_mean_orders", "rolling_8_mean_orders"):
        train_df[col] = train_df[col].fillna(train_global_mean)
        test_df[col] = test_df[col].fillna(train_global_mean)

    train_df["rolling_8_std_orders"] = train_df["rolling_8_std_orders"].fillna(train_global_std * 0.25)
    test_df["rolling_8_std_orders"] = test_df["rolling_8_std_orders"].fillna(train_global_std * 0.25)
    return train_df, test_df


def _generate_charts(
    evaluation_table: List[Dict[str, Any]],
    test_df: pd.DataFrame,
    best_model_name: str,
    best_preds: np.ndarray,
    baseline_preds: np.ndarray,
    category_breakdown: List[Dict[str, Any]],
    out_dir: Path,
) -> List[str]:
    _apply_dark_theme()
    chart_paths: List[str] = []

    # Chart 1: Model Comparison (MAE, RMSE, R2)
    eval_df = pd.DataFrame(evaluation_table)
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.6))

    colors = ["#F59E0B" if b else "#06B6D4" for b in eval_df["is_baseline"]]
    axes[0].bar(eval_df["model_name"], eval_df["test_mae"], color=colors)
    axes[0].set_title("Holdout Test MAE (Lower is Better)", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("MAE (Orders)")
    axes[0].tick_params(axis="x", rotation=18)
    axes[0].grid(True, axis="y")

    axes[1].bar(eval_df["model_name"], eval_df["test_rmse"], color=colors)
    axes[1].set_title("Holdout Test RMSE (Lower is Better)", fontsize=11, fontweight="bold")
    axes[1].set_ylabel("RMSE (Orders)")
    axes[1].tick_params(axis="x", rotation=18)
    axes[1].grid(True, axis="y")

    axes[2].bar(eval_df["model_name"], eval_df["test_r2"], color=["#14B8A6" if not b else "#F59E0B" for b in eval_df["is_baseline"]])
    axes[2].set_title("Holdout Test R² (Higher is Better)", fontsize=11, fontweight="bold")
    axes[2].set_ylabel("R² Score")
    axes[2].set_ylim(0, 1.0)
    axes[2].tick_params(axis="x", rotation=18)
    axes[2].grid(True, axis="y")

    fig.suptitle(f"Kaggle Demand Benchmark [{DATA_ORIGIN_LABEL}] — Model Comparison", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    c1 = out_dir / "01_kaggle_model_comparison.png"
    fig.savefig(c1, dpi=150, bbox_inches="tight")
    plt.close(fig)
    chart_paths.append(str(c1))

    # Chart 2: Weekly Actual vs Predicted vs Baseline across Holdout Weeks
    weekly_df = test_df[["week", "num_orders"]].copy()
    weekly_df["predicted"] = best_preds
    weekly_df["baseline"] = baseline_preds
    wk_agg = weekly_df.groupby("week", as_index=False).sum().sort_values("week")

    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.plot(wk_agg["week"], wk_agg["num_orders"], label="Actual Weekly Orders", color="#14B8A6", linewidth=2.4, marker="o")
    ax.plot(wk_agg["week"], wk_agg["predicted"], label=f"{best_model_name} Predicted", color="#06B6D4", linewidth=2.2, marker="s")
    ax.plot(wk_agg["week"], wk_agg["baseline"], label="Rolling Baseline", color="#F59E0B", linestyle="--", linewidth=1.8)
    ax.set_title(f"Holdout Weeks (126–145): Actual vs Predicted Total Orders [{DATA_ORIGIN_LABEL}]", fontsize=12, fontweight="bold")
    ax.set_xlabel("Week Number")
    ax.set_ylabel("Total Weekly Orders")
    ax.grid(True)
    ax.legend()
    fig.tight_layout()
    c2 = out_dir / "02_kaggle_weekly_actual_vs_predicted.png"
    fig.savefig(c2, dpi=150)
    plt.close(fig)
    chart_paths.append(str(c2))

    # Chart 3: Category-wise MAE Breakdown
    cat_df = pd.DataFrame(category_breakdown).sort_values("mae", ascending=True)
    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.barh(cat_df["category"], cat_df["mae"], color="#22D3EE")
    ax.set_title(f"Holdout MAE by Meal Category ({best_model_name}) [{DATA_ORIGIN_LABEL}]", fontsize=12, fontweight="bold")
    ax.set_xlabel("Mean Absolute Error (Orders)")
    ax.grid(True, axis="x")
    fig.tight_layout()
    c3 = out_dir / "03_kaggle_category_error_breakdown.png"
    fig.savefig(c3, dpi=150)
    plt.close(fig)
    chart_paths.append(str(c3))

    return chart_paths


def run_kaggle_benchmark(
    raw_dir: Path | None = None,
    output_dir: Path | None = None,
    split_week: int = 125,
) -> Dict[str, Any]:
    """Execute the end-to-end Kaggle demand forecasting benchmark and save outputs."""
    t0 = time.perf_counter()
    out_dir = output_dir or OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    df = load_kaggle_joined(raw_dir=raw_dir)
    train_df, test_df = chronological_split_and_impute(df, split_week=split_week)

    X_train = train_df[FEATURE_COLS]
    y_train = train_df["num_orders"].astype(float)
    X_test = test_df[FEATURE_COLS]
    y_test = test_df["num_orders"].astype(float)

    ohe_prep = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_COLS),
            ("num", StandardScaler(), NUMERIC_COLS),
        ]
    )
    ord_prep = ColumnTransformer(
        transformers=[
            (
                "cat",
                OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1),
                CATEGORICAL_COLS,
            ),
            ("num", "passthrough", NUMERIC_COLS),
        ]
    )

    models: Dict[str, Any] = {
        "KaggleRollingBaseline": KaggleRollingBaseline(),
        "RidgeRegression": Pipeline(
            [("prep", ohe_prep), ("reg", Ridge(alpha=2.0, random_state=42))]
        ),
        "RandomForest": Pipeline(
            [
                ("prep", ord_prep),
                (
                    "reg",
                    RandomForestRegressor(
                        n_estimators=40,
                        max_depth=12,
                        min_samples_leaf=5,
                        n_jobs=-1,
                        random_state=42,
                    ),
                ),
            ]
        ),
        "HistGradientBoosting": Pipeline(
            [
                ("prep", ord_prep),
                (
                    "reg",
                    HistGradientBoostingRegressor(
                        max_iter=150,
                        learning_rate=0.08,
                        max_depth=8,
                        min_samples_leaf=20,
                        categorical_features=[0, 1, 2],
                        random_state=42,
                    ),
                ),
            ]
        ),
    }

    evaluation_table: List[Dict[str, Any]] = []
    fitted: Dict[str, Any] = {}
    test_preds_map: Dict[str, np.ndarray] = {}

    for name, model in models.items():
        m_start = time.perf_counter()
        model.fit(X_train, y_train)
        pred_train = np.maximum(1.0, model.predict(X_train))
        pred_test = np.maximum(1.0, model.predict(X_test))

        tr_metrics = _compute_metrics(y_train.values, pred_train)
        te_metrics = _compute_metrics(y_test.values, pred_test)

        fitted[name] = model
        test_preds_map[name] = pred_test
        evaluation_table.append(
            {
                "model_name": name,
                "is_baseline": name == "KaggleRollingBaseline",
                "train_mae": tr_metrics["mae"],
                "train_rmse": tr_metrics["rmse"],
                "train_r2": tr_metrics["r2"],
                "test_mae": te_metrics["mae"],
                "test_rmse": te_metrics["rmse"],
                "test_r2": te_metrics["r2"],
                "test_mape_pct": te_metrics["mape_pct"],
                "fit_seconds": round(time.perf_counter() - m_start, 2),
            }
        )

    ml_entries = [m for m in evaluation_table if not m["is_baseline"]]
    best_entry = min(ml_entries, key=lambda m: (m["test_rmse"], m["test_mae"]))
    best_name = best_entry["model_name"]
    best_preds = test_preds_map[best_name]
    baseline_preds = test_preds_map["KaggleRollingBaseline"]

    # Category-level breakdown on holdout
    cat_eval = test_df[["category", "num_orders"]].copy()
    cat_eval["pred"] = best_preds
    category_breakdown: List[Dict[str, Any]] = []
    for cat, grp in cat_eval.groupby("category"):
        m = _compute_metrics(grp["num_orders"].values, grp["pred"].values)
        category_breakdown.append(
            {
                "category": str(cat),
                "test_samples": int(len(grp)),
                "mae": m["mae"],
                "rmse": m["rmse"],
                "r2": m["r2"],
                "mean_actual_orders": round(float(grp["num_orders"].mean()), 2),
                "mean_predicted_orders": round(float(grp["pred"].mean()), 2),
            }
        )

    charts = _generate_charts(
        evaluation_table=evaluation_table,
        test_df=test_df,
        best_model_name=best_name,
        best_preds=best_preds,
        baseline_preds=baseline_preds,
        category_breakdown=category_breakdown,
        out_dir=out_dir,
    )

    bundle = {
        "data_origin": DATA_ORIGIN_LABEL,
        "is_synthetic": False,
        "model_version": "ml05-kaggle-benchmark-v1.0",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "best_model_name": best_name,
        "best_model": fitted[best_name],
        "feature_columns": FEATURE_COLS,
        "split_week": split_week,
    }
    joblib.dump(bundle, out_dir / "kaggle_model_bundle.joblib")

    report = {
        "data_origin": DATA_ORIGIN_LABEL,
        "is_synthetic": False,
        "model_version": bundle["model_version"],
        "trained_at_utc": bundle["trained_at_utc"],
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "dataset_summary": {
            "total_joined_rows": int(len(df)),
            "unique_centers": int(df["center_id"].nunique()),
            "unique_meals": int(df["meal_id"].nunique()),
            "week_range": [int(df["week"].min()), int(df["week"].max())],
            "train_rows": int(len(train_df)),
            "test_rows": int(len(test_df)),
            "train_weeks": [int(train_df["week"].min()), int(train_df["week"].max())],
            "test_weeks": [int(test_df["week"].min()), int(test_df["week"].max())],
        },
        "best_model_name": best_name,
        "evaluation_table": evaluation_table,
        "category_breakdown": sorted(category_breakdown, key=lambda x: x["mae"], reverse=True),
        "charts": charts,
        "srs_limitations_note": (
            "KAGGLE_FOOD_DEMAND validates real-world demand forecasting (num_orders) across 456,548 weekly rows, "
            "but lacks units_prepared, leftover_units, service_date, meal_slot, day_type, event_flag, "
            "perishability, and shelf_life_hours; therefore it is kept strictly separate from the canteen SQL DB."
        ),
    }
    (out_dir / "kaggle_evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_kaggle_benchmark()
    print(f"Kaggle Benchmark Complete (origin={res['data_origin']}, best={res['best_model_name']}):")
    print(json.dumps(res["evaluation_table"], indent=2))
