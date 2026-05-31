"""Airflow DAG for the weather pipeline.

Runs every 6 hours: ingest → validate → dbt run + test.
"""

import sys
import os
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator

# Ensure project modules are importable inside Airflow workers
sys.path.insert(0, "/opt/airflow")

from config.cities import CITIES


def _ingest(**context):
    """Task: fetch weather data for all cities and load into Postgres."""
    from ingestion.fetch_weather import run_ingestion

    run_ingestion(CITIES)


def _validate(**context):
    """Task: pull recent records from Postgres and run Pandera validation."""
    import os
    import pandas as pd
    from sqlalchemy import create_engine
    from quality.validate import validate_records

    user = os.environ["POSTGRES_USER"]
    password = os.environ["POSTGRES_PASSWORD"]
    host = os.environ["POSTGRES_HOST"]
    port = os.environ.get("POSTGRES_PORT", "5432")
    db = os.environ["POSTGRES_DB"]

    engine = create_engine(f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}")
    df = pd.read_sql("SELECT * FROM raw_weather ORDER BY ingested_at DESC LIMIT 10000", engine)

    if df.empty:
        return

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["weather_code"] = df["weather_code"].astype("Int64")

    valid_df, invalid_df = validate_records(
        df[["city", "timestamp", "temperature_2m", "relative_humidity_2m",
            "wind_speed_10m", "precipitation", "weather_code"]]
    )


default_args = {
    "owner": "airflow",
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="weather_pipeline",
    default_args=default_args,
    description="Fetch, validate, and transform hourly weather data",
    schedule_interval="0 */6 * * *",
    start_date=datetime.utcnow() - timedelta(days=1),
    catchup=False,
    tags=["weather"],
) as dag:

    ingest_weather = PythonOperator(
        task_id="ingest_weather",
        python_callable=_ingest,
    )

    validate_data = PythonOperator(
        task_id="validate_data",
        python_callable=_validate,
    )

    run_dbt = BashOperator(
        task_id="run_dbt",
        bash_command=(
            "cd /opt/airflow/dbt_weather && "
            "~/.local/bin/dbt deps --profiles-dir /opt/airflow/dbt_weather && "
            "~/.local/bin/dbt run --profiles-dir /opt/airflow/dbt_weather && "
            "~/.local/bin/dbt test --profiles-dir /opt/airflow/dbt_weather"
        ),
    )

    ingest_weather >> validate_data >> run_dbt
