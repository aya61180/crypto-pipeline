import time
from datetime import datetime, timezone

import requests

from config import (
    COINGECKO_URL,
    COINGECKO_API_KEY,
    VS_CURRENCY,
    NB_COINS,
    MAX_RETRIES,
)


def fetch_prices():
    """Appelle l'API CoinGecko et retourne une liste de dictionnaires."""
    params = {
        "vs_currency": VS_CURRENCY,
        "order": "market_cap_desc",
        "per_page": NB_COINS,
        "page": 1,
    }
    headers = {}
    if COINGECKO_API_KEY:
        headers["x-cg-demo-api-key"] = COINGECKO_API_KEY

    for attempt in range(1, MAX_RETRIES + 1):
        response = requests.get(COINGECKO_URL, params=params, headers=headers, timeout=30)

        if response.status_code == 429:  # trop de requêtes
            wait = 30 * attempt
            print(f"Rate limit atteint, pause de {wait}s (essai {attempt}/{MAX_RETRIES})")
            time.sleep(wait)
            continue

        response.raise_for_status()
        break
    else:
        raise RuntimeError("API CoinGecko inaccessible après plusieurs essais")

    extracted_at = datetime.now(timezone.utc)
    rows = []
    for coin in response.json():
        rows.append({
            "coin_id": coin["id"],
            "symbol": coin["symbol"],
            "name": coin["name"],
            "price_usd": coin["current_price"],
            "market_cap": coin["market_cap"],
            "volume_24h": coin["total_volume"],
            "change_24h_pct": coin["price_change_percentage_24h"],
            "extracted_at": extracted_at,
        })
    return rows


if __name__ == "__main__":
    data = fetch_prices()
    print(f"{len(data)} cryptos récupérées")
    for row in data[:5]:
        print(row)