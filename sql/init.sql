-- Exécuté une seule fois, au premier démarrage de PostgreSQL.

CREATE DATABASE airflow;
CREATE DATABASE metabase;

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;

CREATE TABLE IF NOT EXISTS raw.crypto_prices (
    coin_id        TEXT        NOT NULL,
    symbol         TEXT        NOT NULL,
    name           TEXT        NOT NULL,
    price_usd      NUMERIC,
    market_cap     NUMERIC,
    volume_24h     NUMERIC,
    change_24h_pct NUMERIC,
    extracted_at   TIMESTAMPTZ NOT NULL,
    raw_json       JSONB,
    PRIMARY KEY (coin_id, extracted_at)
);