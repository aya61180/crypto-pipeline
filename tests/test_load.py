from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

import load

NOW = datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc)

ROWS = [
    {
        "coin_id": "bitcoin", "symbol": "btc", "name": "Bitcoin",
        "price_usd": 47000.0, "market_cap": 900_000_000_000,
        "volume_24h": 30_000_000_000, "change_24h_pct": 1.5,
        "extracted_at": NOW,
    },
    {
        "coin_id": "ethereum", "symbol": "eth", "name": "Ethereum",
        "price_usd": 1450.0, "market_cap": 170_000_000_000,
        "volume_24h": 10_000_000_000, "change_24h_pct": -0.8,
        "extracted_at": NOW,
    },
]


@pytest.fixture
def fake_db(monkeypatch):
    """Remplace psycopg2 : aucun accès réel à PostgreSQL pendant les tests."""
    conn = MagicMock()
    cur = conn.cursor.return_value.__enter__.return_value
    cur.rowcount = 2

    captured = {}

    def fake_execute_values(cursor, sql, values):
        captured["sql"] = sql
        captured["values"] = values

    monkeypatch.setattr(load.psycopg2, "connect", lambda **kwargs: conn)
    monkeypatch.setattr(load, "execute_values", fake_execute_values)
    return conn, captured


def test_load_prices_returns_number_of_inserted_rows(fake_db):
    assert load.load_prices(ROWS) == 2


def test_load_prices_sends_values_in_column_order(fake_db):
    _, captured = fake_db

    load.load_prices(ROWS)

    assert captured["values"][0] == (
        "bitcoin", "btc", "Bitcoin", 47000.0,
        900_000_000_000, 30_000_000_000, 1.5, NOW,
    )
    assert len(captured["values"]) == 2


def test_insert_is_idempotent(fake_db):
    """ON CONFLICT DO NOTHING : rejouer un chargement ne crée pas de doublons."""
    _, captured = fake_db

    load.load_prices(ROWS)

    assert "ON CONFLICT (coin_id, extracted_at) DO NOTHING" in captured["sql"]


def test_connection_is_closed_after_success(fake_db):
    conn, _ = fake_db

    load.load_prices(ROWS)

    conn.close.assert_called_once()


def test_connection_is_closed_even_when_insert_fails(fake_db, monkeypatch):
    conn, _ = fake_db

    def broken_insert(cursor, sql, values):
        raise RuntimeError("insertion impossible")

    monkeypatch.setattr(load, "execute_values", broken_insert)

    with pytest.raises(RuntimeError):
        load.load_prices(ROWS)

    conn.close.assert_called_once()