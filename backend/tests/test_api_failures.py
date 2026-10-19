"""External API failure (OpenWeather / Geoapify) must degrade to a neutral signal, never crash."""
from datetime import date
from decimal import Decimal

import requests

from app.engine import weighting
from app.models import Merchant
from app.routers import auth as auth_router


def _boom(*_args, **_kwargs):
    raise requests.ConnectionError("API down")


def test_fetchers_return_neutral_signals_on_failure(monkeypatch):
    monkeypatch.setattr(weighting.requests, "get", _boom)
    assert weighting.fetch_weather(5.55, 95.32) is weighting.WEATHER_UNAVAILABLE
    assert weighting.fetch_density(5.55, 95.32) is weighting.DENSITY_UNAVAILABLE


def test_recommendation_still_generated_with_zero_points_and_note(monkeypatch):
    monkeypatch.setattr(weighting.requests, "get", _boom)
    result = weighting.generate_recommendation(
        Decimal(100000), Decimal(1), 5.55, 95.32, on_date=date(2026, 10, 21)  # plain Wednesday
    )
    by_name = {c.input_name: c for c in result.contributions}
    assert by_name["weather"].points == 0
    assert by_name["density"].points == 0
    assert result.discount_pct == weighting.BASE_DISCOUNT_PCT
    assert "data cuaca belum tersedia" in result.rationale_text
    assert "data kepadatan lokasi belum tersedia" in result.rationale_text
    assert "tempat wisata di sekitar" not in by_name["density"].fragment


def test_registration_succeeds_when_geoapify_fails(client, db_session, monkeypatch):
    monkeypatch.setattr(auth_router, "geocode_location", _boom)
    resp = client.post("/auth/register", json={
        "email": "gagal@example.com", "password": "rahasia123", "name": "Uji",
        "business_name": "Sewa Motor", "location": "Banda Aceh",
    })
    assert resp.status_code == 201, resp.text
    merchant = db_session().get(Merchant, resp.json()["merchant"]["id"])
    assert merchant.latitude is None and merchant.longitude is None
