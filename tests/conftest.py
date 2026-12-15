"""Pytest fixtures for isolated Flask + DB + ML testing."""

from __future__ import annotations

import secrets

import pytest

from backend.app import create_app
from backend.config import TestingConfig
from backend.extensions import db
from backend.services.seed_service import seed_database


@pytest.fixture(scope="module")
def test_manager_password() -> str:
    # Ephemeral per-run test secret; no usable default credential is stored in repo.
    return f"Test-{secrets.token_urlsafe(12)}"


@pytest.fixture(scope="module")
def app(test_manager_password: str):
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        seed_database(manager_password=test_manager_password)
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth_headers(client, test_manager_password: str):
    resp = client.post(
        "/api/auth/login",
        json={"username": "manager", "password": test_manager_password},
    )
    assert resp.status_code == 200
    token = resp.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}
