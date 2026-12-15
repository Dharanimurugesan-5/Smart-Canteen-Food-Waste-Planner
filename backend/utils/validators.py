"""Input validation helpers for Flask REST endpoints."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, Iterable, Tuple

VALID_MEAL_SLOTS = {"Breakfast", "Lunch", "Snacks", "Dinner"}
VALID_PRICE_BANDS = {"Budget", "Standard", "Premium"}
VALID_PERISHABILITIES = {"High", "Medium", "Low"}
VALID_DAY_TYPES = {"Weekday", "Weekend", "Exam", "Holiday"}
VALID_POLICIES = {"conservative", "balanced", "high_service"}


def parse_iso_date(value: Any, field_name: str = "date") -> date:
    if not value or not isinstance(value, str):
        raise ValueError(f"'{field_name}' must be a valid ISO date string (YYYY-MM-DD).")
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ValueError(f"'{field_name}' must be formatted as YYYY-MM-DD.") from exc


def parse_non_negative_int(value: Any, field_name: str) -> int:
    try:
        num = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"'{field_name}' must be an integer.") from exc
    if num < 0:
        raise ValueError(f"'{field_name}' cannot be negative.")
    return num


def parse_positive_float(value: Any, field_name: str) -> float:
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"'{field_name}' must be a number.") from exc
    if num <= 0:
        raise ValueError(f"'{field_name}' must be greater than 0.")
    return num


def validate_enum(value: Any, allowed: Iterable[str], field_name: str) -> str:
    text = str(value).strip() if value is not None else ""
    if text not in allowed:
        raise ValueError(f"'{field_name}' must be one of {sorted(allowed)}.")
    return text


def require_fields(payload: Dict[str, Any], fields: Tuple[str, ...]) -> None:
    missing = [f for f in fields if f not in payload or payload[f] is None or payload[f] == ""]
    if missing:
        raise ValueError(f"Missing required field(s): {', '.join(missing)}.")
