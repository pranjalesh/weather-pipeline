"""Data quality validation for raw weather records using Pandera."""

from __future__ import annotations

import logging

import pandas as pd
import pandera as pa
from pandera import Column, DataFrameSchema, Check

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

weather_schema = DataFrameSchema(
    columns={
        "city": Column(str, nullable=False),
        "timestamp": Column(pa.DateTime, nullable=False),
        "temperature_2m": Column(float, checks=[Check.in_range(-80, 60)], nullable=False),
        "relative_humidity_2m": Column(
            float,
            checks=[Check.in_range(0, 100)],
            nullable=True,
        ),
        "wind_speed_10m": Column(
            float,
            checks=[Check.greater_than_or_equal_to(0)],
            nullable=True,
        ),
        "precipitation": Column(
            float,
            checks=[Check.greater_than_or_equal_to(0)],
            nullable=True,
        ),
        "weather_code": Column(int, nullable=False),
    },
    coerce=True,
)


def validate_records(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validate a DataFrame of raw weather records against the Pandera schema.

    Rows that fail validation are separated out and logged. No exception is
    raised — callers receive both the valid and invalid subsets.

    Args:
        df: Pandas DataFrame with raw weather columns.

    Returns:
        Tuple of (valid_df, invalid_df).
    """
    try:
        validated_df = weather_schema.validate(df, lazy=True)
        logger.info("All %d rows passed validation.", len(validated_df))
        return validated_df, pd.DataFrame(columns=df.columns)
    except pa.errors.SchemaErrors as exc:
        failure_cases = exc.failure_cases
        logger.warning(
            "Validation found %d failure case(s):\n%s",
            len(failure_cases),
            failure_cases.to_string(),
        )
        # Identify the row indices that failed
        failed_indices = set(failure_cases["index"].dropna().astype(int).tolist())
        valid_df = df.drop(index=list(failed_indices)).reset_index(drop=True)
        invalid_df = df.loc[list(failed_indices)].reset_index(drop=True)
        logger.info(
            "Split result: %d valid rows, %d invalid rows.",
            len(valid_df),
            len(invalid_df),
        )
        return valid_df, invalid_df
