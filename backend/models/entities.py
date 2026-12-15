"""SQLAlchemy ORM Models matching database/schema.sql."""

from __future__ import annotations

from datetime import datetime, timezone

from backend.extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(32), nullable=False, default="manager")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role,
            "is_active": self.is_active,
        }


class FoodItem(db.Model):
    __tablename__ = "food_items"

    id = db.Column(db.Integer, primary_key=True)
    item_code = db.Column(db.String(32), unique=True, nullable=False)
    item_name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(64), nullable=False)
    unit_cost = db.Column(db.Float, nullable=False)
    selling_price = db.Column(db.Float, nullable=False)
    price_band = db.Column(db.String(16), nullable=False, default="Standard")
    perishability = db.Column(db.String(16), nullable=False, default="Medium")
    shelf_life_hours = db.Column(db.Integer, nullable=False, default=5)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "item_code": self.item_code,
            "item_name": self.item_name,
            "category": self.category,
            "unit_cost": float(self.unit_cost),
            "selling_price": float(self.selling_price),
            "price_band": self.price_band,
            "perishability": self.perishability,
            "shelf_life_hours": int(self.shelf_life_hours),
            "is_active": bool(self.is_active),
        }


class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    event_date = db.Column(db.Date, nullable=False, index=True)
    event_name = db.Column(db.String(140), nullable=False)
    event_type = db.Column(db.String(64), nullable=False, default="Campus Event")
    expected_boost_pct = db.Column(db.Float, nullable=False, default=25.0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_cancelled = db.Column(db.Boolean, nullable=False, default=False)
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_date": self.event_date.isoformat(),
            "event_name": self.event_name,
            "event_type": self.event_type,
            "expected_boost_pct": float(self.expected_boost_pct),
            "is_active": bool(self.is_active),
            "is_cancelled": bool(self.is_cancelled),
            "notes": self.notes or "",
        }


class ClosureDay(db.Model):
    __tablename__ = "closure_days"

    id = db.Column(db.Integer, primary_key=True)
    closure_date = db.Column(db.Date, unique=True, nullable=False)
    reason = db.Column(db.String(200), nullable=False)
    is_closed = db.Column(db.Boolean, nullable=False, default=True)
    corrected_by_manager = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "closure_date": self.closure_date.isoformat(),
            "reason": self.reason,
            "is_closed": bool(self.is_closed),
            "corrected_by_manager": bool(self.corrected_by_manager),
        }


class CostSetting(db.Model):
    __tablename__ = "cost_settings"

    id = db.Column(db.Integer, primary_key=True)
    setting_key = db.Column(db.String(64), unique=True, nullable=False)
    shortage_penalty_multiplier = db.Column(db.Float, nullable=False, default=1.5)
    waste_penalty_multiplier = db.Column(db.Float, nullable=False, default=1.0)
    high_perishability_max_overprep_pct = db.Column(db.Float, nullable=False, default=12.0)
    medium_perishability_max_overprep_pct = db.Column(db.Float, nullable=False, default=25.0)
    low_perishability_max_overprep_pct = db.Column(db.Float, nullable=False, default=40.0)
    currency_symbol = db.Column(db.String(8), nullable=False, default="INR")
    time_horizon_label = db.Column(db.String(64), nullable=False, default="Next single meal service")
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "setting_key": self.setting_key,
            "shortage_penalty_multiplier": float(self.shortage_penalty_multiplier),
            "waste_penalty_multiplier": float(self.waste_penalty_multiplier),
            "high_perishability_max_overprep_pct": float(self.high_perishability_max_overprep_pct),
            "medium_perishability_max_overprep_pct": float(self.medium_perishability_max_overprep_pct),
            "low_perishability_max_overprep_pct": float(self.low_perishability_max_overprep_pct),
            "currency_symbol": self.currency_symbol,
            "time_horizon_label": self.time_horizon_label,
        }


