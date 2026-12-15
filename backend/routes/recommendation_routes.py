"""Preparation Recommendation & Manager Override Routes (FR-03, FR-05)."""

from __future__ import annotations

from datetime import date, timedelta

from flask import Blueprint, g, jsonify, request
from sqlalchemy import func

from backend.extensions import db
from backend.models import DemandRecord, FoodItem, ManagerOverride, PreparationRecommendation
from backend.services.recommendation_service import generate_and_save_recommendation
from backend.utils.auth import token_required
from backend.utils.validators import (
    VALID_DAY_TYPES,
    VALID_MEAL_SLOTS,
    VALID_POLICIES,
    parse_iso_date,
    parse_non_negative_int,
    require_fields,
    validate_enum,
)

recommendation_bp = Blueprint("recommendations", __name__, url_prefix="/api/recommendations")


@recommendation_bp.route("", methods=["GET"])
@token_required
def list_recommendations():
    recs = (
        PreparationRecommendation.query.order_by(
            PreparationRecommendation.created_at.desc(),
            PreparationRecommendation.service_date.desc(),
        )
        .limit(40)
        .all()
    )
    overrides = (
        ManagerOverride.query.order_by(ManagerOverride.created_at.desc()).limit(30).all()
    )
    return jsonify(
        {
            "recommendations": [r.to_dict() for r in recs],
            "overrides": [o.to_dict() for o in overrides],
        }
    )


@recommendation_bp.route("/generate", methods=["POST"])
@token_required
def generate_recommendations():
    data = request.get_json(silent=True) or {}
    latest_date = db.session.query(func.max(DemandRecord.service_date)).scalar()
    default_date = (latest_date + timedelta(days=1)) if latest_date else date.today()

    svc_date = (
        parse_iso_date(data["service_date"], "service_date")
        if data.get("service_date")
        else default_date
    )
    meal_slot = validate_enum(data.get("meal_slot", "Lunch"), VALID_MEAL_SLOTS, "meal_slot")
    policy = validate_enum(data.get("policy", "balanced"), VALID_POLICIES, "policy")
    event_flag_override = (
        int(data["event_flag"]) if "event_flag" in data and data["event_flag"] is not None else None
    )
    day_type_override = (
        validate_enum(data["day_type"], VALID_DAY_TYPES, "day_type")
        if data.get("day_type")
        else None
    )
    shortage_penalty_override = (
        float(data["shortage_penalty"]) if data.get("shortage_penalty") is not None else None
    )

    item_id = data.get("item_id")
    if item_id:
        item = db.session.get(FoodItem, int(item_id))
        if not item:
            return jsonify({"error": "Food item not found."}), 404
        items = [item]
    else:
        items = FoodItem.query.filter_by(is_active=True).order_by(FoodItem.item_code.asc()).all()

    persist = bool(data.get("persist", True))
    results = []
    for it in items:
        res = generate_and_save_recommendation(
            item=it,
            meal_slot=meal_slot,
            service_date=svc_date,
            policy=policy,
            event_flag_override=event_flag_override,
            day_type_override=day_type_override,
            shortage_penalty_override=shortage_penalty_override,
            persist=persist,
        )
        results.append(res)

    return jsonify(
        {
            "service_date": svc_date.isoformat(),
            "meal_slot": meal_slot,
            "policy": policy,
            "items": results,
        }
    )


@recommendation_bp.route("/override", methods=["POST"])
@token_required
def save_manager_override():
    data = request.get_json(silent=True) or {}
    require_fields(
        data,
        ("item_id", "service_date", "meal_slot", "original_recommended_qty", "override_qty", "override_reason"),
    )

    item = db.session.get(FoodItem, int(data["item_id"]))
    if not item:
        return jsonify({"error": "Food item not found."}), 404

    svc_date = parse_iso_date(data["service_date"], "service_date")
    meal_slot = validate_enum(data["meal_slot"], VALID_MEAL_SLOTS, "meal_slot")
    original_qty = parse_non_negative_int(data["original_recommended_qty"], "original_recommended_qty")
    override_qty = parse_non_negative_int(data["override_qty"], "override_qty")
    reason = str(data["override_reason"]).strip()
    if len(reason) < 3:
        raise ValueError("'override_reason' must be at least 3 characters.")

    rec_id = int(data["recommendation_id"]) if data.get("recommendation_id") else None

    override = ManagerOverride(
        recommendation_id=rec_id,
        item_id=item.id,
        user_id=g.current_user.id,
        service_date=svc_date,
        meal_slot=meal_slot,
        original_recommended_qty=original_qty,
        override_qty=override_qty,
        override_reason=reason,
    )
    db.session.add(override)
    db.session.commit()

    return jsonify(
        {
            "override": override.to_dict(),
            "message": f"Manager override saved ({override_qty} units for {item.item_name}).",
        }
    ), 201


@recommendation_bp.route("/overrides", methods=["GET"])
@token_required
def list_overrides():
    rows = ManagerOverride.query.order_by(ManagerOverride.created_at.desc()).limit(50).all()
    return jsonify({"overrides": [r.to_dict() for r in rows]})
