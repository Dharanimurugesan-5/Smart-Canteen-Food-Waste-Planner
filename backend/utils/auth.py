"""Authentication helpers: password hashing and signed bearer tokens (itsdangerous)."""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable, Dict, Optional

from flask import current_app, g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from backend.models import User


def hash_password(password: str) -> str:
    return generate_password_hash(password, method="pbkdf2:sha256")


def verify_password(password: str, password_hash: str) -> bool:
    return check_password_hash(password_hash, password)


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="ml05-auth-token")


def create_access_token(user: User) -> str:
    payload = {
        "user_id": user.id,
        "username": user.username,
        "role": user.role,
    }
    return _serializer().dumps(payload)


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    max_age = int(current_app.config.get("JWT_EXPIRATION_HOURS", 24)) * 3600
    try:
        data = _serializer().loads(token, max_age=max_age)
        return data if isinstance(data, dict) else None
    except (BadSignature, SignatureExpired):
        return None


def token_required(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        auth_header = request.headers.get("Authorization", "")
        token = ""
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
        elif request.args.get("token"):
            token = request.args.get("token", "").strip()

        if not token:
            return jsonify({"error": "Authentication token is required."}), 401

        payload = decode_access_token(token)
        if not payload:
            return jsonify({"error": "Invalid or expired authentication token."}), 401

        user = User.query.filter_by(id=payload.get("user_id"), is_active=True).first()
        if not user:
            return jsonify({"error": "User account not found or inactive."}), 401

        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper
