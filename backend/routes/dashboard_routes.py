"""Main Dashboard KPIs and Visualizations Route."""

from __future__ import annotations

from datetime import date, timedelta

from flask import Blueprint, jsonify
from sqlalchemy import func

from backend.extensions import db
from backend.models import CostSetting, DemandRecord, FoodItem, InventoryRecord
from backend.services.recommendation_service import generate_and_save_recommendation
from backend.utils.auth import token_required

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.route("/summary", methods=["GET"])
@token_required
def get_dashboard_summary():
    items = FoodItem.query.filter_by(is_active=True).all()
    total_food_items = len(items)

    totals = (
        db.session.query(
            func.coalesce(func.sum(InventoryRecord.units_prepared), 0),
            func.coalesce(func.sum(InventoryRecord.units_sold), 0),
            func.coalesce(func.sum(InventoryRecord.leftover_units), 0),
            func.coalesce(func.sum(InventoryRecord.leftover_units * FoodItem.unit_cost), 0.0),
        )
        .join(FoodItem, InventoryRecord.item_id == FoodItem.id)
        .first()
    )

    total_prepared = int(totals[0] or 0)
    total_sold = int(totals[1] or 0)
    total_leftover = int(totals[2] or 0)
    estimated_waste_cost = round(float(totals[3] or 0.0), 2)
    waste_pct = round((total_leftover / max(1, total_prepared)) * 100.0, 2)

    # Estimated lost-sales cost from censored services
    settings = CostSetting.query.filter_by(setting_key="default").first()
    shortage_mult = float(settings.shortage_penalty_multiplier) if settings else 1.5
    censored_rows = (
        db.session.query(DemandRecord, FoodItem)
        .join(FoodItem, DemandRecord.item_id == FoodItem.id)
        .filter(DemandRecord.stockout_censored.is_(True))
        .all()
    )
    estimated_lost_sales_units = sum(
        max(0.0, float(d.estimated_unconstrained_demand) - float(d.units_sold))
        for d, _ in censored_rows
    )
    estimated_lost_sales_cost = round(
        sum(
            max(0.0, float(d.estimated_unconstrained_demand) - float(d.units_sold))
            * max(5.0, float(fi.selling_price) - float(fi.unit_cost))
            * shortage_mult
            for d, fi in censored_rows
        ),
        2,
    )

    # Next-service live ML prediction & recommendation across active items (Lunch slot)
    latest_date_row = db.session.query(func.max(DemandRecord.service_date)).scalar()
    next_service_date = (
        (latest_date_row + timedelta(days=1)) if latest_date_row else date.today()
    )
    total_predicted_demand = 0.0
    total_recommended_prep = 0
    next_service_items = []
    for item in items:
        res = generate_and_save_recommendation(
            item=item,
            meal_slot="Lunch",
            service_date=next_service_date,
            policy="balanced",
            persist=False,
        )
        pred_val = float(res["forecast"]["predicted_demand"])
        rec_val = int(res["recommendation"]["recommended_qty"])
        total_predicted_demand += pred_val
        total_recommended_prep += rec_val
        next_service_items.append(
            {
                "item_id": item.id,
                "item_code": item.item_code,
                "item_name": item.item_name,
                "predicted_demand": pred_val,
                "ci_lower": res["forecast"]["ci_lower"],
                "ci_upper": res["forecast"]["ci_upper"],
                "recommended_qty": rec_val,
            }
        )

    # Daily stats (last 14 days)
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
        .order_by(InventoryRecord.service_date.desc())
        .limit(14)
        .all()
    )
    daily_series = [
        {
            "date": r.service_date.isoformat(),
            "prepared": int(r.prepared or 0),
            "sold": int(r.sold or 0),
            "leftover": int(r.leftover or 0),
            "waste_cost": round(float(r.waste_cost or 0.0), 2),
        }
        for r in reversed(daily_rows)
    ]

    # Weekly stats
    all_inv = (
        db.session.query(
            InventoryRecord.service_date,
            InventoryRecord.units_prepared,
            InventoryRecord.units_sold,
            InventoryRecord.leftover_units,
        )
        .order_by(InventoryRecord.service_date.asc())
        .all()
    )
    wk_map = {}
    for r in all_inv:
        y, w, _ = r.service_date.isocalendar()
        wk = f"{y}-W{w:02d}"
        b = wk_map.setdefault(wk, {"week": wk, "prepared": 0, "sold": 0, "leftover": 0})
        b["prepared"] += int(r.units_prepared)
        b["sold"] += int(r.units_sold)
        b["leftover"] += int(r.leftover_units)
    weekly_series = []
    for v in wk_map.values():
        v["waste_pct"] = round((v["leftover"] / max(1, v["prepared"])) * 100.0, 2)
        weekly_series.append(v)

    mismatch_count = InventoryRecord.query.filter_by(reconciliation_status="MISMATCH").count()
    origins = [r[0] for r in db.session.query(DemandRecord.data_origin).distinct().all()]

    return jsonify(
        {
            "kpis": {
                "total_food_items": total_food_items,
                "total_prepared_qty": total_prepared,
                "total_sold_qty": total_sold,
                "total_leftover_qty": total_leftover,
                "food_waste_pct": waste_pct,
                "predicted_demand_next_service": round(total_predicted_demand, 1),
                "recommended_prep_next_service": total_recommended_prep,
                "estimated_waste_cost": estimated_waste_cost,
                "estimated_lost_sales_cost": estimated_lost_sales_cost,
                "estimated_lost_sales_units": round(estimated_lost_sales_units, 1),
                "reconciliation_mismatch_count": mismatch_count,
                "stockout_censored_services": len(censored_rows),
            },
            "next_service_date": next_service_date.isoformat(),
            "next_service_items": next_service_items,
            "daily_series": daily_series,
            "weekly_series": weekly_series,
            "data_origins": origins or ["SYNTHETIC"],
            "assumptions": {
                "currency": settings.currency_symbol if settings else "INR",
                "shortage_penalty_multiplier": shortage_mult,
                "time_horizon": settings.time_horizon_label if settings else "Next single meal service",
            },
        }
    )
