-- Raw weather staging table
CREATE TABLE IF NOT EXISTS raw_weather (
    id                    SERIAL PRIMARY KEY,
    city                  VARCHAR NOT NULL,
    latitude              FLOAT,
    longitude             FLOAT,
    timestamp             TIMESTAMP NOT NULL,
    temperature_2m        FLOAT,
    relative_humidity_2m  FLOAT,
    wind_speed_10m        FLOAT,
    precipitation         FLOAT,
    weather_code          INTEGER,
    ingested_at           TIMESTAMP DEFAULT NOW(),
    CONSTRAINT uq_city_timestamp UNIQUE (city, timestamp)
);

-- Pipeline audit table
CREATE TABLE IF NOT EXISTS pipeline_runs (
    id            SERIAL PRIMARY KEY,
    run_at        TIMESTAMP DEFAULT NOW(),
    city          VARCHAR NOT NULL,
    rows_fetched  INTEGER,
    status        VARCHAR NOT NULL,
    error_message TEXT
);
