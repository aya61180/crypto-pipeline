import psycopg2
from psycopg2.extras import execute_values

from config import DB_CONFIG

INSERT_SQL = """
    INSERT INTO raw.crypto_prices
        (coin_id, symbol, name, price_usd, market_cap,
         volume_24h, change_24h_pct, extracted_at)
    VALUES %s
    ON CONFLICT (coin_id, extracted_at) DO NOTHING
"""


def load_prices(rows):
    values = [
        (
            r["coin_id"], r["symbol"], r["name"], r["price_usd"],
            r["market_cap"], r["volume_24h"], r["change_24h_pct"],
            r["extracted_at"],
        )
        for r in rows
    ]

    conn = psycopg2.connect(**DB_CONFIG)
    try:
        with conn:
            with conn.cursor() as cur:
                execute_values(cur, INSERT_SQL, values)
                return cur.rowcount
    finally:
        conn.close()


if __name__ == "__main__":
    from extract import fetch_prices

    data = fetch_prices()
    inserted = load_prices(data)
    print(f"{inserted} lignes insérées sur {len(data)} récupérées")