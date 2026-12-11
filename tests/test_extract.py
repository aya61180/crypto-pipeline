from unittest.mock import MagicMock

import pytest
import requests

import extract


def fake_response(status_code=200, payload=None):
    """Fabrique une fausse réponse HTTP, sans appeler l'API."""
    response = MagicMock()
    response.status_code = status_code
    response.json.return_value = payload if payload is not None else []
    if status_code >= 400 and status_code != 429:
        response.raise_for_status.side_effect = requests.HTTPError(f"{status_code} error")
    return response


COINS = [
    {
        "id": "bitcoin", "symbol": "btc", "name": "Bitcoin",
        "current_price": 47000.0, "market_cap": 900_000_000_000,
        "total_volume": 30_000_000_000, "price_change_percentage_24h": 1.5,
    },
    {
        "id": "ethereum", "symbol": "eth", "name": "Ethereum",
        "current_price": 1450.0, "market_cap": 170_000_000_000,
        "total_volume": 10_000_000_000, "price_change_percentage_24h": -0.8,
    },
]


def test_fetch_prices_returns_one_row_per_coin(monkeypatch):
    monkeypatch.setattr(extract.requests, "get", lambda *a, **k: fake_response(200, COINS))

    rows = extract.fetch_prices()

    assert len(rows) == 2
    assert rows[0]["coin_id"] == "bitcoin"
    assert rows[0]["price_usd"] == 47000.0
    assert rows[1]["name"] == "Ethereum"


def test_fetch_prices_has_all_columns_of_raw_table(monkeypatch):
    monkeypatch.setattr(extract.requests, "get", lambda *a, **k: fake_response(200, COINS))

    row = extract.fetch_prices()[0]

    assert set(row) == {
        "coin_id", "symbol", "name", "price_usd", "market_cap",
        "volume_24h", "change_24h_pct", "extracted_at",
    }


def test_all_rows_share_the_same_utc_timestamp(monkeypatch):
    """Même extracted_at pour tout un appel : c'est ce qui rend le chargement idempotent."""
    monkeypatch.setattr(extract.requests, "get", lambda *a, **k: fake_response(200, COINS))

    rows = extract.fetch_prices()

    assert rows[0]["extracted_at"] == rows[1]["extracted_at"]
    assert rows[0]["extracted_at"].tzinfo is not None


def test_fetch_prices_retries_after_rate_limit(monkeypatch):
    responses = iter([fake_response(429), fake_response(200, COINS)])
    pauses = []
    monkeypatch.setattr(extract.requests, "get", lambda *a, **k: next(responses))
    monkeypatch.setattr(extract.time, "sleep", pauses.append)

    rows = extract.fetch_prices()

    assert len(rows) == 2
    assert pauses == [30]  # une seule pause, à la première tentative


def test_fetch_prices_gives_up_after_max_retries(monkeypatch):
    monkeypatch.setattr(extract.requests, "get", lambda *a, **k: fake_response(429))
    monkeypatch.setattr(extract.time, "sleep", lambda seconds: None)

    with pytest.raises(RuntimeError):
        extract.fetch_prices()


def test_fetch_prices_raises_on_server_error(monkeypatch):
    monkeypatch.setattr(extract.requests, "get", lambda *a, **k: fake_response(500))

    with pytest.raises(requests.HTTPError):
        extract.fetch_prices()