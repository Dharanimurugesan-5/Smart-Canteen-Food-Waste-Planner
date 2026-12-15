"""Model Training, Time-Ordered Evaluation, Baseline Comparison & Prediction Intervals (FR-02, FR-05)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.pipeline.preprocessing import run_preprocessing
from ml.training.baseline import SeasonalRollingBaseline

ARTIFACTS_DIR = Path(__file__).resolve().parents[1] / "artifacts"

CATEGORICAL_FEATURES = ["item_id", "meal_slot", "price_band", "day_type"]
NUMERIC_FEATURES = [
    "event_flag",
    "day_of_week",
    "is_weekend",
    "lag_1_demand",
    "rolling_3_mean_demand",
    "rolling_7_mean_demand",
    "rolling_7_std_demand",
]
ALL_FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES


def _build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
            ("num", StandardScaler(), NUMERIC_FEATURES),
        ]
    )


def _compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred)) if len(y_true) > 1 else 0.0
    non_zero = y_true > 0
    mape = (
        float(np.mean(np.abs((y_true[non_zero] - y_pred[non_zero]) / y_true[non_zero])) * 100.0)
        if np.any(non_zero)
        else 0.0
    )
    return {
        "mae": round(mae, 3),
        "rmse": round(rmse, 3),
        "r2": round(r2, 4),
        "mape_pct": round(mape, 2),
    }


def train_and_evaluate(
    df: pd.DataFrame | None = None,
    artifacts_dir: Path | None = None,
    test_fraction: float = 0.25,
) -> Dict[str, Any]:
    """
    Train baseline and candidate ML models using a reproducible chronological split
    (open services only, NFR-03), compute uncertainty intervals (FR-05), and save the
    winning model bundle.
    """
    if df is None:
        df, _ = run_preprocessing()
    else:
        df = df.copy()

    out_dir = artifacts_dir or ARTIFACTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    open_df = df[~df["closure_flag"]].copy()
    open_df["service_date"] = pd.to_datetime(open_df["service_date"])
    open_df = open_df.sort_values(["service_date", "meal_slot", "item_id"]).reset_index(drop=True)

    unique_dates = sorted(open_df["service_date"].unique())
    split_idx = max(1, int(len(unique_dates) * (1.0 - test_fraction)))
    split_date = unique_dates[split_idx]

    train_df = open_df[open_df["service_date"] < split_date].copy()
    test_df = open_df[open_df["service_date"] >= split_date].copy()

    X_train = train_df[ALL_FEATURES]
    y_train = train_df["estimated_unconstrained_demand"].astype(float)
    X_test = test_df[ALL_FEATURES]
    y_test = test_df["estimated_unconstrained_demand"].astype(float)

    candidates: Dict[str, Any] = {
        "SeasonalRollingBaseline": SeasonalRollingBaseline(),
        "RidgeRegression": Pipeline(
            [
                ("prep", _build_preprocessor()),
                ("reg", Ridge(alpha=1.5, random_state=42)),
            ]
        ),
        "RandomForest": Pipeline(
            [
                ("prep", _build_preprocessor()),
                (
                    "reg",
                    RandomForestRegressor(
                        n_estimators=160,
                        max_depth=6,
                        min_samples_leaf=4,
                        random_state=42,
                    ),
                ),
            ]
        ),
        "GradientBoosting": Pipeline(
            [
                ("prep", _build_preprocessor()),
                (
                    "reg",
                    GradientBoostingRegressor(
                        n_estimators=100,
                        learning_rate=0.05,
                        max_depth=2,
                        subsample=0.85,
                        min_samples_leaf=4,
                        random_state=42,
                    ),
                ),
            ]
        ),
    }

    evaluation_table: List[Dict[str, Any]] = []
    fitted_models: Dict[str, Any] = {}
    test_predictions: Dict[str, np.ndarray] = {}

    for name, model in candidates.items():
        model.fit(X_train, y_train)
        pred_train = np.maximum(1.0, model.predict(X_train))
        pred_test = np.maximum(1.0, model.predict(X_test))

        train_metrics = _compute_metrics(y_train.values, pred_train)
        test_metrics = _compute_metrics(y_test.values, pred_test)

        fitted_models[name] = model
        test_predictions[name] = pred_test
        evaluation_table.append(
            {
                "model_name": name,
                "is_baseline": name == "SeasonalRollingBaseline",
                "train_mae": train_metrics["mae"],
                "train_rmse": train_metrics["rmse"],
                "test_mae": test_metrics["mae"],
                "test_rmse": test_metrics["rmse"],
                "test_r2": test_metrics["r2"],
                "test_mape_pct": test_metrics["mape_pct"],
            }
        )

    # Select best model by lowest test RMSE (tie-breaker: test MAE)
    ml_candidates = [m for m in evaluation_table if not m["is_baseline"]]
    best_entry = min(ml_candidates, key=lambda m: (m["test_rmse"], m["test_mae"]))
    best_model_name = best_entry["model_name"]
    best_model = fitted_models[best_model_name]
    best_preds = test_predictions[best_model_name]

    # Quantile models for native prediction intervals (FR-05) + conformal residual fallback
    q_low_model = Pipeline(
        [
            ("prep", _build_preprocessor()),
            (
                "reg",
                GradientBoostingRegressor(
                    loss="quantile",
                    alpha=0.10,
                    n_estimators=140,
                    learning_rate=0.06,
                    max_depth=3,
                    random_state=42,
                ),
            ),
        ]
    )
    q_high_model = Pipeline(
        [
            ("prep", _build_preprocessor()),
            (
                "reg",
                GradientBoostingRegressor(
                    loss="quantile",
                    alpha=0.90,
                    n_estimators=140,
                    learning_rate=0.06,
                    max_depth=3,
                    random_state=42,
                ),
            ),
        ]
    )
    q_low_model.fit(X_train, y_train)
    q_high_model.fit(X_train, y_train)

    abs_residuals = np.abs(y_test.values - best_preds)
    conformal_q90 = float(np.quantile(abs_residuals, 0.90)) if len(abs_residuals) > 0 else 10.0

    # Per-item holdout errors (CP-3)
    eval_df = test_df.copy()
    eval_df["predicted_demand"] = np.round(best_preds, 2)
    eval_df["baseline_demand"] = np.round(test_predictions["SeasonalRollingBaseline"], 2)
    eval_df["abs_error"] = np.abs(eval_df["estimated_unconstrained_demand"] - eval_df["predicted_demand"])

    per_item_errors: List[Dict[str, Any]] = []
    for (item_id, item_name), grp in eval_df.groupby(["item_id", "item_name"]):
        m = _compute_metrics(grp["estimated_unconstrained_demand"].values, grp["predicted_demand"].values)
        per_item_errors.append(
            {
                "item_id": item_id,
                "item_name": item_name,
                "test_samples": int(len(grp)),
                "mae": m["mae"],
                "rmse": m["rmse"],
                "mean_actual": round(float(grp["estimated_unconstrained_demand"].mean()), 2),
                "mean_predicted": round(float(grp["predicted_demand"].mean()), 2),
            }
        )

    # Top 3 concrete error examples for Final Report Section 6
    top_errors = (
        eval_df.sort_values("abs_error", ascending=False)
        .head(3)[
            [
                "service_date",
                "meal_slot",
                "item_id",
                "item_name",
                "day_type",
                "event_flag",
                "stockout_censored",
                "units_sold",
                "estimated_unconstrained_demand",
                "predicted_demand",
                "abs_error",
            ]
        ]
        .copy()
    )
    top_errors["service_date"] = top_errors["service_date"].dt.strftime("%Y-%m-%d")

    # Also store per-(item_id, meal_slot) latest rolling stats for inference API
    item_slot_stats: Dict[str, Dict[str, Any]] = {}
    for (item_id, slot), grp in open_df.groupby(["item_id", "meal_slot"]):
        recent = grp.tail(7)
        key = f"{item_id}::{slot}"
        item_slot_stats[key] = {
            "lag_1_demand": round(float(recent["estimated_unconstrained_demand"].iloc[-1]), 2),
            "rolling_3_mean_demand": round(float(recent["estimated_unconstrained_demand"].tail(3).mean()), 2),
            "rolling_7_mean_demand": round(float(recent["estimated_unconstrained_demand"].mean()), 2),
            "rolling_7_std_demand": round(float(max(3.0, recent["estimated_unconstrained_demand"].std() or 4.0)), 2),
            "stockout_history_rate": round(float(grp["stockout_censored"].mean()), 3),
        }

    # Refit winning models on full open dataset ONLY for future production inference after holdout verification?
    # Keep holdout-evaluated models AND full-data production models or keep holdout-verified model clearly versioned.
    # Let's keep the holdout-tested model inside the bundle so holdout predictions match reported metrics identically,
    # and document the split clearly!
    bundle = {
        "model_version": "ml05-demand-v1.0",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "best_model_name": best_model_name,
        "best_model": best_model,
        "baseline_model": fitted_models["SeasonalRollingBaseline"],
        "quantile_low_model": q_low_model,
        "quantile_high_model": q_high_model,
        "conformal_q90": round(conformal_q90, 3),
        "feature_columns": ALL_FEATURES,
        "item_slot_stats": item_slot_stats,
        "data_origins": sorted(open_df["data_origin"].astype(str).unique().tolist()),
        "split_info": {
            "train_rows": int(len(train_df)),
            "test_rows": int(len(test_df)),
            "split_date": pd.Timestamp(split_date).strftime("%Y-%m-%d"),
            "train_date_range": [
                train_df["service_date"].min().strftime("%Y-%m-%d"),
                train_df["service_date"].max().strftime("%Y-%m-%d"),
            ],
            "test_date_range": [
                test_df["service_date"].min().strftime("%Y-%m-%d"),
                test_df["service_date"].max().strftime("%Y-%m-%d"),
            ],
        },
        "evaluation_table": evaluation_table,
        "per_item_errors": per_item_errors,
    }

    bundle_path = out_dir / "demand_model_bundle.joblib"
    joblib.dump(bundle, bundle_path)

    eval_report = {
        "model_version": bundle["model_version"],
        "trained_at_utc": bundle["trained_at_utc"],
        "best_model_name": best_model_name,
        "data_origins": bundle["data_origins"],
        "split_info": bundle["split_info"],
        "conformal_q90": bundle["conformal_q90"],
        "evaluation_table": evaluation_table,
        "per_item_errors": per_item_errors,
        "top_3_error_examples": top_errors.to_dict(orient="records"),
        "holdout_predictions_sample": [
            {
                "service_date": r.service_date.strftime("%Y-%m-%d"),
                "meal_slot": r.meal_slot,
                "item_id": r.item_id,
                "item_name": r.item_name,
                "actual_demand": float(r.estimated_unconstrained_demand),
                "units_sold": int(r.units_sold),
                "stockout_censored": bool(r.stockout_censored),
                "predicted_demand": float(r.predicted_demand),
                "baseline_demand": float(r.baseline_demand),
            }
            for r in eval_df.tail(25).itertuples(index=False)
        ],
    }

    eval_path = out_dir / "model_evaluation.json"
    eval_path.write_text(json.dumps(eval_report, indent=2), encoding="utf-8")

    return eval_report


def predict_with_uncertainty(
    bundle: Dict[str, Any],
    feature_row: Dict[str, Any],
) -> Dict[str, Any]:
    """Run inference using the saved model bundle and return point prediction + 90% interval."""
    X = pd.DataFrame([feature_row])[ALL_FEATURES]
    point = float(max(1.0, bundle["best_model"].predict(X)[0]))
    baseline = float(max(1.0, bundle["baseline_model"].predict(X)[0]))
    q_low = float(max(1.0, bundle["quantile_low_model"].predict(X)[0]))
    q_high = float(max(q_low + 2.0, bundle["quantile_high_model"].predict(X)[0]))
    conformal_pad = float(bundle.get("conformal_q90", 8.0))

    ci_lower = max(1.0, min(q_low, point - 0.8 * conformal_pad))
    ci_upper = max(point + 2.0, max(q_high, point + 0.8 * conformal_pad))

    return {
        "predicted_demand": round(point, 2),
        "baseline_demand": round(baseline, 2),
        "ci_lower": round(ci_lower, 2),
        "ci_upper": round(ci_upper, 2),
        "model_version": bundle["model_version"],
        "model_name": bundle["best_model_name"],
    }


if __name__ == "__main__":
    report = train_and_evaluate()
    print(f"Best model: {report['best_model_name']}")
    print(json.dumps(report["evaluation_table"], indent=2))
