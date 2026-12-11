FROM apache/airflow:2.9.3

USER airflow

# Bibliothèques utilisées par src/extract.py et src/load.py
RUN pip install --no-cache-dir requests python-dotenv

# dbt dans un environnement séparé, pour éviter les conflits avec Airflow
RUN python -m venv /home/airflow/dbt_venv \
    && /home/airflow/dbt_venv/bin/pip install --no-cache-dir dbt-postgres