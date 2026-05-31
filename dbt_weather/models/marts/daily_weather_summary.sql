-- Mart model: daily aggregated weather summary per city.
-- Materialized as a table (see dbt_project.yml).

WITH base AS (
    SELECT
        city,
        DATE_TRUNC('day', timestamp) AS date,
        temperature_2m,
        relative_humidity_2m,
        wind_speed_10m,
        precipitation,
        weather_code
    FROM {{ ref('stg_weather') }}
),

-- Compute the dominant (mode) weather_code per city-day
weather_code_ranked AS (
    SELECT
        city,
        date,
        weather_code,
        COUNT(*) AS code_count,
        ROW_NUMBER() OVER (
            PARTITION BY city, date
            ORDER BY COUNT(*) DESC, weather_code ASC
        ) AS rn
    FROM base
    GROUP BY city, date, weather_code
)

SELECT
    b.city,
    b.date,
    AVG(b.temperature_2m)        AS avg_temperature,
    MAX(b.temperature_2m)        AS max_temperature,
    MIN(b.temperature_2m)        AS min_temperature,
    AVG(b.relative_humidity_2m)  AS avg_humidity,
    SUM(b.precipitation)         AS total_precipitation,
    AVG(b.wind_speed_10m)        AS avg_wind_speed,
    wcr.weather_code             AS dominant_weather_code
FROM base b
JOIN weather_code_ranked wcr
    ON  b.city = wcr.city
    AND b.date = wcr.date
    AND wcr.rn = 1
GROUP BY b.city, b.date, wcr.weather_code
