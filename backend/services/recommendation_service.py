"""Preparation Recommendation, Simulation & Manager Override Service (FR-03, FR-04, FR-05, NFR-01)."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

from backend.extensions import db
from backend.models import CostSetting, FoodItem, Forecast, ManagerOverride, PreparationRecommendation
from backend.services.ml_service import predict_item_demand
from ml.training.decision_engine import recommend_preparation, simulate_three_policies


def get_active_cost_settings() -> CostSetting:
    settings = CostSetting.query.filter_by(setting_key="default").first()
    if settings is None:
        settings = CostSetting(setting_key="default")
        db.session.add(settings)
        db.session.commit()
    return settings


def generate_and_save_recommendation(
    item: FoodItem,
    meal_slot: str,
    service_date: date,
    policy: str = "balanced",
    event_flag_override: Optional[int] = None,
    day_type_override: Optional[str] = None,
    shortage_penalty_override: Optional[float] = None,
    waste_penalty_override: Optional[float] = None,
    perishability_override: Optional[str] = None,
    persist: bool = True,
) -> Dict[str, Any]:
    """Predict demand via ML model and compute shelf-life-safe preparation recommendation."""
    settings = get_active_cost_settings()
    forecast_data = predict_item_demand(
        item=item,
        meal_slot=meal_slot,
        service_date=service_date,
        event_flag_override=event_flag_override,
        day_type_override=day_type_override,
    )

    if forecast_data["is_closed"]:
        rec = {
            "policy": policy,
            "policy_label": "Closed Service",
            "predicted_demand": 0.0,
            "uncertainty_sigma": 0.0,
            "recommended_qty": 0,
            "raw_unconstrained_qty": 0,
            "shelf_life_capped": False,
            "max_safe_qty": 0,
            "critical_fractile": 0.0,
            "expected_waste_units": 0.0,
            "expected_shortage_units": 0.0,
            "stockout_probability_pct": 0.0,
            "expected_waste_cost": 0.0,
            "expected_lost_sales_cost": 0.0,
            "total_expected_cost": 0.0,
            "assumptions": {
                "waste_penalty_per_unit": float(item.unit_cost),
                "shortage_penalty_per_unit": float(item.selling_price - item.unit_cost),
                "perishability": item.perishability,
                "shelf_life_hours": item.shelf_life_hours,
                "time_horizon": settings.time_horizon_label,
            },
            "explanation": f"Canteen marked closed on {service_date.isoformat()} ({forecast_data['closure_reason']}). Recommended prep: 0.",
        }
        return {"forecast": forecast_data, "recommendation": rec, "override": None}

    unit_cost = float(item.unit_cost)
    margin = max(5.0, float(item.selling_price) - unit_cost)
    shortage_penalty = (
        float(shortage_penalty_override)
        if shortage_penalty_override is not None
        else round(margin * float(settings.shortage_penalty_multiplier), 2)
    )
    waste_penalty = (
        float(waste_penalty_override)
        if waste_penalty_override is not None
        else round(unit_cost * float(settings.waste_penalty_multiplier), 2)
    )
    perishability = perishability_override or item.perishability

    rec = recommend_preparation(
        predicted_demand=forecast_data["predicted_demand"],
        ci_lower=forecast_data["ci_lower"],
        ci_upper=forecast_data["ci_upper"],
        unit_cost=unit_cost,
        shortage_penalty=shortage_penalty,
        perishability=perishability,
        shelf_life_hours=int(item.shelf_life_hours),
        policy=policy,
        waste_penalty=waste_penalty,
        stockout_history_rate=float(forecast_data.get("stockout_history_rate", 0.0)),
    )

    saved_rec_id = None
    saved_fc_id = None
    if persist:
        fc_row = Forecast(
            service_date=service_date,
            meal_slot=meal_slot,
            item_id=item.id,
            model_name=forecast_data["model_name"],
            model_version=forecast_data["model_version"],
            predicted_demand=forecast_data["predicted_demand"],
            baseline_demand=forecast_data["baseline_demand"],
            ci_lower=forecast_data["ci_lower"],
            ci_upper=forecast_data["ci_upper"],
            event_flag=forecast_data["event_flag"],
            day_type=forecast_data["day_type"],
        )
        db.session.add(fc_row)
        db.session.flush()
        saved_fc_id = fc_row.id

        rec_row = PreparationRecommendation(
            forecast_id=fc_row.id,
            item_id=item.id,
            service_date=service_date,
            meal_slot=meal_slot,
            policy=policy,
            recommended_qty=rec["recommended_qty"],
            shelf_life_capped=rec["shelf_life_capped"],
            expected_waste_units=rec["expected_waste_units"],
            expected_shortage_units=rec["expected_shortage_units"],
            expected_waste_cost=rec["expected_waste_cost"],
            expected_lost_sales_cost=rec["expected_lost_sales_cost"],
            total_expected_cost=rec["total_expected_cost"],
            explanation=rec["explanation"],
        )
        db.session.add(rec_row)
        db.session.commit()
        saved_rec_id = rec_row.id

    latest_override = (
        ManagerOverride.query.filter_by(
            item_id=item.id, service_date=service_date, meal_slot=meal_slot
        )
        .order_by(ManagerOverride.created_at.desc())
        .first()
    )

    return {
        "forecast_id": saved_fc_id,
        "recommendation_id": saved_rec_id,
        "forecast": forecast_data,
        "recommendation": rec,
        "latest_override": latest_override.to_dict() if latest_override else None,
    }


def run_policy_simulation(
    item: FoodItem,
    meal_slot: str,
    service_date: date,
    shortage_penalty: float,
    waste_penalty: float,
    event_flag: int,
    perishability: str,
    day_type: Optional[str] = None,
) -> Dict[str, Any]:
    """FR-04: Simulate Conservative, Balanced, and High-Service policies."""
    forecast_data = predict_item_demand(
        item=item,
        meal_slot=meal_slot,
        service_date=service_date,
        event_flag_override=event_flag,
        day_type_override=day_type,
    )

    policies: List[Dict[str, Any]] = simulate_three_policies(
        predicted_demand=forecast_data["predicted_demand"],
        ci_lower=forecast_data["ci_lower"],
        ci_upper=forecast_data["ci_upper"],
        unit_cost=float(item.unit_cost),
        shortage_penalty=shortage_penalty,
        perishability=perishability,
        shelf_life_hours=int(item.shelf_life_hours),
        waste_penalty=waste_penalty,
        stockout_history_rate=float(forecast_data.get("stockout_history_rate", 0.0)),
    )

    return {
        "item": item.to_dict(),
        "service_date": service_date.isoformat(),
        "meal_slot": meal_slot,
        "event_flag": event_flag,
        "perishability": perishability,
        "shortage_penalty": shortage_penalty,
        "waste_penalty": waste_penalty,
        "forecast": forecast_data,
        "policies": policies,
    }