class InventoryRecord(db.Model):
    __tablename__ = "inventory_records"

    id = db.Column(db.Integer, primary_key=True)
    service_date = db.Column(db.Date, nullable=False, index=True)
    meal_slot = db.Column(db.String(16), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("food_items.id", ondelete="CASCADE"), nullable=False)
    units_prepared = db.Column(db.Integer, nullable=False)
    units_sold = db.Column(db.Integer, nullable=False)
    leftover_units = db.Column(db.Integer, nullable=False)
    other_disposal_units = db.Column(db.Integer, nullable=False, default=0)
    disposal_notes = db.Column(db.String(255), nullable=True)
    reconciliation_status = db.Column(db.String(32), nullable=False, default="MATCHED")
    reconciliation_diff = db.Column(db.Integer, nullable=False, default=0)
    stockout_censored = db.Column(db.Boolean, nullable=False, default=False)
    data_origin = db.Column(db.String(32), nullable=False, default="MANAGER_ENTRY")
    is_synthetic = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    food_item = db.relationship("FoodItem", lazy="joined")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "service_date": self.service_date.isoformat(),
            "meal_slot": self.meal_slot,
            "item_id": self.item_id,
            "item_code": self.food_item.item_code if self.food_item else None,
            "item_name": self.food_item.item_name if self.food_item else None,
            "units_prepared": int(self.units_prepared),
            "units_sold": int(self.units_sold),
            "leftover_units": int(self.leftover_units),
            "other_disposal_units": int(self.other_disposal_units),
            "disposal_notes": self.disposal_notes or "",
            "reconciliation_status": self.reconciliation_status,
            "reconciliation_diff": int(self.reconciliation_diff),
            "stockout_censored": bool(self.stockout_censored),
            "data_origin": self.data_origin,
            "is_synthetic": bool(self.is_synthetic),
        }


class DemandRecord(db.Model):
    __tablename__ = "demand_records"

    id = db.Column(db.Integer, primary_key=True)
    service_date = db.Column(db.Date, nullable=False, index=True)
    meal_slot = db.Column(db.String(16), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("food_items.id", ondelete="CASCADE"), nullable=False)
    units_prepared = db.Column(db.Integer, nullable=False)
    units_sold = db.Column(db.Integer, nullable=False)
    leftover_units = db.Column(db.Integer, nullable=False)
    price_band = db.Column(db.String(16), nullable=False)
    event_flag = db.Column(db.Integer, nullable=False, default=0)
    day_type = db.Column(db.String(16), nullable=False, default="Weekday")
    closure_flag = db.Column(db.Boolean, nullable=False, default=False)
    stockout_censored = db.Column(db.Boolean, nullable=False, default=False)
    estimated_unconstrained_demand = db.Column(db.Float, nullable=False)
    data_origin = db.Column(db.String(32), nullable=False, default="SYNTHETIC")
    is_synthetic = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    food_item = db.relationship("FoodItem", lazy="joined")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "service_date": self.service_date.isoformat(),
            "meal_slot": self.meal_slot,
            "item_id": self.item_id,
            "item_code": self.food_item.item_code if self.food_item else None,
            "item_name": self.food_item.item_name if self.food_item else None,
            "units_prepared": int(self.units_prepared),
            "units_sold": int(self.units_sold),
            "leftover_units": int(self.leftover_units),
            "price_band": self.price_band,
            "event_flag": int(self.event_flag),
            "day_type": self.day_type,
            "closure_flag": bool(self.closure_flag),
            "stockout_censored": bool(self.stockout_censored),
            "estimated_unconstrained_demand": float(self.estimated_unconstrained_demand),
            "data_origin": self.data_origin,
            "is_synthetic": bool(self.is_synthetic),
        }


