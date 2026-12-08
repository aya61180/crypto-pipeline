import os
from dotenv import load_dotenv

load_dotenv()

COINGECKO_URL = "https://api.coingecko.com/api/v3/coins/markets"
COINGECKO_API_KEY = os.getenv("COINGECKO_API_KEY", "")

VS_CURRENCY = "usd"
NB_COINS = 50          # on reste raisonnable pour l'API gratuite
MAX_RETRIES = 3
DB_CONFIG = {
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": int(os.getenv("POSTGRES_PORT", "5432")),
    "user": os.getenv("POSTGRES_USER"),
    "password": os.getenv("POSTGRES_PASSWORD"),
    "dbname": os.getenv("POSTGRES_DB"),
}

