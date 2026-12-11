from datetime import datetime, timedelta

from airflow.decorators import dag, task
from airflow.operators.bash import BashOperator

# dbt est installé dans un environnement séparé (voir airflow/Dockerfile)
DBT = "/home/airflow/dbt_venv/bin/dbt"
DBT_ARGS = "--project-dir /opt/airflow/dbt_project --profiles-dir /opt/airflow/dbt_project"

default_args = {
    "owner": "crypto",
    "retries": 2,                         # relance automatique en cas d'échec
    "retry_delay": timedelta(minutes=5),  # pause avant chaque nouvel essai
}


@dag(
    dag_id="crypto_pipeline",
    description="CoinGecko -> PostgreSQL (raw) -> dbt run -> dbt test",
    schedule="@hourly",
    start_date=datetime(2026, 12, 1),
    catchup=False,        # ne rattrape pas les heures passées
    max_active_runs=1,    # une seule exécution à la fois
    default_args=default_args,
    tags=["crypto"],
)
def crypto_pipeline():

    @task
    def extract_prices():
        """Appelle l'API CoinGecko (la gestion du rate limit est dans extract.py)."""
        from extract import fetch_prices

        rows = fetch_prices()
        for row in rows:
            row["extracted_at"] = row["extracted_at"].isoformat()  # sérialisable
        return rows

    @task
    def load_to_postgres(rows):
        """Insère dans raw.crypto_prices. Idempotent grâce au ON CONFLICT."""
        from load import load_prices

        for row in rows:
            row["extracted_at"] = datetime.fromisoformat(row["extracted_at"])
        inserted = load_prices(rows)
        print(f"{inserted} lignes insérées sur {len(rows)} récupérées")
        return inserted

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"{DBT} run {DBT_ARGS}",
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"{DBT} test {DBT_ARGS}",
    )

    load_to_postgres(extract_prices()) >> dbt_run >> dbt_test


crypto_pipeline()