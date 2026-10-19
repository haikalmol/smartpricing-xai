"""Shared fixtures for API tests: in-memory SQLite + FastAPI TestClient.

Never touches the real database in .env (get_db is overridden) and never
calls OpenWeather/Geoapify (tests monkeypatch the fetch functions).
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("SECRET_KEY", "test-secret-key-at-least-32-bytes-long!!")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)
    yield Session
    engine.dispose()


@pytest.fixture
def client(db_session):
    def _get_db():
        db = db_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def merchant_headers(client, db_session, monkeypatch):
    """Registers a merchant (geocoding stubbed) and gives it coordinates so /current can run."""
    from app.models import Merchant
    from app.routers import auth as auth_router

    monkeypatch.setattr(auth_router, "geocode_location", lambda _text: None)
    resp = client.post("/auth/register", json={
        "email": "uji@example.com", "password": "rahasia123", "name": "Uji",
        "business_name": "Homestay Uji", "location": "Banda Aceh",
    })
    assert resp.status_code == 201, resp.text
    db = db_session()
    merchant = db.get(Merchant, resp.json()["merchant"]["id"])
    merchant.latitude, merchant.longitude = 5.55, 95.32
    db.commit()
    db.close()
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}
