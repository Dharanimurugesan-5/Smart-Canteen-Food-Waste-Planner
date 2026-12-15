"""Inventory Management & FR-01 Reconciliation Routes."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.extensions import db
from backend.models import ClosureDay, DemandRecord, Event, FoodItem, InventoryRecord
from backend.services.reconciliation_service import evaluate_inventory_entry
from backend.utils.auth import token_required
from backend.utils.validators import (
    VALID_DAY_TYPES,
    VALID_MEAL_SLOTS,
    parse_iso_date,
    parse_non_negative_int,
    require_fields,
    validate_enum,
)

inventory_bp = Blueprint("inventory", __name__, url_prefix="/api/inventory")


@inventory_bp.route("", methods=["GET"])
@token_required
def list_inventory():
    status_filter = request.args.get("status")
    item_id = request.args.get("item_id", type=int)
    limit = request.args.get("limit", default=80, type=int)

    q = InventoryRecord.query
    if status_filter:
        q = q.filter_by(reconciliation_status=status_filter)
    if item_id:
        q = q.filter_by(item_id=item_id)

    records = q.order_by(InventoryRecord.service_date.desc(), InventoryRecord.id.desc()).limit(limit).all()

    summary = {
        "total_records": InventoryRecord.query.count(),
        "matched_count": InventoryRecord.query.filter_by(reconciliation_status="MATCHED").count(),
        "documented_disposal_count": InventoryRecord.query.filter_by(
            reconciliation_status="DOCUMENTED_DISPOSAL"
        ).count(),
        "mismatch_count": InventoryRecord.query.filter_by(reconciliation_status="MISMATCH").count(),
        "stockout_censored_count": InventoryRecord.query.filter_by(stockout_censored=True).count(),
    }

    return jsonify({"records": [r.to_dict() for r in records], "summary": summary})


@inventory_bp.route("/alerts", methods=["GET"])
@token_required
def get_reconciliation_alerts():
    mismatches = (
        InventoryRecord.query.filter_by(reconciliation_status="MISMATCH")
        .order_by(InventoryRecord.service_date.desc())
        .all()
    )
    return jsonify({"alerts": [m.to_dict() for m in mismatches]})


@inventory_bp.route("", methods=["POST"])
@token_required
def create_inventory_record():
    data = request.get_json(silent=True) or {}
    require_fields(
        data,
        ("service_date", "meal_slot", "item_id", "units_prepared", "units_sold", "leftover_units"),
    )

    svc_date = parse_iso_date(data["service_date"], "service_date")
    meal_slot = validate_enum(data["meal_slot"], VALID_MEAL_SLOTS, "meal_slot")
    item_id = parse_non_negative_int(data["item_id"], "item_id")
    item = db.session.get(FoodItem, item_id)
    if not item:
        return jsonify({"error": "Referenced food item does not exist."}), 404

    prepared = parse_non_negative_int(data["units_prepared"], "units_prepared")
    sold = parse_non_negative_int(data["units_sold"], "units_sold")
    leftover = parse_non_negative_int(data["leftover_units"], "leftover_units")
    other_disposal = parse_non_negative_int(data.get("other_disposal_units", 0), "other_disposal_units")
    disposal_notes = str(data.get("disposal_notes", "")).strip() or None

    if other_disposal > 0 and not disposal_notes:
        raise ValueError("Documented disposal requires 'disposal_notes' explaining the disposal.")

    closure = ClosureDay.query.filter_by(closure_date=svc_date, is_closed=True).first()
    is_closed = closure is not None

    eval_info = evaluate_inventory_entry(
        units_prepared=prepared,
        units_sold=sold,
        leftover_units=leftover,
        other_disposal_units=other_disposal,
        is_closed=is_closed,
    )

    record = InventoryRecord(
        service_date=svc_date,
        meal_slot=meal_slot,
        item_id=item.id,
        units_prepared=prepared,
        units_sold=sold,
        leftover_units=leftover,
        other_disposal_units=other_disposal,
        disposal_notes=disposal_notes,
        reconciliation_status=eval_info["reconciliation_status"],
        reconciliation_diff=eval_info["reconciliation_diff"],
        stockout_censored=eval_info["stockout_censored"],
        data_origin="MANAGER_ENTRY",
        is_synthetic=False,
    )
    db.session.add(record)

    # Also sync to demand_records for future forecasting
    active_event = Event.query.filter_by(
        event_date=svc_date, is_active=True, is_cancelled=False
    ).first()
    day_type = data.get("day_type")
    if day_type:
        day_type = validate_enum(day_type, VALID_DAY_TYPES, "day_type")
    else:
        day_type = "Holiday" if is_closed else ("Weekend" if svc_date.weekday() >= 5 else "Weekday")

    existing_dem = DemandRecord.query.filter_by(
        service_date=svc_date, meal_slot=meal_slot, item_id=item.id
    ).first()
    if not existing_dem:
        db.session.add(
            DemandRecord(
                service_date=svc_date,
                meal_slot=meal_slot,
                item_id=item.id,
                units_prepared=prepared,
                units_sold=sold,
                leftover_units=leftover,
                price_band=item.price_band,
                event_flag=1 if active_event else 0,
                day_type=day_type,
                closure_flag=is_closed,
                stockout_censored=eval_info["stockout_censored"],
                estimated_unconstrained_demand=eval_info["estimated_unconstrained_demand"],
                data_origin="MANAGER_ENTRY",
                is_synthetic=False,
            )
        )

    db.session.commit()
    return jsonify(
        {
            "record": record.to_dict(),
            "reconciliation": eval_info,
            "message": eval_info["reconciliation_message"],
        }
    ), 201


@inventory_bp.route("/<int:record_id>", methods=["PUT"])
@token_required
def update_inventory_record(record_id: int):
    record = db.session.get(InventoryRecord, record_id)
    if not record:
        return jsonify({"error": "Inventory record not found."}), 404

    data = request.get_json(silent=True) or {}
    prepared = (
        parse_non_negative_int(data["units_prepared"], "units_prepared")
        if "units_prepared" in data
        else record.units_prepared
    )
    sold = (
        parse_non_negative_int(data["units_sold"], "units_sold")
        if "units_sold" in data
        else record.units_sold
    )
    leftover = (
        parse_non_negative_int(data["leftover_units"], "leftover_units")
        if "leftover_units" in data
        else record.leftover_units
    )
    other_disposal = (
        parse_non_negative_int(data["other_disposal_units"], "other_disposal_units")
        if "other_disposal_units" in data
        else record.other_disposal_units
    )
    disposal_notes = (
        str(data["disposal_notes"]).strip()
        if "disposal_notes" in data
        else record.disposal_notes
    )

    if other_disposal > 0 and not disposal_notes:
        raise ValueError("Documented disposal requires 'disposal_notes' explaining the disposal.")

    closure = ClosureDay.query.filter_by(closure_date=record.service_date, is_closed=True).first()
    eval_info = evaluate_inventory_entry(
        units_prepared=prepared,
        units_sold=sold,
        leftover_units=leftover,
        other_disposal_units=other_disposal,
        is_closed=closure is not None,
    )

    record.units_prepared = prepared
    record.units_sold = sold
    record.leftover_units = leftover
    record.other_disposal_units = other_disposal
    record.disposal_notes = disposal_notes
    record.reconciliation_status = eval_info["reconciliation_status"]
    record.reconciliation_diff = eval_info["reconciliation_diff"]
    record.stockout_censored = eval_info["stockout_censored"]
    db.session.commit()

    return jsonify({"record": record.to_dict(), "reconciliation": eval_info})


@inventory_bp.route("/<int:record_id>", methods=["DELETE"])
@token_required
def delete_inventory_record(record_id: int):
    record = db.session.get(InventoryRecord, record_id)
    if not record:
        return jsonify({"error": "Inventory record not found."}), 404
    db.session.delete(record)
    db.session.commit()
    return jsonify({"message": "Inventory record deleted."})
