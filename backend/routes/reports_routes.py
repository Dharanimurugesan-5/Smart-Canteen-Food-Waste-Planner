"""Reports Generation & CSV/PDF Export Routes."""

from __future__ import annotations

from flask import Blueprint, Response, jsonify, request

from backend.services.report_service import build_report_data, export_report_csv, export_report_pdf
from backend.utils.auth import token_required

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@reports_bp.route("/<string:report_type>", methods=["GET"])
@token_required
def get_report(report_type: str):
    export_format = request.args.get("format", "json").lower()
    report_data = build_report_data(report_type)

    if export_format == "json":
        return jsonify(report_data)

    if export_format == "csv":
        csv_text = export_report_csv(report_data)
        return Response(
            csv_text,
            mimetype="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=ml05_{report_type}_report.csv"
            },
        )

    if export_format == "pdf":
        pdf_bytes = export_report_pdf(report_data)
        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=ml05_{report_type}_report.pdf"
            },
        )

    raise ValueError("Unsupported export format. Use json, csv, or pdf.")
