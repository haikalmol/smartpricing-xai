"""PUT /services/{id} price rule: price >= HPP (equality allowed); name-only edits never hit it."""
from decimal import Decimal

from app.models import Service


def _service(client, headers):
    return client.post("/services", json={"name": "Kamar", "listed_price": 100000, "hpp": 50000}, headers=headers).json()


def test_price_equal_to_hpp_is_allowed_below_is_not(client, merchant_headers):
    sid = _service(client, merchant_headers)["id"]
    for field in ("normal_price", "listed_price"):
        assert client.put(f"/services/{sid}", json={field: 50000}, headers=merchant_headers).status_code == 200
        below = client.put(f"/services/{sid}", json={field: 49999}, headers=merchant_headers)
        assert below.status_code == 422 and "HPP" in below.json()["detail"]


def test_name_only_edit_never_rejected_by_price_rule(client, merchant_headers, db_session):
    sid = _service(client, merchant_headers)["id"]
    db = db_session()
    db.get(Service, sid).hpp = Decimal(150000)  # HPP now above both prices
    db.commit()

    resp = client.put(f"/services/{sid}", json={"name": "Kamar Deluks"}, headers=merchant_headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["name"] == "Kamar Deluks"
    assert Decimal(resp.json()["listed_price"]) == Decimal(100000)
