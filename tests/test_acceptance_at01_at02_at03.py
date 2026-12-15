"""Official ML-05 Acceptance Tests (AT-01, AT-02, AT-03) with Saved Log Evidence."""

from __future__ import annotations

import json
from pathlib import Path

from backend.services.reconciliation_service import evaluate_inventory_entry

LOGS_DIR = Path(__file__).resolve().parent / "logs"


def test_acceptance_at01_at02_at03(client, auth_headers):
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_entries = {}

    items = client.get("/api/food-items", headers=auth_headers).get_json()["items"]
    popular_item = items[0]

    # -------------------------------------------------------------------------
    # AT-01: A popular food item sells out early.
    # System must NOT assume observed sales equal unconstrained demand.
    # -------------------------------------------------------------------------
    censor_eval = evaluate_inventory_entry(
        units_prepared=100,
        units_sold=100,
        leftover_units=0,
        other_disposal_units=0,
        is_closed=False,
    )
    assert censor_eval["stockout_censored"] is True
    assert censor_eval["estimated_unconstrained_demand"] > 100

    # Also verify via live DB demand/inventory entry on a new service date
    inv_resp = client.post(
        "/api/inventory",
        headers=auth_headers,
        json={
            "service_date": "2026-11-26",
            "meal_slot": "Lunch",
            "item_id": popular_item["id"],
            "units_prepared": 100,
            "units_sold": 100,
            "leftover_units": 0,
        },
    )
    assert inv_resp.status_code == 201
    inv_data = inv_resp.get_json()
    assert inv_data["reconciliation"]["stockout_censored"] is True
    assert inv_data["reconciliation"]["estimated_unconstrained_demand"] > 100
    client.delete(f"/api/inventory/{inv_data['record']['id']}", headers=auth_headers)

    log_entries["AT-01"] = {
        "condition": "Popular item sells out early (prepared=100, sold=100, leftover=0)",
        "observed_units_sold": 100,
        "stockout_censored": inv_data["reconciliation"]["stockout_censored"],
        "estimated_unconstrained_demand": inv_data["reconciliation"]["estimated_unconstrained_demand"],
        "passed": True,
    }

    # -------------------------------------------------------------------------
    # AT-02: A planned event is cancelled.
    # New preparation recommendation must respond to the changed event feature.
    # -------------------------------------------------------------------------
    ev_create = client.post(
        "/api/settings/events",
        headers=auth_headers,
        json={
            "event_date": "2026-11-28",
            "event_name": "Annual Food & Science Expo",
            "event_type": "Campus Fest",
            "expected_boost_pct": 30,
            "is_active": True,
            "is_cancelled": False,
        },
    )
    assert ev_create.status_code == 201
    ev_id = ev_create.get_json()["event"]["id"]

    rec_before = client.post(
        "/api/recommendations/generate",
        headers=auth_headers,
        json={
            "item_id": popular_item["id"],
            "service_date": "2026-11-28",
            "meal_slot": "Lunch",
            "policy": "balanced",
            "persist": False,
        },
    ).get_json()["items"][0]

    # Now cancel the planned event
    ev_cancel = client.put(
        f"/api/settings/events/{ev_id}",
        headers=auth_headers,
        json={"is_cancelled": True},
    )
    assert ev_cancel.status_code == 200

    rec_after = client.post(
        "/api/recommendations/generate",
        headers=auth_headers,
        json={
            "item_id": popular_item["id"],
            "service_date": "2026-11-28",
            "meal_slot": "Lunch",
            "policy": "balanced",
            "persist": False,
        },
    ).get_json()["items"][0]

    assert rec_before["forecast"]["event_flag"] == 1
    assert rec_after["forecast"]["event_flag"] == 0
    assert rec_after["forecast"]["predicted_demand"] < rec_before["forecast"]["predicted_demand"]
    assert rec_after["recommendation"]["recommended_qty"] < rec_before["recommendation"]["recommended_qty"]

    log_entries["AT-02"] = {
        "condition": "Planned event on 2026-11-28 is cancelled",
        "before_cancel": {
            "event_flag": rec_before["forecast"]["event_flag"],
            "predicted_demand": rec_before["forecast"]["predicted_demand"],
            "recommended_qty": rec_before["recommendation"]["recommended_qty"],
        },
        "after_cancel": {
            "event_flag": rec_after["forecast"]["event_flag"],
            "predicted_demand": rec_after["forecast"]["predicted_demand"],
            "recommended_qty": rec_after["recommendation"]["recommended_qty"],
        },
        "passed": True,
    }

    # -------------------------------------------------------------------------
    # AT-03: Manager changes shortage penalty.
    # System must show how recommended quantity and expected cost trade-off change.
    # -------------------------------------------------------------------------
    sim_low = client.post(
        "/api/simulator/run",
        headers=auth_headers,
        json={
            "item_id": popular_item["id"],
            "service_date": "2026-11-29",
            "meal_slot": "Lunch",
            "shortage_penalty": 20.0,
            "waste_penalty": float(popular_item["unit_cost"]),
            "event_flag": 0,
            "perishability": "Medium",
        },
    ).get_json()

    sim_high = client.post(
        "/api/simulator/run",
        headers=auth_headers,
        json={
            "item_id": popular_item["id"],
            "service_date": "2026-11-29",
            "meal_slot": "Lunch",
            "shortage_penalty": 180.0,
            "waste_penalty": float(popular_item["unit_cost"]),
            "event_flag": 0,
            "perishability": "Medium",
        },
    ).get_json()

    bal_low = next(p for p in sim_low["policies"] if p["policy"] == "balanced")
    bal_high = next(p for p in sim_high["policies"] if p["policy"] == "balanced")

    assert bal_high["recommended_qty"] > bal_low["recommended_qty"]
    assert bal_high["expected_waste_cost"] >= bal_low["expected_waste_cost"]
    assert bal_high["expected_shortage_units"] <= bal_low["expected_shortage_units"]

    log_entries["AT-03"] = {
        "condition": "Shortage penalty increased from 20.0 to 180.0",
        "low_penalty_balanced": {
            "shortage_penalty": 20.0,
            "recommended_qty": bal_low["recommended_qty"],
            "expected_waste_cost": bal_low["expected_waste_cost"],
            "expected_lost_sales_cost": bal_low["expected_lost_sales_cost"],
            "total_expected_cost": bal_low["total_expected_cost"],
        },
        "high_penalty_balanced": {
            "shortage_penalty": 180.0,
            "recommended_qty": bal_high["recommended_qty"],
            "expected_waste_cost": bal_high["expected_waste_cost"],
            "expected_lost_sales_cost": bal_high["expected_lost_sales_cost"],
            "total_expected_cost": bal_high["total_expected_cost"],
        },
        "passed": True,
    }

    log_path = LOGS_DIR / "acceptance_test_results.json"
    log_path.write_text(json.dumps(log_entries, indent=2), encoding="utf-8")
