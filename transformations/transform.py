"""Pure Python transformation functions for weather records.


Each function accepts a list of dicts and returns a cleaned list of dicts.
No database calls — suitable for unit testing without infrastructure.
"""

from __future__ import annotations

from datetime import datetime


def remove_duplicates(records: list[dict]) -> list[dict]:
    """Remove duplicate records based on (city, timestamp) key.

    The first occurrence of each unique (city, timestamp) pair is kept.

    Args:
        records: Raw list of weather record dicts.

    Returns:
        Deduplicated list of dicts.
    """
    seen = set()
    result = []
    for record in records:
        key = (record.get("city"), record.get("timestamp"))
        if key not in seen:
            seen.add(key)
            result.append(record)
    return result


def cast_types(records: list[dict]) -> list[dict]:
    """Cast fields to their expected types.

    - temperature_2m, relative_humidity_2m, wind_speed_10m, precipitation -> float
    - weather_code -> int
    - timestamp -> datetime (if currently a string)

    Args:
        records: List of weather record dicts.

    Returns:
        List of dicts with corrected types.
    """
    result = []
    for record in records:
        r = dict(record)
        for field in ("temperature_2m", "relative_humidity_2m", "wind_speed_10m", "precipitation"):
            if r.get(field) is not None:
                r[field] = float(r[field])
        if r.get("weather_code") is not None:
            r["weather_code"] = int(r["weather_code"])
        if isinstance(r.get("timestamp"), str):
            r["timestamp"] = datetime.fromisoformat(r["timestamp"])
        result.append(r)
    return result


def handle_nulls(records: list[dict]) -> list[dict]:
    """Handle null values in weather records.

    - Drop records where temperature_2m is null.
    - Drop records where timestamp is null.
    - Fill null precipitation with 0.0.
    - Fill null relative_humidity_2m with -1 (sentinel for unknown).

    Args:
        records: List of weather record dicts.

    Returns:
        Cleaned list of dicts.
    """
    result = []
    for record in records:
        if record.get("temperature_2m") is None:
            continue
        if record.get("timestamp") is None:
            continue
        r = dict(record)
        if r.get("precipitation") is None:
            r["precipitation"] = 0.0
        if r.get("relative_humidity_2m") is None:
            r["relative_humidity_2m"] = -1
        result.append(r)
    return result


def add_derived_fields(records: list[dict]) -> list[dict]:
    """Add a temperature_category derived field to each record.

    Categories:
        - "cold"  : temperature_2m < 0
        - "cool"  : 0 <= temperature_2m < 15
        - "warm"  : 15 <= temperature_2m < 25
        - "hot"   : temperature_2m >= 25

    Args:
        records: List of weather record dicts.

    Returns:
        List of dicts with temperature_category field added.
    """
    result = []
    for record in records:
        r = dict(record)
        temp = r.get("temperature_2m")
        if temp is None:
            r["temperature_category"] = None
        elif temp < 0:
            r["temperature_category"] = "cold"
        elif temp < 15:
            r["temperature_category"] = "cool"
        elif temp < 25:
            r["temperature_category"] = "warm"
        else:
            r["temperature_category"] = "hot"
        result.append(r)
    return result
