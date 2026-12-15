"""Centralized JSON error handlers for the Flask API."""

from __future__ import annotations

from flask import Flask, jsonify
from sqlalchemy.exc import IntegrityError, OperationalError


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ValueError)
    def handle_value_error(err: ValueError):
        return jsonify({"error": str(err)}), 400

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(err: IntegrityError):
        return jsonify({"error": "Database constraint violation (duplicate or invalid reference).", "details": str(err.orig)}), 409

    @app.errorhandler(OperationalError)
    def handle_operational_error(err: OperationalError):
        return jsonify({
            "error": "Database connection error. Verify MySQL is running and `.env` credentials are configured.",
            "details": str(err.orig),
        }), 503

    @app.errorhandler(404)
    def handle_not_found(_err):
        return jsonify({"error": "Requested resource was not found."}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_err):
        return jsonify({"error": "HTTP method not allowed for this endpoint."}), 405

    @app.errorhandler(500)
    def handle_internal_error(err):
        return jsonify({"error": "Internal server error.", "details": str(err)}), 500
