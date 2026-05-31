"""Unit tests for transformations/transform.py."""

from datetime import datetime

import pytest

from transformations.transform import (
    add_derived_fields,
    cast_types,
    handle_nulls,
    remove_duplicates,
)

TS1 = datetime(2024, 1, 1, 12, 0, 0)
TS2 = datetime(2024, 1, 1, 13, 0, 0)


# ---------------------------------------------------------------------------
# remove_duplicates
# ---------------------------------------------------------------------------

def test_remove_duplicates_keeps_first_occurrence():
    records = [
        {"city": "Montreal", "timestamp": TS1, "temperature_2m": 5.0},
        {"city": "Montreal", "timestamp": TS1, "temperature_2m": 9.0},  # duplicate
        {"city": "Montreal", "timestamp": TS2, "temperature_2m": 6.0},
    ]
    result = remove_duplicates(records)
    assert len(result) == 2
    assert result[0]["temperature_2m"] == 5.0


def test_remove_duplicates_different_cities_not_deduped():
    records = [
        {"city": "Montreal", "timestamp": TS1, "temperature_2m": 5.0},
        {"city": "Toronto",  "timestamp": TS1, "temperature_2m": 3.0},
    ]
    result = remove_duplicates(records)
    assert len(result) == 2


def test_remove_duplicates_empty():
    assert remove_duplicates([]) == []


# ---------------------------------------------------------------------------
# cast_types
# ---------------------------------------------------------------------------

def test_cast_types_converts_strings_to_numeric():
    records = [
        {
            "city": "Toronto",
            "timestamp": "2024-01-01T12:00:00",
            "temperature_2m": "7.5",
            "relative_humidity_2m": "80",
            "wind_speed_10m": "12.3",
            "precipitation": "0.5",
            "weather_code": "3",
        }
    ]
    result = cast_types(records)
    r = result[0]
    assert isinstance(r["temperature_2m"], float)
    assert isinstance(r["relative_humidity_2m"], float)
    assert isinstance(r["wind_speed_10m"], float)
    assert isinstance(r["precipitation"], float)
    assert isinstance(r["weather_code"], int)
    assert isinstance(r["timestamp"], datetime)


def test_cast_types_none_fields_unchanged():
    records = [
        {
            "city": "New York",
            "timestamp": TS1,
            "temperature_2m": None,
            "relative_humidity_2m": None,
            "wind_speed_10m": None,
            "precipitation": None,
            "weather_code": None,
        }
    ]
    result = cast_types(records)
    r = result[0]
    assert r["temperature_2m"] is None
    assert r["weather_code"] is None


# ---------------------------------------------------------------------------
# handle_nulls
# ---------------------------------------------------------------------------

def test_handle_nulls_drops_null_temperature():
    records = [
        {"city": "Montreal", "timestamp": TS1, "temperature_2m": None, "precipitation": 0.0, "relative_humidity_2m": 70.0},
        {"city": "Montreal", "timestamp": TS2, "temperature_2m": 5.0,  "precipitation": 0.0, "relative_humidity_2m": 70.0},
    ]
    result = handle_nulls(records)
    assert len(result) == 1
    assert result[0]["temperature_2m"] == 5.0


def test_handle_nulls_fills_precipitation_with_zero():
    records = [
        {"city": "Toronto", "timestamp": TS1, "temperature_2m": 10.0, "precipitation": None, "relative_humidity_2m": 60.0},
    ]
    result = handle_nulls(records)
    assert result[0]["precipitation"] == 0.0


def test_handle_nulls_fills_humidity_with_sentinel():
    records = [
        {"city": "Toronto", "timestamp": TS1, "temperature_2m": 10.0, "precipitation": 0.0, "relative_humidity_2m": None},
    ]
    result = handle_nulls(records)
    assert result[0]["relative_humidity_2m"] == -1


def test_handle_nulls_drops_null_timestamp():
    records = [
        {"city": "Toronto", "timestamp": None, "temperature_2m": 10.0, "precipitation": 0.0, "relative_humidity_2m": 60.0},
    ]
    result = handle_nulls(records)
    assert result == []


# ---------------------------------------------------------------------------
# add_derived_fields
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "temp,expected_category",
    [
        (-10.0, "cold"),
        (-0.1, "cold"),
        (0.0,  "cool"),
        (14.9, "cool"),
        (15.0, "warm"),
        (24.9, "warm"),
        (25.0, "hot"),
        (40.0, "hot"),
    ],
)
def test_add_derived_fields_temperature_category(temp, expected_category):
    records = [{"city": "Montreal", "timestamp": TS1, "temperature_2m": temp}]
    result = add_derived_fields(records)
    assert result[0]["temperature_category"] == expected_category


def test_add_derived_fields_none_temperature_gives_none_category():
    records = [{"city": "Montreal", "timestamp": TS1, "temperature_2m": None}]
    result = add_derived_fields(records)
    assert result[0]["temperature_category"] is None
