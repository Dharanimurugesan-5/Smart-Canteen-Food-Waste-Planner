"""Demand Forecasting & Model Performance Routes (FR-02, FR-05)."""

from __future__ import annotations

from datetime import date, timedelta

from flask import Blueprint, jsonify, request
from sqlalchemy import func

from backend.extensions import db
from backend.models import DemandRecord, FoodItem, Forecast
from backend.services.ml_service import load_evaluation_report, predict_item_demand
from backend.utils.auth import token_required
from backend.utils.validators import (
    VALID_DAY_TYPES,
    VALID_MEAL_SLOTS,
    parse_iso_date,
    validate_enum,
)

forecast_bp = Blueprint("forecasts", __name__, url_prefix="/api/forecasts")


@forecast_bp.route("/metrics", methods=["GET"])
@token_required
def get_model_metrics():
    report = load_evaluation_report()
    return jsonify(report)


@forecast_bp.route("/actual-vs-predicted", methods=["GET"])
@token_required
def get_actual_vs_predicted():
    report = load_evaluation_report()
    return jsonify(
        {
            "best_model_name": report.get("best_model_name"),
            "model_version": report.get("model_version"),
            "series": report.get("holdout_predictions_sample", []),
        }
    )


@forecast_bp.route("/predict", methods=["POST"])
@token_required
def predict_next_service():
    data = request.get_json(silent=True) or {}
    latest_date = db.session.query(func.max(DemandRecord.service_date)).scalar()
    default_date = (latest_date + timedelta(days=1)) if latest_date else date.today()

    svc_date = (
        parse_iso_date(data["service_date"], "service_date")
        if data.get("service_date")
        else default_date
    )
    meal_slot = validate_enum(data.get("meal_slot", "Lunch"), VALID_MEAL_SLOTS, "meal_slot")
    event_flag_override = (
        int(data["event_flag"]) if "event_flag" in data and data["event_flag"] is not None else None
    )
    day_type_override = (
        validate_enum(data["day_type"], VALID_DAY_TYPES, "day_type")
        if data.get("day_type")
        else None
    )

    item_id = data.get("item_id")
    if item_id:
        item = db.session.get(FoodItem, int(item_id))
        if not item:
            return jsonify({"error": "Food item not found."}), 404
        items = [item]
    else:
        items = FoodItem.query.filter_by(is_active=True).order_by(FoodItem.item_code.asc()).all()

    save_flag = bool(data.get("save", True))
    predictions = []
    for it in items:
        pred = predict_item_demand(
            item=it,
            meal_slot=meal_slot,
            service_date=svc_date,
            event_flag_override=event_flag_override,
            day_type_override=day_type_override,
        )
        if save_flag and not pred["is_closed"]:
            db.session.add(
                Forecast(
                    service_date=svc_date,
                    meal_slot=meal_slot,
                    item_id=it.id,
                    model_name=pred["model_name"],
                    model_version=pred["model_version"],
                    predicted_demand=pred["predicted_demand"],
                    baseline_demand=pred["baseline_demand"],
                    ci_lower=pred["ci_lower"],
                    ci_upper=pred["ci_upper"],
                    event_flag=pred["event_flag"],
                    day_type=pred["day_type"],
                )
            )
        predictions.append(pred)

    if save_flag:
        db.session.commit()

    return jsonify(
        {
            "service_date": svc_date.isoformat(),
            "meal_slot": meal_slot,
            "predictions": predictions,
        }
    )


@forecast_bp.route("/history", methods=["GET"])
@token_required
def get_forecast_history():
    rows = Forecast.query.order_by(Forecast.created_at.desc()).limit(50).all()
    return jsonify({"forecasts": [r.to_dict() for r in rows]})
