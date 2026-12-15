"""Scenario Simulator Routes (FR-04, AT-02, AT-03)."""

from __future__ import annotations

from datetime import date, timedelta

from flask import Blueprint, jsonify, request
from sqlalchemy import func

from backend.extensions import db
from backend.models import CostSetting, DemandRecord, FoodItem
from backend.services.recommendation_service import run_policy_simulation
from backend.utils.auth import token_required
from backend.utils.validators import (
    VALID_DAY_TYPES,
    VALID_MEAL_SLOTS,
    VALID_PERISHABILITIES,
    parse_iso_date,
    parse_positive_float,
    validate_enum,
)

simulator_bp = Blueprint("simulator", __name__, url_prefix="/api/simulator")


@simulator_bp.route("/run", methods=["POST"])
@token_required
def run_simulator():
    data = request.get_json(silent=True) or {}
    item_id = data.get("item_id")
    item = (
        db.session.get(FoodItem, int(item_id))
        if item_id
        else FoodItem.query.filter_by(is_active=True).order_by(FoodItem.item_code.asc()).first()
    )
    if not item:
        return jsonify({"error": "No active food item found for simulation."}), 404

    latest_date = db.session.query(func.max(DemandRecord.service_date)).scalar()
    default_date = (latest_date + timedelta(days=1)) if latest_date else date.today()
    svc_date = (
        parse_iso_date(data["service_date"], "service_date")
        if data.get("service_date")
        else default_date
    )
    meal_slot = validate_enum(data.get("meal_slot", "Lunch"), VALID_MEAL_SLOTS, "meal_slot")

    settings = CostSetting.query.filter_by(setting_key="default").first()
    default_shortage = max(5.0, float(item.selling_price - item.unit_cost)) * (
        float(settings.shortage_penalty_multiplier) if settings else 1.5
    )
    default_waste = float(item.unit_cost) * (
        float(settings.waste_penalty_multiplier) if settings else 1.0
    )

    shortage_penalty = (
        parse_positive_float(data["shortage_penalty"], "shortage_penalty")
        if data.get("shortage_penalty") is not None
        else round(default_shortage, 2)
    )
    waste_penalty = (
        parse_positive_float(data["waste_penalty"], "waste_penalty")
        if data.get("waste_penalty") is not None
        else round(default_waste, 2)
    )
    event_flag = 1 if int(data.get("event_flag", 0)) == 1 else 0
    perishability = validate_enum(
        data.get("perishability", item.perishability), VALID_PERISHABILITIES, "perishability"
    )
    day_type = (
        validate_enum(data["day_type"], VALID_DAY_TYPES, "day_type")
        if data.get("day_type")
        else None
    )

    result = run_policy_simulation(
        item=item,
        meal_slot=meal_slot,
        service_date=svc_date,
        shortage_penalty=shortage_penalty,
        waste_penalty=waste_penalty,
        event_flag=event_flag,
        perishability=perishability,
        day_type=day_type,
    )
    return jsonify(result)
