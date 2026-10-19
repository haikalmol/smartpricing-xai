"""Recommendations discount from normal_price, so repeated approvals don't compound toward HPP."""
from decimal import Decimal

import pytest

from app.engine import weighting
from app.models import Recommendation, RecommendationStatus, Service


@pytest.fixture
def rainy_quiet(monkeypatch):
    """Real engine, fixed signals: rain + few tourist spots -> a real discount every time."""
    monkeypatch.setattr(weighting, "fetch_weather", lambda lat, lon: weighting.WeatherSignal("Rain", "hujan ringan", 26.0))
    monkeypatch.setattr(weighting, "fetch_density", lambda lat, lon: weighting.DensitySignal(nearby_count=2))


def _service(client, headers):
    return client.post("/services", json={"name": "Kamar", "listed_price": 100000, "hpp": 50000}, headers=headers).json()


def _current(client, headers, service_id):
    return client.get(f"/recommendations/current?service_id={service_id}", headers=headers).json()


def _approve(client, headers, rec_id):
    resp = client.post(f"/recommendations/{rec_id}/respond", json={"status": "approved"}, headers=headers)
    assert resp.status_code == 200, resp.text


def test_two_approvals_in_a_row_do_not_compound(client, merchant_headers, rainy_quiet, db_session):
    service = _service(client, merchant_headers)
    assert Decimal(service["normal_price"]) == Decimal(100000)

    first = _current(client, merchant_headers, service["id"])
    assert Decimal(first["suggested_price"]) < Decimal(100000)
    _approve(client, merchant_headers, first["id"])

    second = _current(client, merchant_headers, service["id"])
    assert second["id"] != first["id"]
    assert Decimal(second["suggested_price"]) == Decimal(first["suggested_price"])
    _approve(client, merchant_headers, second["id"])

    row = db_session().get(Service, service["id"])
    assert row.normal_price == Decimal(100000)  # approval never touches it
    assert row.listed_price == Decimal(first["suggested_price"])


def test_editing_normal_price_expires_pending(client, merchant_headers, rainy_quiet, db_session):
    service = _service(client, merchant_headers)
    rec = _current(client, merchant_headers, service["id"])
    resp = client.put(f"/services/{service['id']}", json={"normal_price": 120000}, headers=merchant_headers)
    assert resp.status_code == 200, resp.text
    assert db_session().get(Recommendation, rec["id"]).status == RecommendationStatus.expired
