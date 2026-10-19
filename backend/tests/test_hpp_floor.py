"""Audit example: listed 100.000, suggestion 85.000, HPP then raised to 90.000 -> must not be approvable."""
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.models import Recommendation, RecommendationStatus, Service
from app.routers import recommendations as rec_router


@pytest.fixture
def fake_engine(monkeypatch):
    """Engine always suggests 85.000, clamped to HPP like the real one."""
    def _generate(listed_price, hpp, lat, lon, label=None):
        price = max(Decimal(85000), hpp)
        return SimpleNamespace(suggested_price=price, rationale_text="Cuaca: Hujan.", weather_snapshot_json=None)

    monkeypatch.setattr(rec_router, "generate_recommendation", _generate)


@pytest.fixture
def service_with_pending(client, merchant_headers, fake_engine):
    resp = client.post("/services", json={"name": "Kamar", "listed_price": 100000, "hpp": 50000}, headers=merchant_headers)
    service_id = resp.json()["id"]
    rec = client.get(f"/recommendations/current?service_id={service_id}", headers=merchant_headers).json()
    assert Decimal(rec["suggested_price"]) == Decimal(85000)
    return service_id, rec["id"]


def test_hpp_update_expires_pending_and_blocks_approval(client, merchant_headers, service_with_pending, db_session):
    service_id, rec_id = service_with_pending
    assert client.put(f"/services/{service_id}/hpp", json={"hpp": 90000}, headers=merchant_headers).status_code == 200

    resp = client.post(f"/recommendations/{rec_id}/respond", json={"status": "approved"}, headers=merchant_headers)
    assert resp.status_code == 409
    db = db_session()
    assert db.get(Recommendation, rec_id).status == RecommendationStatus.expired
    assert db.get(Service, service_id).listed_price == Decimal(100000)


def test_respond_rechecks_hpp_even_if_expiry_was_bypassed(client, merchant_headers, service_with_pending, db_session):
    service_id, rec_id = service_with_pending
    db = db_session()
    db.get(Service, service_id).hpp = Decimal(90000)  # raised behind the API's back: no expiry ran
    db.commit()

    resp = client.post(f"/recommendations/{rec_id}/respond", json={"status": "approved"}, headers=merchant_headers)
    assert resp.status_code == 409
    assert "HPP" in resp.json()["detail"]


def test_current_replaces_pending_below_hpp(client, merchant_headers, service_with_pending, db_session):
    service_id, rec_id = service_with_pending
    db = db_session()
    db.get(Service, service_id).hpp = Decimal(90000)
    db.commit()

    rec = client.get(f"/recommendations/current?service_id={service_id}", headers=merchant_headers).json()
    assert rec["id"] != rec_id
    assert Decimal(rec["suggested_price"]) >= Decimal(90000)
    db = db_session()
    assert db.get(Recommendation, rec_id).status == RecommendationStatus.expired
