# Crypto Pipeline

Pipeline de données automatisé : il récupère les prix des cryptomonnaies via l'API CoinGecko, les stocke dans PostgreSQL, les transforme avec dbt, puis les affiche dans un tableau de bord Metabase. L'orchestration est assurée par Apache Airflow et tout tourne dans Docker.

**Compétences démontrées** : ingestion d'API, orchestration, modélisation de données en couches, transformations SQL, tests de qualité, conteneurisation, documentation.

## Architecture

```
CoinGecko API → Python (extraction) → PostgreSQL (couche raw)
                      ↑                        ↓
                  Airflow (orchestration)   dbt (staging → marts)
                                               ↓
                                          Metabase (dashboard)
```

| Rôle | Outil |
|---|---|
| Source | API CoinGecko (gratuite) |
| Extraction et chargement | Python (`requests`, `psycopg2`) |
| Orchestration | Apache Airflow 2.9.3 |
| Stockage | PostgreSQL 16 |
| Transformation | dbt-postgres |
| Visualisation | Metabase |
| Tests | dbt tests, pytest |
| Conteneurisation | Docker et Docker Compose |

## Modèle de données

- **raw** : `raw.crypto_prices`, données brutes jamais modifiées (une ligne par crypto et par extraction, clé primaire `coin_id` + `extracted_at`).
- **staging** : `stg_crypto_prices`, nettoyage (renommage, typage, suppression des doublons, filtrage des prix nuls ou négatifs).
- **marts** :
  - `dim_coin` : une ligne par crypto ;
  - `fct_daily_prices` : prix d'ouverture, de clôture, plus haut, plus bas, volume moyen et capitalisation par jour et par crypto ;
  - `fct_daily_metrics` : variation journalière en %, moyennes mobiles sur 7 et 30 jours, volatilité sur 7 jours.

## Orchestration

Le DAG `crypto_pipeline` s'exécute toutes les heures :

1. `extract_prices` : appelle l'API CoinGecko (50 premières cryptos par capitalisation) ;
2. `load_to_postgres` : insère dans `raw.crypto_prices` ;
3. `dbt_run` : construit les modèles staging et marts ;
4. `dbt_test` : exécute les tests de qualité.

Bonnes pratiques appliquées : relances automatiques (2 essais, 5 minutes d'écart), idempotence (relancer le DAG ne crée pas de doublons, grâce à la clé unique et à `ON CONFLICT DO NOTHING`), gestion du rate limit de l'API, secrets dans des variables d'environnement.

![DAG Airflow](docs/airflow_dag.png)

## Tests de qualité

12 tests dbt, plus un contrôle de fraîcheur des données :

- `not_null` sur les clés, `unique` sur `dim_coin.coin_id` ;
- prix toujours supérieurs à 0 ;
- une seule ligne par crypto et par jour dans `fct_daily_prices` ;
- test personnalisé : aucune variation journalière supérieure à 90 %.

Le code Python est couvert par 11 tests unitaires (`pytest`), qui n'appellent ni l'API ni la base : ils vérifient les colonnes extraites, la relance après une limite de requêtes, l'idempotence de l'insertion et la fermeture de la connexion, y compris en cas d'erreur.

```bash
pip install pytest
python -m pytest -v
```

## Documentation dbt

La documentation se génère avec `dbt docs generate` puis `dbt docs serve --port 8081`, depuis le dossier `dbt_project`. Elle contient le graphe de dépendances :

![Graphe de dépendances dbt](docs/dbt_lineage.png)

## Tableau de bord

Metabase affiche le top 10 des gains et des pertes sur 24 h, ainsi que la comparaison du volume et de la capitalisation.

![Dashboard Metabase](docs/dashboard_v2.png)

## Installation

Prérequis : Docker Desktop (au moins 4 Go de mémoire alloués), Git.

```bash
git clone https://github.com/aya61180/crypto-pipeline.git
cd crypto-pipeline

# 1. Configurer les secrets
cp .env.example .env        # puis éditer .env et remplacer les mots de passe

# 2. Construire l'image Airflow (dbt y est installé dans un environnement séparé)
docker build -t crypto-airflow:1.0 ./airflow

# 3. Lancer PostgreSQL et Airflow
docker compose up -d postgres airflow-init airflow-webserver airflow-scheduler
```

- Airflow : http://localhost:8080 (identifiants `AIRFLOW_ADMIN_USER` et `AIRFLOW_ADMIN_PASSWORD` du fichier `.env`). Activer le DAG `crypto_pipeline`, puis le déclencher une première fois.
- Metabase : http://localhost:3000. Ajouter une base PostgreSQL avec l'hôte `postgres`, le port `5432`, et la base, l'utilisateur et le mot de passe du fichier `.env`.

> Sur une machine avec peu de mémoire (8 Go), évitez de lancer Airflow et Metabase en même temps : arrêtez Airflow avec `docker compose stop airflow-webserver airflow-scheduler` avant de démarrer Metabase avec `docker compose start metabase`.

### Lancer les étapes à la main (sans Airflow)

```bash
python src/load.py                              # extraction + chargement
cd dbt_project
dbt run --profiles-dir .
dbt test --profiles-dir .
```

## Structure du dépôt

```
crypto-pipeline/
├── docker-compose.yml
├── .env.example
├── airflow/
│   ├── Dockerfile
│   └── dags/crypto_pipeline_dag.py
├── src/
│   ├── extract.py        # appel API
│   ├── load.py           # insertion dans Postgres
│   └── config.py
├── dbt_project/
│   ├── models/staging/
│   ├── models/marts/
│   ├── macros/
│   └── tests/
├── sql/init.sql          # schémas et table raw
├── tests/                # tests unitaires Python (pytest)
└── docs/                 # captures d'écran
```

## Choix techniques et difficultés rencontrées

- **Un test dbt a révélé un trou dans les données.** Le test « variation journalière inférieure à 90 % » a échoué sur une crypto (+97 %). Cause : le pipeline n'avait pas tourné pendant deux jours, et le modèle comparait un jour à celui d'avant *disponible*, soit trois jours plus tôt. Correction : la variation n'est calculée que si le jour précédent est bien la veille.
- **dbt dans un environnement séparé.** Airflow et dbt imposent des versions différentes de certaines bibliothèques. Dans l'image Docker, dbt est installé dans son propre environnement virtuel et appelé depuis le DAG.
- **Mémoire limitée.** Sur une machine de 8 Go, Docker est limité à 5 Go ; Airflow et Metabase ne tournent donc pas simultanément.
- **Idempotence.** La clé primaire `(coin_id, extracted_at)` et `ON CONFLICT DO NOTHING` permettent de relancer un chargement sans créer de doublons.
- **Noms de schémas.** Une macro `generate_schema_name` évite que dbt préfixe les schémas (`public_staging`) et conserve les noms `staging` et `marts`.
- **Secrets.** Les mots de passe sont dans un fichier `.env` non versionné. PostgreSQL conserve le mot de passe défini à la création de la base : le modifier dans `.env` ne suffit pas ensuite.

## Pistes d'amélioration

- Courbes de prix, moyennes mobiles et volatilité dans Metabase, une fois un historique continu accumulé.
- Intégration continue avec GitHub Actions (lancer `pytest` à chaque push).
- Construction automatique de l'image Airflow avec `docker compose up` (directive `build:`).
- Ajout d'une source d'actions (Yahoo Finance), alertes en cas de forte variation, migration vers BigQuery.
