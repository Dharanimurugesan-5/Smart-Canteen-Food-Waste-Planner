"""ML Inference Service: loads trained joblib model and runs live demand forecasting."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any, Dict, Optional

import joblib
import numpy as np
from flask import current_app

from backend.models import ClosureDay, DemandRecord, Event, FoodItem
from ml.training.train_models import predict_with_uncertainty

_BUNDLE_CACHE: Optional[Dict[str, Any]] = None


def get_artifacts_dir() -> Path:
    return Path(current_app.config["ML_ARTIFACTS_DIR"])


def load_model_bundle(force_reload: bool = False) -> Dict[str, Any]:
    global _BUNDLE_CACHE
    if _BUNDLE_CACHE is None or force_reload:
        bundle_path = get_artifacts_dir() / "demand_model_bundle.joblib"
        if not bundle_path.exists():
            raise FileNotFoundError(
                f"Trained ML model bundle not found at {bundle_path}. "
                "Run `python -m ml.training.train_models` first."
            )
        _BUNDLE_CACHE = joblib.load(bundle_path)
    return _BUNDLE_CACHE


def load_evaluation_report() -> Dict[str, Any]:
    eval_path = get_artifacts_dir() / "model_evaluation.json"
    if not eval_path.exists():
        return {"error": "Evaluation report not generated yet."}
    return json.loads(eval_path.read_text(encoding="utf-8"))


def resolve_service_context(
    service_date: date,
    event_flag_override: Optional[int] = None,
    day_type_override: Optional[str] = None,
) -> Dict[str, Any]:
    """Determine active event_flag, day_type, and closure status from DB."""
    closure = ClosureDay.query.filter_by(closure_date=service_date, is_closed=True).first()
    is_closed = closure is not None

    active_event = Event.query.filter_by(
        event_date=service_date, is_active=True, is_cancelled=False
    ).first()
    db_event_flag = 1 if active_event is not None else 0
    event_flag = int(event_flag_override) if event_flag_override is not None else db_event_flag

    if day_type_override:
        day_type = day_type_override
    elif is_closed:
        day_type = "Holiday"
    elif service_date.weekday() >= 5:
        day_type = "Weekend"
    else:
        day_type = "Weekday"

    return {
        "is_closed": is_closed,
        "closure_reason": closure.reason if closure else None,
        "event_flag": event_flag,
        "event_name": active_event.event_name if (active_event and event_flag == 1) else None,
        "day_type": day_type,
    }


def _compute_lag_features(
    item: FoodItem,
    meal_slot: str,
    service_date: date,
    bundle: Dict[str, Any],
) -> Dict[str, float]:
    """Compute strictly past lag/rolling demand features from DB open services."""
    past_rows = (
        DemandRecord.query.filter(
            DemandRecord.item_id == item.id,
            DemandRecord.meal_slot == meal_slot,
            DemandRecord.service_date < service_date,
            DemandRecord.closure_flag.is_(False),
        )
        .order_by(DemandRecord.service_date.desc())
        .limit(7)
        .all()
    )

    if past_rows:
        # Reverse to chronological order
        vals = [float(r.estimated_unconstrained_demand) for r in reversed(past_rows)]
        censored_rate = float(np.mean([1.0 if r.stockout_censored else 0.0 for r in past_rows]))
        return {
            "lag_1_demand": vals[-1],
            "rolling_3_mean_demand": float(np.mean(vals[-3:])),
            "rolling_7_mean_demand": float(np.mean(vals)),
            "rolling_7_std_demand": float(max(3.0, np.std(vals) if len(vals) > 1 else 5.0)),
            "stockout_history_rate": round(censored_rate, 3),
        }

    stats_key = f"{item.item_code}::{meal_slot}"
    fallback = bundle.get("item_slot_stats", {}).get(stats_key)
    if fallback:
        return {
            "lag_1_demand": float(fallback["lag_1_demand"]),
            "rolling_3_mean_demand": float(fallback["rolling_3_mean_demand"]),
            "rolling_7_mean_demand": float(fallback["rolling_7_mean_demand"]),
            "rolling_7_std_demand": float(fallback["rolling_7_std_demand"]),
            "stockout_history_rate": float(fallback.get("stockout_history_rate", 0.0)),
        }

    # Reasonable cold-start prior for newly added menu items based on price_band & meal_slot
    base = 75.0 if meal_slot == "Lunch" else 60.0
    if item.price_band == "Budget":
        base *= 1.15
    elif item.price_band == "Premium":
        base *= 0.80
    return {
        "lag_1_demand": base,
        "rolling_3_mean_demand": base,
        "rolling_7_mean_demand": base,
        "rolling_7_std_demand": 8.0,
        "stockout_history_rate": 0.0,
    }


def predict_item_demand(
    item: FoodItem,
    meal_slot: str,
    service_date: date,
    event_flag_override: Optional[int] = None,
    day_type_override: Optional[str] = None,
) -> Dict[str, Any]:
    """Run live ML prediction with prediction interval and service context."""
    bundle = load_model_bundle()
    ctx = resolve_service_context(
        service_date=service_date,
        event_flag_override=event_flag_override,
        day_type_override=day_type_override,
    )

    if ctx["is_closed"]:
        return {
            "item_id": item.id,
            "item_code": item.item_code,
            "item_name": item.item_name,
            "service_date": service_date.isoformat(),
            "meal_slot": meal_slot,
            "predicted_demand": 0.0,
            "baseline_demand": 0.0,
            "ci_lower": 0.0,
            "ci_upper": 0.0,
            "model_name": bundle["best_model_name"],
            "model_version": bundle["model_version"],
            "stockout_history_rate": 0.0,
            **ctx,
        }

    lags = _compute_lag_features(item, meal_slot, service_date, bundle)
    day_of_week = service_date.weekday()
    feature_row = {
        "item_id": item.item_code,
        "meal_slot": meal_slot,
        "price_band": item.price_band,
        "day_type": ctx["day_type"],
        "event_flag": ctx["event_flag"],
        "day_of_week": day_of_week,
        "is_weekend": 1 if day_of_week >= 5 else 0,
        "lag_1_demand": lags["lag_1_demand"],
        "rolling_3_mean_demand": lags["rolling_3_mean_demand"],
        "rolling_7_mean_demand": lags["rolling_7_mean_demand"],
        "rolling_7_std_demand": lags["rolling_7_std_demand"],
    }

    pred = predict_with_uncertainty(bundle, feature_row)
    return {
        "item_id": item.id,
        "item_code": item.item_code,
        "item_name": item.item_name,
        "service_date": service_date.isoformat(),
        "meal_slot": meal_slot,
        "stockout_history_rate": lags["stockout_history_rate"],
        **pred,
        **ctx,
    }
