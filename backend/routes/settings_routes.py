"""Settings Routes: Cost Assumptions, Events Calendar, Closure Days (NFR-03), Dataset Inspector."""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, current_app, jsonify, request

from backend.extensions import db
from backend.models import ClosureDay, CostSetting, DemandRecord, Event
from backend.utils.auth import token_required
from backend.utils.validators import parse_iso_date, parse_positive_float, require_fields
from ml.pipeline.data_loader import inspect_raw_dataset

settings_bp = Blueprint("settings", __name__, url_prefix="/api/settings")


@settings_bp.route("/costs", methods=["GET"])
@token_required
def get_cost_settings():
    cfg = CostSetting.query.filter_by(setting_key="default").first()
    if not cfg:
        cfg = CostSetting(setting_key="default")
        db.session.add(cfg)
        db.session.commit()
    return jsonify({"cost_settings": cfg.to_dict()})


@settings_bp.route("/costs", methods=["PUT"])
@token_required
def update_cost_settings():
    cfg = CostSetting.query.filter_by(setting_key="default").first()
    if not cfg:
        cfg = CostSetting(setting_key="default")
        db.session.add(cfg)

    data = request.get_json(silent=True) or {}
    if "shortage_penalty_multiplier" in data:
        cfg.shortage_penalty_multiplier = parse_positive_float(
            data["shortage_penalty_multiplier"], "shortage_penalty_multiplier"
        )
    if "waste_penalty_multiplier" in data:
        cfg.waste_penalty_multiplier = parse_positive_float(
            data["waste_penalty_multiplier"], "waste_penalty_multiplier"
        )
    if "high_perishability_max_overprep_pct" in data:
        cfg.high_perishability_max_overprep_pct = parse_positive_float(
            data["high_perishability_max_overprep_pct"], "high_perishability_max_overprep_pct"
        )
    if "medium_perishability_max_overprep_pct" in data:
        cfg.medium_perishability_max_overprep_pct = parse_positive_float(
            data["medium_perishability_max_overprep_pct"], "medium_perishability_max_overprep_pct"
        )
    if "low_perishability_max_overprep_pct" in data:
        cfg.low_perishability_max_overprep_pct = parse_positive_float(
            data["low_perishability_max_overprep_pct"], "low_perishability_max_overprep_pct"
        )
    if "currency_symbol" in data and str(data["currency_symbol"]).strip():
        cfg.currency_symbol = str(data["currency_symbol"]).strip()[:8]
    if "time_horizon_label" in data and str(data["time_horizon_label"]).strip():
        cfg.time_horizon_label = str(data["time_horizon_label"]).strip()[:64]

    db.session.commit()
    return jsonify({"cost_settings": cfg.to_dict(), "message": "Cost settings updated."})


@settings_bp.route("/events", methods=["GET"])
@token_required
def list_events():
    events = Event.query.order_by(Event.event_date.desc()).all()
    return jsonify({"events": [e.to_dict() for e in events]})


@settings_bp.route("/events", methods=["POST"])
@token_required
def create_event():
    data = request.get_json(silent=True) or {}
    require_fields(data, ("event_date", "event_name"))
    ev_date = parse_iso_date(data["event_date"], "event_date")
    boost = float(data.get("expected_boost_pct", 25.0))
    ev = Event(
        event_date=ev_date,
        event_name=str(data["event_name"]).strip(),
        event_type=str(data.get("event_type", "Campus Event")).strip(),
        expected_boost_pct=boost,
        is_active=bool(data.get("is_active", True)),
        is_cancelled=bool(data.get("is_cancelled", False)),
        notes=str(data.get("notes", "")).strip() or None,
    )
    db.session.add(ev)
    db.session.commit()
    return jsonify({"event": ev.to_dict(), "message": "Event added."}), 201


