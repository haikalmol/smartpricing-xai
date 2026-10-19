"""'Setuju' applies suggested_price to the catalogue; 'Tolak' leaves it unchanged."""
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.models import Recommendation, Service
from app.routers import recommendations as rec_router


@pytest.fixture
def pending(client, merchant_headers, monkeypatch):
    monkeypatch.setattr(
        rec_router, "generate_recommendation",
        lambda *a, **k: SimpleNamespace(suggested_price=Decimal(85000), rationale_text="Uji.", weather_snapshot_json=None),
    )
    service_id = client.post(
        "/services", json={"name": "Kamar", "listed_price": 100000, "hpp": 50000}, headers=merchant_headers
    ).json()["id"]
    rec_id = client.get(f"/recommendations/current?service_id={service_id}", headers=merchant_headers).json()["id"]
    return service_id, rec_id


def _respond(client, headers, rec_id, status):
    resp = client.post(f"/recommendations/{rec_id}/respond", json={"status": status}, headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_approve_applies_price_and_records_previous(client, merchant_headers, pending, db_session):
    service_id, rec_id = pending
    body = _respond(client, merchant_headers, rec_id, "approved")
    assert Decimal(body["previous_price"]) == Decimal(100000)
    catalogue = {s["id"]: s for s in client.get("/services", headers=merchant_headers).json()}
    assert Decimal(catalogue[service_id]["listed_price"]) == Decimal(85000)


def test_reject_leaves_price_unchanged(client, merchant_headers, pending, db_session):
    service_id, rec_id = pending
    body = _respond(client, merchant_headers, rec_id, "rejected")
    assert body["previous_price"] is None
    assert db_session().get(Service, service_id).listed_price == Decimal(100000)


def test_edit_service_validates_and_checks_ownership(client, merchant_headers, pending, db_session):
    service_id, rec_id = pending
    ok = client.put(f"/services/{service_id}", json={"name": "Kamar AC", "listed_price": 120000}, headers=merchant_headers)
    assert ok.status_code == 200 and ok.json()["name"] == "Kamar AC"
    # recommendations are based on normal_price, so a listed_price edit doesn't make them stale
    assert db_session().get(Recommendation, rec_id).status.value == "pending"

    below_hpp = client.put(f"/services/{service_id}", json={"name": "Kamar", "listed_price": 40000}, headers=merchant_headers)
    assert below_hpp.status_code == 422
    zero = client.put(f"/services/{service_id}", json={"name": "Kamar", "listed_price": 0}, headers=merchant_headers)
    assert zero.status_code == 422

    other = client.post("/auth/register", json={
        "email": "lain@example.com", "password": "rahasia123", "name": "Lain",
        "business_name": "Lain", "location": "Sabang",
    }).json()["access_token"]
    stranger = client.put(f"/services/{service_id}", json={"name": "X", "listed_price": 120000},
                          headers={"Authorization": f"Bearer {other}"})
    assert stranger.status_code == 404
