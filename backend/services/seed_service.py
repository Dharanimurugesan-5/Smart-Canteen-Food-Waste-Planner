"""Database Seeding Service: populates users, menu items, settings, events, closures, and processed dataset."""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path
from typing import Optional

import pandas as pd

from backend.extensions import db
from backend.models import ClosureDay, CostSetting, DemandRecord, Event, FoodItem, InventoryRecord, User
from backend.services.reconciliation_service import evaluate_inventory_entry
from backend.utils.auth import hash_password
from ml.pipeline.data_loader import DEFAULT_SYNTHETIC_MENU, PROCESSED_DATA_DIR
from ml.pipeline.preprocessing import run_preprocessing


def seed_database(
    processed_csv_path: Optional[Path] = None,
    manager_password: Optional[str] = None,
) -> dict:
    """Idempotently seed initial manager account, menu items, events, closures, and historical records."""
    # 1. Manager user
    username = os.getenv("INITIAL_MANAGER_USERNAME", "manager").strip() or "manager"
    raw_password = manager_password if manager_password is not None else os.getenv("INITIAL_MANAGER_PASSWORD", "")
    manager = User.query.filter_by(username=username).first()
    if not manager:
        if not raw_password or raw_password == "YOUR_INITIAL_MANAGER_PASSWORD_HERE":
            raise ValueError(
                "INITIAL_MANAGER_PASSWORD is not configured. Set INITIAL_MANAGER_PASSWORD in your local .env before running database initialization."
            )
        manager = User(
            username=username,
            email=f"{username}@smartcanteen.edu",
            full_name="Canteen Operations Manager",
            password_hash=hash_password(raw_password),
            role="manager",
            is_active=True,
        )
        db.session.add(manager)

    # 2. Cost settings
    cost_cfg = CostSetting.query.filter_by(setting_key="default").first()
    if not cost_cfg:
        cost_cfg = CostSetting(
            setting_key="default",
            shortage_penalty_multiplier=1.5,
            waste_penalty_multiplier=1.0,
            high_perishability_max_overprep_pct=12.0,
            medium_perishability_max_overprep_pct=25.0,
            low_perishability_max_overprep_pct=40.0,
            currency_symbol="INR",
            time_horizon_label="Next single meal service",
        )
        db.session.add(cost_cfg)

    # 3. Food items
    item_by_code = {}
    for item_def in DEFAULT_SYNTHETIC_MENU:
        item = FoodItem.query.filter_by(item_code=item_def["item_id"]).first()
        if not item:
            item = FoodItem(
                item_code=item_def["item_id"],
                item_name=item_def["item_name"],
                category=item_def["category"],
                unit_cost=item_def["unit_cost"],
                selling_price=item_def["selling_price"],
                price_band=item_def["price_band"],
                perishability=item_def["perishability"],
                shelf_life_hours=item_def["shelf_life_hours"],
                is_active=True,
            )
            db.session.add(item)
            db.session.flush()
        item_by_code[item.item_code] = item

    # 4. Events (including future upcoming event for live forecasting/AT-02 demo)
    default_events = [
        (date(2026, 10, 8), "Annual Tech Symposium Day 1", "Campus Fest", 30.0, True, False),
        (date(2026, 10, 9), "Annual Tech Symposium Day 2", "Campus Fest", 30.0, True, False),
        (date(2026, 10, 22), "Inter-Department Sports Meet", "Sports Event", 25.0, True, False),
        (date(2026, 11, 2), "Alumni Homecoming Lunch", "Special Event", 30.0, True, False),
        (date(2026, 11, 19), "Campus Cultural Evening", "Campus Fest", 32.0, True, False),
        (date(2026, 12, 14), "Winter Hackathon Kickoff", "Tech Event", 28.0, True, False),
    ]
    for ev_date, name, ev_type, boost, active, cancelled in default_events:
        if not Event.query.filter_by(event_date=ev_date, event_name=name).first():
            db.session.add(
                Event(
                    event_date=ev_date,
                    event_name=name,
                    event_type=ev_type,
                    expected_boost_pct=boost,
                    is_active=active,
                    is_cancelled=cancelled,
                    notes="Seeded campus calendar event",
                )
            )

    # 5. Closure days (NFR-03)
    default_closures = [
        (date(2026, 10, 14), "Campus Power & Kitchen Maintenance Closure"),
        (date(2026, 10, 28), "Public Holiday - Canteen Closed"),
    ]
    for cl_date, reason in default_closures:
        if not ClosureDay.query.filter_by(closure_date=cl_date).first():
            db.session.add(
                ClosureDay(
                    closure_date=cl_date,
                    reason=reason,
                    is_closed=True,
                    corrected_by_manager=True,
                )
            )

    db.session.commit()

    # 6. Import processed dataset if inventory/demand tables are empty
    imported_rows = 0
    if DemandRecord.query.count() == 0:
        csv_path = processed_csv_path or (PROCESSED_DATA_DIR / "canteen_processed.csv")
        if not csv_path.exists():
            run_preprocessing()
        df = pd.read_csv(csv_path)

        for row in df.itertuples(index=False):
            food_item = item_by_code.get(str(row.item_id))
            if not food_item:
                continue
            svc_date = date.fromisoformat(str(row.service_date)[:10])
            is_closed = bool(row.closure_flag)
            eval_info = evaluate_inventory_entry(
                units_prepared=int(row.units_prepared),
                units_sold=int(row.units_sold),
                leftover_units=int(row.leftover_units),
                other_disposal_units=int(getattr(row, "other_disposal_units", 0)),
                is_closed=is_closed,
            )
            origin = str(getattr(row, "data_origin", "SYNTHETIC"))
            is_syn = bool(getattr(row, "is_synthetic", origin == "SYNTHETIC"))

            db.session.add(
                InventoryRecord(
                    service_date=svc_date,
                    meal_slot=str(row.meal_slot),
                    item_id=food_item.id,
                    units_prepared=int(row.units_prepared),
                    units_sold=int(row.units_sold),
                    leftover_units=int(row.leftover_units),
                    other_disposal_units=int(getattr(row, "other_disposal_units", 0)),
                    disposal_notes="Documented quality/staff disposal"
                    if eval_info["reconciliation_status"] == "DOCUMENTED_DISPOSAL"
                    else None,
                    reconciliation_status=eval_info["reconciliation_status"],
                    reconciliation_diff=eval_info["reconciliation_diff"],
                    stockout_censored=bool(eval_info["stockout_censored"]),
                    data_origin=origin,
                    is_synthetic=is_syn,
                )
            )
            db.session.add(
                DemandRecord(
                    service_date=svc_date,
                    meal_slot=str(row.meal_slot),
                    item_id=food_item.id,
                    units_prepared=int(row.units_prepared),
                    units_sold=int(row.units_sold),
                    leftover_units=int(row.leftover_units),
                    price_band=str(row.price_band),
                    event_flag=int(row.event_flag),
                    day_type=str(row.day_type),
                    closure_flag=is_closed,
                    stockout_censored=bool(eval_info["stockout_censored"]),
                    estimated_unconstrained_demand=float(
                        getattr(row, "estimated_unconstrained_demand", eval_info["estimated_unconstrained_demand"])
                    ),
                    data_origin=origin,
                    is_synthetic=is_syn,
                )
            )
            imported_rows += 1

        db.session.commit()

    return {
        "users": User.query.count(),
        "food_items": FoodItem.query.count(),
        "events": Event.query.count(),
        "closure_days": ClosureDay.query.count(),
        "imported_demand_rows": imported_rows,
        "total_demand_records": DemandRecord.query.count(),
    }
