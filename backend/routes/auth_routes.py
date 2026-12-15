"""Authentication Routes."""

from __future__ import annotations

from flask import Blueprint, g, jsonify, request

from backend.models import User
from backend.utils.auth import create_access_token, token_required, verify_password
from backend.utils.validators import require_fields

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    require_fields(data, ("username", "password"))
    username = str(data["username"]).strip()
    password = str(data["password"])

    user = User.query.filter_by(username=username, is_active=True).first()
    if not user or not verify_password(password, user.password_hash):
        return jsonify({"error": "Invalid username or password."}), 401

    token = create_access_token(user)
    return jsonify(
        {
            "token": token,
            "user": user.to_dict(),
            "message": "Login successful.",
        }
    )


@auth_bp.route("/logout", methods=["POST"])
@token_required
def logout():
    return jsonify({"message": "Logged out successfully."})


@auth_bp.route("/me", methods=["GET"])
@token_required
def me():
    return jsonify({"user": g.current_user.to_dict()})
