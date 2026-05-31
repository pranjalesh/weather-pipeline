# weather-pipeline

## Project Overview

An end-to-end data engineering pipeline that fetches hourly weather data for
multiple cities from the Open Meteo API, loads it into PostgreSQL, orchestrates
execution with Apache Airflow, transforms and models data with dbt Core, and
validates data quality with Pandera — all running locally via Docker Compose.

---

## Architecture Diagram

```
Open Meteo API
      │
      ▼
 fetch_weather.py  ──► raw_weather (Postgres)
      │                       │
      │                       ▼
      │              validate.py (Pandera)
      │                       │
      │                       ▼
      │              dbt run / dbt test
      │                ├── stg_weather (view)
      │                └── daily_weather_summary (table)
      │
      └── All steps orchestrated by Airflow DAG (every 6 h)
```

---

## Tech Stack

- **Python 3.10+**
- **PostgreSQL 15** — raw data storage, dbt target
- **Apache Airflow 2.x** — pipeline orchestration (Docker)
- **SQLAlchemy 2.x** — DB connections and inserts
- **dbt Core + dbt-postgres** — SQL transformations and tests
- **Pandera** — runtime data quality validation
- **Pandas** — DataFrame operations in validation step
- **Requests** — HTTP calls to Open Meteo API
- **Pytest** — unit tests for transformation logic
- **Open Meteo API** — free, no authentication required

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone <repo-url>
cd weather-pipeline
```

### 2. Create your `.env` file

```bash
cp .env.example .env
```

Edit `.env` and set your values (defaults work for local dev):

```
POSTGRES_USER=airflow
POSTGRES_PASSWORD=airflow
POSTGRES_DB=weather_db
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
AIRFLOW_UID=50000
```

> On Linux, set `AIRFLOW_UID` to your actual UID: `echo $(id -u)`.

### 3. Start all services

```bash
docker compose up -d
```

This will:
- Start PostgreSQL 15 (port 5432) and auto-run `sql/create_tables.sql`
- Run `airflow db migrate` and create the admin user
- Start the Airflow webserver (port 8080) and scheduler

Wait ~60 seconds for init to complete, then open:
**http://localhost:8080** — login with `admin` / `admin`

### 4. Install dbt locally (for running dbt outside Airflow)

```bash
python -m venv .venv
source .venv/bin/activate
pip install dbt-core dbt-postgres
```

### 5. Install dbt packages

```bash
cd dbt_weather
dbt deps --profiles-dir .
cd ..
```

### 6. Install Python dependencies (for running tests locally)

```bash
pip install -r requirements.txt
```

---

## How to Run

### Manually trigger the DAG

In the Airflow UI (http://localhost:8080), find `weather_pipeline` and click
the **Trigger DAG** button. Or via CLI:

```bash
docker compose exec airflow-webserver airflow dags trigger weather_pipeline
```

### Run ingestion manually

```bash
# From project root with .env values exported
export $(cat .env | xargs)
python -m ingestion.fetch_weather
```

### Run dbt manually

```bash
cd dbt_weather
dbt run --profiles-dir .
dbt test --profiles-dir .
```

### Run unit tests

```bash
pytest tests/ -v
```

---

## Cities Configuration

All city definitions live in [`config/cities.py`](config/cities.py):

```python
CITIES = [
    {"name": "Montreal", "latitude": 45.5017, "longitude": -73.5673},
    {"name": "Toronto",  "latitude": 43.6510, "longitude": -79.3470},
    {"name": "New York", "latitude": 40.7128, "longitude": -74.0060},
]
```

To add a new city, append a dict to this list. **No other code changes needed.**

---

## Project Structure

```
weather-pipeline/
├── dags/
│   └── weather_dag.py          # Airflow DAG (ingest → validate → dbt)
├── ingestion/
│   └── fetch_weather.py        # Open Meteo API fetch + Postgres load
├── transformations/
│   └── transform.py            # Pure Python transformation functions
├── dbt_weather/
│   ├── models/
│   │   ├── staging/
│   │   │   └── stg_weather.sql
│   │   └── marts/
│   │       └── daily_weather_summary.sql
│   ├── models/schema.yml       # dbt column tests + source definition
│   ├── packages.yml            # dbt_utils dependency
│   ├── profiles.yml            # DB connection (reads from env vars)
│   └── dbt_project.yml
├── quality/
│   └── validate.py             # Pandera schema + validate_records()
├── sql/
│   └── create_tables.sql       # DDL auto-run by Postgres on first start
├── tests/
│   └── test_transform.py       # Pytest unit tests
├── config/
│   └── cities.py               # City list — only file to edit for new cities
├── docker-compose.yml
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```
