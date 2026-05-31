-- Staging model: clean and standardize raw_weather records.
-- Materialized as a view (see dbt_project.yml).

SELECT
    id,
    city,
    latitude,
    longitude,
    CAST(timestamp AS TIMESTAMP) AS timestamp,
    temperature_2m,
    relative_humidity_2m,
    wind_speed_10m,
    precipitation,
    weather_code,   -- already renamed from weathercode at ingestion time
    ingested_at
FROM {{ source('weather', 'raw_weather') }}
WHERE temperature_2m IS NOT NULL
