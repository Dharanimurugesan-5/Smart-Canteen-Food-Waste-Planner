"""Food Waste Analytics Routes."""

from __future__ import annotations

from flask import Blueprint, jsonify
from sqlalchemy import func

from backend.extensions import db
from backend.models import CostSetting, FoodItem, InventoryRecord
from backend.utils.auth import token_required

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics_bp.route("/waste", methods=["GET"])
@token_required
def get_waste_analytics():
    settings = CostSetting.query.filter_by(setting_key="default").first()
    currency = settings.currency_symbol if settings else "INR"
    horizon = settings.time_horizon_label if settings else "Next single meal service"

    # Daily waste
    daily_rows = (
        db.session.query(
            InventoryRecord.service_date,
            func.sum(InventoryRecord.units_prepared).label("prepared"),
            func.sum(InventoryRecord.units_sold).label("sold"),
            func.sum(InventoryRecord.leftover_units).label("leftover"),
            func.sum(InventoryRecord.leftover_units * FoodItem.unit_cost).label("waste_cost"),
        )
        .join(FoodItem, InventoryRecord.item_id == FoodItem.id)
        .group_by(InventoryRecord.service_date)
        .order_by(InventoryRecord.service_date.asc())
        .all()
    )
    daily_waste = [
        {
            "service_date": r.service_date.isoformat(),
            "prepared": int(r.prepared or 0),
            "sold": int(r.sold or 0),
            "leftover": int(r.leftover or 0),
            "waste_pct": round((int(r.leftover or 0) / max(1, int(r.prepared or 0))) * 100.0, 2),
            "waste_cost": round(float(r.waste_cost or 0.0), 2),
        }
        for r in daily_rows
    ]

    # Weekly waste
    weekly_map = {}
    for d in daily_waste:
        from datetime import date
        y, w, _ = date.fromisoformat(d["service_date"]).isocalendar()
        wk = f"{y}-W{w:02d}"
        b = weekly_map.setdefault(
            wk, {"week": wk, "prepared": 0, "sold": 0, "leftover": 0, "waste_cost": 0.0}
        )
        b["prepared"] += d["prepared"]
        b["sold"] += d["sold"]
        b["leftover"] += d["leftover"]
        b["waste_cost"] += d["waste_cost"]
    weekly_waste = []
    for v in weekly_map.values():
        v["waste_pct"] = round((v["leftover"] / max(1, v["prepared"])) * 100.0, 2)
        v["waste_cost"] = round(v["waste_cost"], 2)
        weekly_waste.append(v)

    # Item-wise waste
    item_rows = (
        db.session.query(
            FoodItem.id,
            FoodItem.item_code,
            FoodItem.item_name,
            FoodItem.category,
            FoodItem.perishability,
            FoodItem.unit_cost,
            func.sum(InventoryRecord.units_prepared).label("prepared"),
            func.sum(InventoryRecord.units_sold).label("sold"),
            func.sum(InventoryRecord.leftover_units).label("leftover"),
            func.sum(InventoryRecord.leftover_units * FoodItem.unit_cost).label("waste_cost"),
        )
        .join(FoodItem, InventoryRecord.item_id == FoodItem.id)
        .group_by(FoodItem.id)
        .order_by(func.sum(InventoryRecord.leftover_units * FoodItem.unit_cost).desc())
        .all()
    )

    item_waste = []
    total_prepared = 0
    total_leftover = 0
    total_waste_cost = 0.0
    for r in item_rows:
        prep = int(r.prepared or 0)
        sold = int(r.sold or 0)
        left = int(r.leftover or 0)
        cost = round(float(r.waste_cost or 0.0), 2)
        wpct = round((left / max(1, prep)) * 100.0, 2)
        total_prepared += prep
        total_leftover += left
        total_waste_cost += cost
        item_waste.append(
            {
                "item_id": r.id,
                "item_code": r.item_code,
                "item_name": r.item_name,
                "category": r.category,
                "perishability": r.perishability,
                "unit_cost": float(r.unit_cost),
                "prepared": prep,
                "sold": sold,
                "leftover": left,
                "waste_pct": wpct,
                "waste_cost": cost,
                "high_wastage": wpct >= 12.0 or cost >= 2500.0,
            }
        )

    return jsonify(
        {
            "summary": {
                "overall_waste_pct": round((total_leftover / max(1, total_prepared)) * 100.0, 2),
                "total_leftover_units": total_leftover,
                "total_waste_cost": round(total_waste_cost, 2),
                "high_wastage_items_count": sum(1 for i in item_waste if i["high_wastage"]),
            },
            "daily_waste": daily_waste,
            "weekly_waste": weekly_waste,
            "item_waste": item_waste,
            "assumptions": {
                "currency": currency,
                "time_horizon": horizon,
                "high_wastage_rule": "Waste % >= 12% or cumulative waste cost >= 2,500",
            },
        }
    )
