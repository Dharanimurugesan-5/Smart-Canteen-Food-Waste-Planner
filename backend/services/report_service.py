"""Report Generation Service (JSON, CSV, and PDF via ReportLab)."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func

from backend.extensions import db
from backend.models import CostSetting, DemandRecord, FoodItem, Forecast, InventoryRecord


def build_report_data(report_type: str) -> Dict[str, Any]:
    settings = CostSetting.query.filter_by(setting_key="default").first()
    currency = settings.currency_symbol if settings else "INR"
    horizon = settings.time_horizon_label if settings else "Next single meal service"
    shortage_mult = settings.shortage_penalty_multiplier if settings else 1.5

    if report_type == "daily":
        rows = (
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
            .limit(45)
            .all()
        )
        records = [
            {
                "service_date": r.service_date.isoformat(),
                "units_prepared": int(r.prepared or 0),
                "units_sold": int(r.sold or 0),
                "leftover_units": int(r.leftover or 0),
                "waste_pct": round((int(r.leftover or 0) / max(1, int(r.prepared or 0))) * 100.0, 2),
                "estimated_waste_cost": round(float(r.waste_cost or 0.0), 2),
            }
            for r in rows
        ]
        title = "Daily Canteen Preparation & Waste Report"

    elif report_type == "weekly":
        all_rows = (
            db.session.query(
                InventoryRecord.service_date,
                InventoryRecord.units_prepared,
                InventoryRecord.units_sold,
                InventoryRecord.leftover_units,
                FoodItem.unit_cost,
            )
            .join(FoodItem, InventoryRecord.item_id == FoodItem.id)
            .order_by(InventoryRecord.service_date.asc())
            .all()
        )
        weekly_map: Dict[str, Dict[str, Any]] = {}
        for r in all_rows:
            iso_year, iso_week, _ = r.service_date.isocalendar()
            wk_key = f"{iso_year}-W{iso_week:02d}"
            bucket = weekly_map.setdefault(
                wk_key,
                {"week": wk_key, "units_prepared": 0, "units_sold": 0, "leftover_units": 0, "waste_cost": 0.0},
            )
            bucket["units_prepared"] += int(r.units_prepared)
            bucket["units_sold"] += int(r.units_sold)
            bucket["leftover_units"] += int(r.leftover_units)
            bucket["waste_cost"] += float(r.leftover_units) * float(r.unit_cost)
        records = [
            {
                "week": v["week"],
                "units_prepared": v["units_prepared"],
                "units_sold": v["units_sold"],
                "leftover_units": v["leftover_units"],
                "waste_pct": round((v["leftover_units"] / max(1, v["units_prepared"])) * 100.0, 2),
                "estimated_waste_cost": round(v["waste_cost"], 2),
            }
            for v in sorted(weekly_map.values(), key=lambda x: x["week"], reverse=True)
        ]
        title = "Weekly Canteen Demand & Waste Summary Report"

    elif report_type == "waste":
        rows = (
            db.session.query(
                FoodItem.item_code,
                FoodItem.item_name,
                FoodItem.category,
                FoodItem.perishability,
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
        records = [
            {
                "item_code": r.item_code,
                "item_name": r.item_name,
                "category": r.category,
                "perishability": r.perishability,
                "units_prepared": int(r.prepared or 0),
                "units_sold": int(r.sold or 0),
                "leftover_units": int(r.leftover or 0),
                "waste_pct": round((int(r.leftover or 0) / max(1, int(r.prepared or 0))) * 100.0, 2),
                "estimated_waste_cost": round(float(r.waste_cost or 0.0), 2),
            }
            for r in rows
        ]
        title = "Item-Wise Food Waste & Cost Impact Report"

    elif report_type == "forecast":
        fc_rows = (
            Forecast.query.order_by(Forecast.created_at.desc(), Forecast.service_date.desc())
            .limit(60)
            .all()
        )
        records = [
            {
                "service_date": f.service_date.isoformat(),
                "meal_slot": f.meal_slot,
                "item_code": f.food_item.item_code if f.food_item else str(f.item_id),
                "item_name": f.food_item.item_name if f.food_item else "",
                "model_name": f.model_name,
                "predicted_demand": round(float(f.predicted_demand), 2),
                "baseline_demand": round(float(f.baseline_demand), 2),
                "ci_lower": round(float(f.ci_lower), 2),
                "ci_upper": round(float(f.ci_upper), 2),
                "event_flag": int(f.event_flag),
            }
            for f in fc_rows
        ]
        if not records:
            # Fall back to recent demand records summary if manager has not persisted forecasts yet
            dem_rows = DemandRecord.query.order_by(DemandRecord.service_date.desc()).limit(30).all()
            records = [
                {
                    "service_date": d.service_date.isoformat(),
                    "meal_slot": d.meal_slot,
                    "item_code": d.food_item.item_code if d.food_item else str(d.item_id),
                    "item_name": d.food_item.item_name if d.food_item else "",
                    "units_sold": int(d.units_sold),
                    "estimated_unconstrained_demand": float(d.estimated_unconstrained_demand),
                    "stockout_censored": bool(d.stockout_censored),
                    "data_origin": d.data_origin,
                }
                for d in dem_rows
            ]
        title = "Demand Forecasting & Prediction Uncertainty Report"
    else:
        raise ValueError("Unsupported report type. Use one of: daily, weekly, waste, forecast.")

    origins = [r[0] for r in db.session.query(DemandRecord.data_origin).distinct().all()]
    return {
        "report_type": report_type,
        "title": title,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "assumptions": {
            "currency": currency,
            "time_horizon": horizon,
            "shortage_penalty_multiplier": float(shortage_mult),
            "data_origins": origins or ["SYNTHETIC"],
        },
        "record_count": len(records),
        "records": records,
    }


def export_report_csv(report_data: Dict[str, Any]) -> str:
    output = io.StringIO()
    records: List[Dict[str, Any]] = report_data["records"]
    output.write(f"# {report_data['title']}\n")
    output.write(f"# Generated: {report_data['generated_at_utc']}\n")
    output.write(
        f"# Assumptions: Currency={report_data['assumptions']['currency']}, "
        f"Horizon={report_data['assumptions']['time_horizon']}, "
        f"DataOrigins={','.join(report_data['assumptions']['data_origins'])}\n"
    )
    if not records:
        return output.getvalue()

    fieldnames = list(records[0].keys())
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(records)
    return output.getvalue()


def export_report_pdf(report_data: Dict[str, Any]) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), topMargin=28, bottomMargin=28)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"<b>Smart Canteen Food Waste Planner (ML-05) - {report_data['title']}</b>", styles["Title"]),
        Spacer(1, 6),
        Paragraph(
            f"Generated (UTC): {report_data['generated_at_utc']} | "
            f"Currency: {report_data['assumptions']['currency']} | "
            f"Horizon: {report_data['assumptions']['time_horizon']} | "
            f"Data Origins: {', '.join(report_data['assumptions']['data_origins'])}",
            styles["Normal"],
        ),
        Spacer(1, 12),
    ]

    records = report_data["records"]
    if not records:
        elements.append(Paragraph("No records available for the selected report.", styles["Normal"]))
    else:
        headers = list(records[0].keys())
        table_data = [headers] + [[str(row.get(h, "")) for h in headers] for row in records[:45]]
        table = Table(table_data, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#22D3EE")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94A3B8")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(table)

    doc.build(elements)
    return buffer.getvalue()
