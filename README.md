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

## Pipeline in Action

### Airflow DAG — all 3 tasks succeeding
![Airflow DAG Graph](docs/screenshots/06_airflow_dag.png)

### Daily Average Temperature by City
![Average Temperature](docs/screenshots/01_avg_temperature.png)

### Hourly Temperature — All Cities (Metabase)
![Metabase Temperature Line Chart](docs/screenshots/05_metabase_temperature_all_cities.png)

### Temperature Range (min / avg / max) per City
![Temperature Range](docs/screenshots/03_temperature_range.png)

### Total Daily Precipitation by City
![Precipitation](docs/screenshots/02_precipitation.png)

### Average Humidity by City
![Humidity](docs/screenshots/04_avg_humidity.png)

### Raw Weather Table in Adminer (1,680 rows)
![Adminer raw_weather](docs/screenshots/07_adminer_raw_weather.png)

### Daily Weather Summary Table (dbt mart)
![Adminer daily_weather_summary](docs/screenshots/08_adminer_daily_summary.png)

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
- **Metabase** — dashboards and charts
- **Adminer** — database browser

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/pranjalesh/weather-pipeline.git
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
- Start Metabase (port 3001) and Adminer (port 8082)

Wait ~60 seconds for init to complete.

### 4. Install dbt packages (one-time)

```bash
cd dbt_weather
dbt deps --profiles-dir .
cd ..
```

### 5. Install Python dependencies (for running tests locally)

```bash
pip install -r requirements.txt
```

---

## How to Run

### Trigger the DAG manually

In the Airflow UI, find `weather_pipeline` and click **Trigger DAG**, or via CLI:

```bash
docker compose exec airflow-webserver airflow dags trigger weather_pipeline
```

### Run ingestion manually

```bash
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

### Regenerate data charts

```bash
python3 docs/generate_screenshots.py
```

---

## Service URLs

| Tool | URL | Login |
|---|---|---|
| Airflow | http://localhost:8080 | admin / admin |
| Metabase | http://localhost:3001 | set on first visit |
| Adminer | http://localhost:8082 | server: `postgres`, user: `airflow`, pass: `airflow`, db: `weather_db` |

---

## Cities Configuration

All city definitions live in [`config/cities.py`](config/cities.py):

```python
CITIES = [
    {"name": "Montreal",  "latitude": 45.5017, "longitude": -73.5673},
    {"name": "Toronto",   "latitude": 43.6510, "longitude": -79.3470},
    {"name": "New York",  "latitude": 40.7128, "longitude": -74.0060},
    {"name": "Vancouver", "latitude": 49.2827, "longitude": -123.1207},
    {"name": "Chicago",   "latitude": 41.8781, "longitude": -87.6298},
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
├── docs/
│   ├── screenshots/            # Chart PNGs for README
│   └── generate_screenshots.py # Script to regenerate charts from live data
├── docker-compose.yml
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```
