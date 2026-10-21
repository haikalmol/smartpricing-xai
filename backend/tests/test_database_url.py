"""Any pasted Postgres URL form must resolve to the installed psycopg2 driver (v1.0.1 Render outage)."""
from sqlalchemy.engine import make_url

from app.database import _force_psycopg2


def test_every_postgres_scheme_maps_to_psycopg2():
    for scheme in ("postgres", "postgresql", "postgresql+psycopg", "postgresql+psycopg2", "postgresql+asyncpg"):
        url = _force_psycopg2(f"{scheme}://u:p%40ss@db.example.com:5432/postgres")
        assert url == "postgresql+psycopg2://u:p%40ss@db.example.com:5432/postgres"
        assert make_url(url).get_driver_name() == "psycopg2"


def test_non_postgres_urls_untouched():
    assert _force_psycopg2("sqlite:///./smartpricing.db") == "sqlite:///./smartpricing.db"
