"""Fetch hourly weather data from Open Meteo API and load into PostgreSQL."""

from __future__ import annotations

import logging
import os
from datetime import datetime

import requests
from sqlalchemy import create_engine, text

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

HOURLY_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "precipitation",
    "weathercode",
]


def _get_engine():
    """Build a SQLAlchemy engine from environment variables."""
    user = os.environ["POSTGRES_USER"]
    password = os.environ["POSTGRES_PASSWORD"]
    host = os.environ["POSTGRES_HOST"]
    port = os.environ.get("POSTGRES_PORT", "5432")
    db = os.environ["POSTGRES_DB"]
    return create_engine(f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}")


def fetch_city_weather(city: dict) -> list[dict]:
    """Fetch hourly weather records for a single city from Open Meteo.

    Args:
        city: Dict with keys name, latitude, longitude.

    Returns:
        List of dicts, one per hour, with all weather fields.
    """
    params = {
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "hourly": ",".join(HOURLY_VARIABLES),
        "past_days": 7,
        "timezone": "auto",
    }
    response = requests.get(OPEN_METEO_URL, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()

    hourly = data["hourly"]
    times = hourly["time"]
    records = []
    for i, ts_str in enumerate(times):
        records.append(
            {
                "city": city["name"],
                "latitude": city["latitude"],
                "longitude": city["longitude"],
                "timestamp": datetime.fromisoformat(ts_str),
                "temperature_2m": hourly["temperature_2m"][i],
                "relative_humidity_2m": hourly["relative_humidity_2m"][i],
                "wind_speed_10m": hourly["wind_speed_10m"][i],
                "precipitation": hourly["precipitation"][i],
                "weather_code": hourly["weathercode"][i],
            }
        )
    return records


def insert_records(engine, records: list[dict]) -> int:
    """Insert weather records using ON CONFLICT DO NOTHING.

    Args:
        engine: SQLAlchemy engine.
        records: List of weather record dicts.

    Returns:
        Number of rows actually inserted (not skipped).
    """
    if not records:
        return 0

    insert_sql = text(
        """
        INSERT INTO raw_weather
            (city, latitude, longitude, timestamp, temperature_2m,
             relative_humidity_2m, wind_speed_10m, precipitation, weather_code)
        VALUES
            (:city, :latitude, :longitude, :timestamp, :temperature_2m,
             :relative_humidity_2m, :wind_speed_10m, :precipitation, :weather_code)
        ON CONFLICT (city, timestamp) DO NOTHING
        """
    )

    inserted = 0
    with engine.begin() as conn:
        for record in records:
            result = conn.execute(insert_sql, record)
            inserted += result.rowcount

    logger.info(
        "Inserted %d rows, skipped %d duplicates (total fetched: %d)",
        inserted,
        len(records) - inserted,
        len(records),
    )
    return inserted


def log_pipeline_run(
    engine,
    city: str,
    rows_fetched: int,
    status: str,
    error_message: str = None,
) -> None:
    """Write an audit record to the pipeline_runs table.

    Args:
        engine: SQLAlchemy engine.
        city: City name.
        rows_fetched: Number of rows fetched from API.
        status: 'success' or 'failed'.
        error_message: Optional error detail.
    """
    sql = text(
        """
        INSERT INTO pipeline_runs (city, rows_fetched, status, error_message)
        VALUES (:city, :rows_fetched, :status, :error_message)
        """
    )
    with engine.begin() as conn:
        conn.execute(
            sql,
            {
                "city": city,
                "rows_fetched": rows_fetched,
                "status": status,
                "error_message": error_message,
            },
        )


def run_ingestion(cities: list[dict]) -> None:
    """Fetch and load weather data for all cities.

    Args:
        cities: List of city config dicts (name, latitude, longitude).
    """
    engine = _get_engine()

    for city in cities:
        city_name = city["name"]
        logger.info("Starting ingestion for %s", city_name)
        try:
            records = fetch_city_weather(city)
            inserted = insert_records(engine, records)
            log_pipeline_run(engine, city_name, len(records), "success")
            logger.info("Finished %s: %d rows fetched, %d inserted", city_name, len(records), inserted)
        except Exception as exc:
            logger.error("Failed ingestion for %s: %s", city_name, exc)
            log_pipeline_run(engine, city_name, 0, "failed", str(exc))


if __name__ == "__main__":
    from config.cities import CITIES

    run_ingestion(CITIES)
