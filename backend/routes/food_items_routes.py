"""Food Item Management CRUD Routes."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.extensions import db
from backend.models import FoodItem
from backend.utils.auth import token_required
from backend.utils.validators import (
    VALID_PERISHABILITIES,
    VALID_PRICE_BANDS,
    parse_non_negative_int,
    parse_positive_float,
    require_fields,
    validate_enum,
)

food_items_bp = Blueprint("food_items", __name__, url_prefix="/api/food-items")


@food_items_bp.route("", methods=["GET"])
@token_required
def list_food_items():
    include_inactive = request.args.get("include_inactive", "false").lower() == "true"
    q = FoodItem.query
    if not include_inactive:
        q = q.filter_by(is_active=True)
    items = q.order_by(FoodItem.item_code.asc()).all()
    return jsonify({"items": [item.to_dict() for item in items]})


@food_items_bp.route("/<int:item_id>", methods=["GET"])
@token_required
def get_food_item(item_id: int):
    item = db.session.get(FoodItem, item_id)
    if not item:
        return jsonify({"error": "Food item not found."}), 404
    return jsonify({"item": item.to_dict()})


@food_items_bp.route("", methods=["POST"])
@token_required
def create_food_item():
    data = request.get_json(silent=True) or {}
    require_fields(data, ("item_code", "item_name", "category", "unit_cost", "selling_price"))

    unit_cost = parse_positive_float(data["unit_cost"], "unit_cost")
    selling_price = parse_positive_float(data["selling_price"], "selling_price")
    price_band = validate_enum(
        data.get("price_band", "Standard"), VALID_PRICE_BANDS, "price_band"
    )
    perishability = validate_enum(
        data.get("perishability", "Medium"), VALID_PERISHABILITIES, "perishability"
    )
    shelf_life_hours = parse_non_negative_int(data.get("shelf_life_hours", 5), "shelf_life_hours")
    if shelf_life_hours < 1:
        raise ValueError("'shelf_life_hours' must be at least 1 hour.")

    item = FoodItem(
        item_code=str(data["item_code"]).strip().upper(),
        item_name=str(data["item_name"]).strip(),
        category=str(data["category"]).strip(),
        unit_cost=unit_cost,
        selling_price=selling_price,
        price_band=price_band,
        perishability=perishability,
        shelf_life_hours=shelf_life_hours,
        is_active=bool(data.get("is_active", True)),
    )
    db.session.add(item)
    db.session.commit()
    return jsonify({"item": item.to_dict(), "message": "Food item created."}), 201


@food_items_bp.route("/<int:item_id>", methods=["PUT"])
@token_required
def update_food_item(item_id: int):
    item = db.session.get(FoodItem, item_id)
    if not item:
        return jsonify({"error": "Food item not found."}), 404

    data = request.get_json(silent=True) or {}
    if "item_code" in data and str(data["item_code"]).strip():
        item.item_code = str(data["item_code"]).strip().upper()
    if "item_name" in data and str(data["item_name"]).strip():
        item.item_name = str(data["item_name"]).strip()
    if "category" in data and str(data["category"]).strip():
        item.category = str(data["category"]).strip()
    if "unit_cost" in data:
        item.unit_cost = parse_positive_float(data["unit_cost"], "unit_cost")
    if "selling_price" in data:
        item.selling_price = parse_positive_float(data["selling_price"], "selling_price")
    if "price_band" in data:
        item.price_band = validate_enum(data["price_band"], VALID_PRICE_BANDS, "price_band")
    if "perishability" in data:
        item.perishability = validate_enum(data["perishability"], VALID_PERISHABILITIES, "perishability")
    if "shelf_life_hours" in data:
        sl = parse_non_negative_int(data["shelf_life_hours"], "shelf_life_hours")
        if sl < 1:
            raise ValueError("'shelf_life_hours' must be at least 1 hour.")
        item.shelf_life_hours = sl
    if "is_active" in data:
        item.is_active = bool(data["is_active"])

    db.session.commit()
    return jsonify({"item": item.to_dict(), "message": "Food item updated."})


@food_items_bp.route("/<int:item_id>", methods=["DELETE"])
@token_required
def delete_food_item(item_id: int):
    item = db.session.get(FoodItem, item_id)
    if not item:
        return jsonify({"error": "Food item not found."}), 404
    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": "Food item deleted."})
