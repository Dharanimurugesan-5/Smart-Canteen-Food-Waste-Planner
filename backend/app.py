"""Flask Application Factory for Smart Canteen Food Waste Planner (ML-05)."""

from __future__ import annotations

from flask import Flask, jsonify, request

from backend.config import Config
from backend.extensions import db
from backend.routes.analytics_routes import analytics_bp
from backend.routes.auth_routes import auth_bp
from backend.routes.dashboard_routes import dashboard_bp
from backend.routes.food_items_routes import food_items_bp
from backend.routes.forecast_routes import forecast_bp
from backend.routes.inventory_routes import inventory_bp
from backend.routes.recommendation_routes import recommendation_bp
from backend.routes.reports_routes import reports_bp
from backend.routes.settings_routes import settings_bp
from backend.routes.simulator_routes import simulator_bp
from backend.utils.error_handlers import register_error_handlers


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    register_error_handlers(app)

    # CORS headers for React Vite frontend
    @app.after_request
    def add_cors_headers(response):
        origin = app.config.get("FRONTEND_ORIGIN", "http://localhost:5173")
        req_origin = request.headers.get("Origin")
        allowed = {origin, "http://localhost:5173", "http://127.0.0.1:5173"}
        response.headers["Access-Control-Allow-Origin"] = (
            req_origin if req_origin in allowed else origin
        )
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        return response

    @app.route("/api/<path:_any>", methods=["OPTIONS"])
    @app.route("/api", methods=["OPTIONS"])
    def handle_options(_any: str = ""):
        return ("", 204)

    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify(
            {
                "status": "ok",
                "project": "Smart Canteen Food Waste Planner",
                "project_code": "ML-05",
            }
        )

    for bp in (
        auth_bp,
        dashboard_bp,
        food_items_bp,
        inventory_bp,
        forecast_bp,
        recommendation_bp,
        analytics_bp,
        simulator_bp,
        reports_bp,
        settings_bp,
    ):
        app.register_blueprint(bp)

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="0.0.0.0", port=5000, debug=False)