@settings_bp.route("/events/<int:event_id>", methods=["PUT"])
@token_required
def update_event(event_id: int):
    ev = db.session.get(Event, event_id)
    if not ev:
        return jsonify({"error": "Event not found."}), 404

    data = request.get_json(silent=True) or {}
    if "event_date" in data:
        ev.event_date = parse_iso_date(data["event_date"], "event_date")
    if "event_name" in data and str(data["event_name"]).strip():
        ev.event_name = str(data["event_name"]).strip()
    if "event_type" in data and str(data["event_type"]).strip():
        ev.event_type = str(data["event_type"]).strip()
    if "expected_boost_pct" in data:
        ev.expected_boost_pct = float(data["expected_boost_pct"])
    if "is_cancelled" in data:
        ev.is_cancelled = bool(data["is_cancelled"])
        if ev.is_cancelled:
            ev.is_active = False
    if "is_active" in data:
        ev.is_active = bool(data["is_active"])
    if "notes" in data:
        ev.notes = str(data["notes"]).strip() or None

    db.session.commit()
    return jsonify({"event": ev.to_dict(), "message": "Event updated."})


@settings_bp.route("/events/<int:event_id>", methods=["DELETE"])
@token_required
def delete_event(event_id: int):
    ev = db.session.get(Event, event_id)
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    db.session.delete(ev)
    db.session.commit()
    return jsonify({"message": "Event deleted."})


@settings_bp.route("/closures", methods=["GET"])
@token_required
def list_closures():
    closures = ClosureDay.query.order_by(ClosureDay.closure_date.desc()).all()
    return jsonify({"closures": [c.to_dict() for c in closures]})


@settings_bp.route("/closures", methods=["POST"])
@token_required
def upsert_closure():
    """NFR-03: Allow manual correction of unusual closure days."""
    data = request.get_json(silent=True) or {}
    require_fields(data, ("closure_date", "reason"))
    cl_date = parse_iso_date(data["closure_date"], "closure_date")
    is_closed = bool(data.get("is_closed", True))
    reason = str(data["reason"]).strip()

    closure = ClosureDay.query.filter_by(closure_date=cl_date).first()
    if closure:
        closure.reason = reason
        closure.is_closed = is_closed
        closure.corrected_by_manager = True
    else:
        closure = ClosureDay(
            closure_date=cl_date,
            reason=reason,
            is_closed=is_closed,
            corrected_by_manager=True,
        )
        db.session.add(closure)

    # Reflect correction on existing demand_records for that date
    DemandRecord.query.filter_by(service_date=cl_date).update(
        {"closure_flag": is_closed, "day_type": "Holiday" if is_closed else "Weekday"}
    )
    db.session.commit()
    return jsonify({"closure": closure.to_dict(), "message": "Closure day saved and historical records corrected."}), 201


@settings_bp.route("/closures/<int:closure_id>", methods=["DELETE"])
@token_required
def delete_closure(closure_id: int):
    closure = db.session.get(ClosureDay, closure_id)
    if not closure:
        return jsonify({"error": "Closure record not found."}), 404
    cl_date = closure.closure_date
    db.session.delete(closure)
    DemandRecord.query.filter_by(service_date=cl_date).update({"closure_flag": False})
    db.session.commit()
    return jsonify({"message": "Closure day removed."})


@settings_bp.route("/dataset-status", methods=["GET"])
@token_required
def dataset_status():
    raw_dir = Path(current_app.config["DATA_DIR"]) / "raw"
    raw_csvs = [p.name for p in raw_dir.glob("*.csv")] if raw_dir.exists() else []
    origins = [r[0] for r in db.session.query(DemandRecord.data_origin).distinct().all()]
    total_rows = DemandRecord.query.count()
    return jsonify(
        {
            "raw_csv_files": raw_csvs,
            "active_data_origins": origins,
            "total_demand_records": total_rows,
            "kaggle_ready": len(raw_csvs) > 0,
        }
    )


@settings_bp.route("/dataset-inspect", methods=["POST"])
@token_required
def inspect_uploaded_raw_csv():
    data = request.get_json(silent=True) or {}
    filename = str(data.get("filename", "")).strip()
    if not filename:
        raise ValueError("Provide a CSV filename placed inside data/raw/.")
    raw_path = Path(current_app.config["DATA_DIR"]) / "raw" / Path(filename).name
    report = inspect_raw_dataset(raw_path, column_mapping=data.get("column_mapping"))
    return jsonify(report)
