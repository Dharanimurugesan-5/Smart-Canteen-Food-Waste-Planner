"""API & CRUD integration tests across all 10 application pages."""

from __future__ import annotations


def test_auth_and_protected_routes(client, auth_headers):
    unauth = client.get("/api/dashboard/summary")
    assert unauth.status_code == 401

    me = client.get("/api/auth/me", headers=auth_headers)
    assert me.status_code == 200
    assert me.get_json()["user"]["username"] == "manager"


def test_dashboard_kpis_and_series(client, auth_headers):
    resp = client.get("/api/dashboard/summary", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["kpis"]["total_food_items"] >= 5
    assert data["kpis"]["total_prepared_qty"] > 0
    assert data["kpis"]["predicted_demand_next_service"] > 0
    assert len(data["daily_series"]) > 0
    assert "SYNTHETIC" in data["data_origins"]


def test_food_items_crud(client, auth_headers):
    create = client.post(
        "/api/food-items",
        headers=auth_headers,
        json={
            "item_code": "ITEM-99",
            "item_name": "Masala Dosa",
            "category": "Breakfast",
            "unit_cost": 22,
            "selling_price": 45,
            "price_band": "Budget",
            "perishability": "High",
            "shelf_life_hours": 3,
        },
    )
    assert create.status_code == 201
    item_id = create.get_json()["item"]["id"]

    upd = client.put(
        f"/api/food-items/{item_id}",
        headers=auth_headers,
        json={"selling_price": 50},
    )
    assert upd.status_code == 200
    assert upd.get_json()["item"]["selling_price"] == 50.0

    delete = client.delete(f"/api/food-items/{item_id}", headers=auth_headers)
    assert delete.status_code == 200


def test_inventory_mismatch_and_analytics_and_reports(client, auth_headers):
    items = client.get("/api/food-items", headers=auth_headers).get_json()["items"]
    first_id = items[0]["id"]

    bad_inv = client.post(
        "/api/inventory",
        headers=auth_headers,
        json={
            "service_date": "2026-11-25",
            "meal_slot": "Lunch",
            "item_id": first_id,
            "units_prepared": 100,
            "units_sold": 80,
            "leftover_units": 12,
        },
    )
    assert bad_inv.status_code == 201
    body = bad_inv.get_json()
    assert body["reconciliation"]["reconciliation_status"] == "MISMATCH"
    assert body["reconciliation"]["reconciliation_diff"] == 8

    # Clean up test inventory entry
    rec_id = body["record"]["id"]
    del_resp = client.delete(f"/api/inventory/{rec_id}", headers=auth_headers)
    assert del_resp.status_code == 200

    analytics = client.get("/api/analytics/waste", headers=auth_headers)
    assert analytics.status_code == 200
    assert len(analytics.get_json()["item_waste"]) >= 5

    for rtype in ("daily", "weekly", "waste", "forecast"):
        csv_resp = client.get(f"/api/reports/{rtype}?format=csv", headers=auth_headers)
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp.content_type

        pdf_resp = client.get(f"/api/reports/{rtype}?format=pdf", headers=auth_headers)
        assert pdf_resp.status_code == 200
        assert pdf_resp.data[:4] == b"%PDF"


def test_manager_override_and_closure_correction(client, auth_headers):
    items = client.get("/api/food-items", headers=auth_headers).get_json()["items"]
    first_id = items[0]["id"]

    rec_resp = client.post(
        "/api/recommendations/generate",
        headers=auth_headers,
        json={"item_id": first_id, "service_date": "2026-11-20", "meal_slot": "Lunch", "policy": "balanced"},
    )
    assert rec_resp.status_code == 200
    rec_item = rec_resp.get_json()["items"][0]
    rec_qty = rec_item["recommendation"]["recommended_qty"]

    ov_resp = client.post(
        "/api/recommendations/override",
        headers=auth_headers,
        json={
            "recommendation_id": rec_item["recommendation_id"],
            "item_id": first_id,
            "service_date": "2026-11-20",
            "meal_slot": "Lunch",
            "original_recommended_qty": rec_qty,
            "override_qty": rec_qty + 10,
            "override_reason": "Visiting guest delegation expected for Lunch",
        },
    )
    assert ov_resp.status_code == 201
    assert ov_resp.get_json()["override"]["override_qty"] == rec_qty + 10

    cl_resp = client.post(
        "/api/settings/closures",
        headers=auth_headers,
        json={"closure_date": "2026-12-25", "reason": "Christmas Holiday", "is_closed": True},
    )
    assert cl_resp.status_code == 201
    closed_pred = client.post(
        "/api/forecasts/predict",
        headers=auth_headers,
        json={"item_id": first_id, "service_date": "2026-12-25", "meal_slot": "Lunch"},
    )
    assert closed_pred.status_code == 200
    assert closed_pred.get_json()["predictions"][0]["predicted_demand"] == 0.0