class Forecast(db.Model):
    __tablename__ = "forecasts"

    id = db.Column(db.Integer, primary_key=True)
    service_date = db.Column(db.Date, nullable=False, index=True)
    meal_slot = db.Column(db.String(16), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("food_items.id", ondelete="CASCADE"), nullable=False)
    model_name = db.Column(db.String(64), nullable=False)
    model_version = db.Column(db.String(64), nullable=False)
    predicted_demand = db.Column(db.Float, nullable=False)
    baseline_demand = db.Column(db.Float, nullable=False)
    ci_lower = db.Column(db.Float, nullable=False)
    ci_upper = db.Column(db.Float, nullable=False)
    event_flag = db.Column(db.Integer, nullable=False, default=0)
    day_type = db.Column(db.String(16), nullable=False, default="Weekday")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    food_item = db.relationship("FoodItem", lazy="joined")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "service_date": self.service_date.isoformat(),
            "meal_slot": self.meal_slot,
            "item_id": self.item_id,
            "item_code": self.food_item.item_code if self.food_item else None,
            "item_name": self.food_item.item_name if self.food_item else None,
            "model_name": self.model_name,
            "model_version": self.model_version,
            "predicted_demand": float(self.predicted_demand),
            "baseline_demand": float(self.baseline_demand),
            "ci_lower": float(self.ci_lower),
            "ci_upper": float(self.ci_upper),
            "event_flag": int(self.event_flag),
            "day_type": self.day_type,
        }


class PreparationRecommendation(db.Model):
    __tablename__ = "preparation_recommendations"

    id = db.Column(db.Integer, primary_key=True)
    forecast_id = db.Column(db.Integer, db.ForeignKey("forecasts.id", ondelete="SET NULL"), nullable=True)
    item_id = db.Column(db.Integer, db.ForeignKey("food_items.id", ondelete="CASCADE"), nullable=False)
    service_date = db.Column(db.Date, nullable=False, index=True)
    meal_slot = db.Column(db.String(16), nullable=False)
    policy = db.Column(db.String(32), nullable=False, default="balanced")
    recommended_qty = db.Column(db.Integer, nullable=False)
    shelf_life_capped = db.Column(db.Boolean, nullable=False, default=False)
    expected_waste_units = db.Column(db.Float, nullable=False)
    expected_shortage_units = db.Column(db.Float, nullable=False)
    expected_waste_cost = db.Column(db.Float, nullable=False)
    expected_lost_sales_cost = db.Column(db.Float, nullable=False)
    total_expected_cost = db.Column(db.Float, nullable=False)
    explanation = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    food_item = db.relationship("FoodItem", lazy="joined")
    forecast = db.relationship("Forecast", lazy="joined")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "forecast_id": self.forecast_id,
            "item_id": self.item_id,
            "item_code": self.food_item.item_code if self.food_item else None,
            "item_name": self.food_item.item_name if self.food_item else None,
            "service_date": self.service_date.isoformat(),
            "meal_slot": self.meal_slot,
            "policy": self.policy,
            "recommended_qty": int(self.recommended_qty),
            "shelf_life_capped": bool(self.shelf_life_capped),
            "expected_waste_units": float(self.expected_waste_units),
            "expected_shortage_units": float(self.expected_shortage_units),
            "expected_waste_cost": float(self.expected_waste_cost),
            "expected_lost_sales_cost": float(self.expected_lost_sales_cost),
            "total_expected_cost": float(self.total_expected_cost),
            "explanation": self.explanation,
        }


class ManagerOverride(db.Model):
    __tablename__ = "manager_overrides"

    id = db.Column(db.Integer, primary_key=True)
    recommendation_id = db.Column(
        db.Integer, db.ForeignKey("preparation_recommendations.id", ondelete="SET NULL"), nullable=True
    )
    item_id = db.Column(db.Integer, db.ForeignKey("food_items.id", ondelete="CASCADE"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    service_date = db.Column(db.Date, nullable=False, index=True)
    meal_slot = db.Column(db.String(16), nullable=False)
    original_recommended_qty = db.Column(db.Integer, nullable=False)
    override_qty = db.Column(db.Integer, nullable=False)
    override_reason = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    food_item = db.relationship("FoodItem", lazy="joined")
    user = db.relationship("User", lazy="joined")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "recommendation_id": self.recommendation_id,
            "item_id": self.item_id,
            "item_code": self.food_item.item_code if self.food_item else None,
            "item_name": self.food_item.item_name if self.food_item else None,
            "username": self.user.username if self.user else "manager",
            "service_date": self.service_date.isoformat(),
            "meal_slot": self.meal_slot,
            "original_recommended_qty": int(self.original_recommended_qty),
            "override_qty": int(self.override_qty),
            "override_reason": self.override_reason,
            "created_at": self.created_at.isoformat(),
        }
