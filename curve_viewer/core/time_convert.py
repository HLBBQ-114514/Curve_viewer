from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd

EXCEL_DATE_ORIGIN = "1899-12-30"


def _to_datetime_mixed(values: pd.Series) -> pd.Series:
    try:
        parsed = pd.to_datetime(values, errors="coerce", format="mixed")
    except (TypeError, ValueError):
        parsed = pd.to_datetime(values, errors="coerce")
    else:
        parsed_series = pd.Series(parsed, index=values.index, name=values.name)
        if values.notna().any() and not parsed_series.notna().any():
            fallback = pd.to_datetime(values, errors="coerce")
            fallback_series = pd.Series(fallback, index=values.index, name=values.name)
            if fallback_series.notna().any():
                parsed = fallback
    return pd.Series(parsed, index=values.index, name=values.name)


def try_parse_datetime_series(series: pd.Series) -> pd.Series:
    """Parse datetimes, common datetime strings, and Excel serial dates."""
    values = pd.Series(series, copy=False)

    if pd.api.types.is_datetime64_any_dtype(values):
        return pd.Series(pd.to_datetime(values, errors="coerce"), index=values.index, name=values.name)

    numeric = pd.to_numeric(values, errors="coerce")
    if pd.api.types.is_numeric_dtype(values):
        parsed_numeric = pd.to_datetime(numeric, unit="D", origin=EXCEL_DATE_ORIGIN, errors="coerce")
        return pd.Series(parsed_numeric, index=values.index, name=values.name)

    parsed = _to_datetime_mixed(values)

    plausible_serial = numeric.notna() & numeric.between(1, 1000000)
    if plausible_serial.any():
        serial_dates = pd.Series(pd.NaT, index=values.index, dtype="datetime64[ns]")
        serial_dates.loc[plausible_serial] = pd.to_datetime(
            numeric.loc[plausible_serial],
            unit="D",
            origin=EXCEL_DATE_ORIGIN,
            errors="coerce",
        )
        fill_mask = parsed.isna() & serial_dates.notna()
        parsed.loc[fill_mask] = serial_dates.loc[fill_mask]

    return pd.Series(parsed, index=values.index, name=values.name)


def excel_serial_to_datetime(value: float) -> datetime:
    if value is None or pd.isna(value):
        raise ValueError("Excel serial date value cannot be null.")
    timestamp = pd.Timestamp(EXCEL_DATE_ORIGIN) + pd.to_timedelta(float(value), unit="D")
    return timestamp.to_pydatetime()


def to_relative_seconds(datetime_series: pd.Series) -> pd.Series:
    parsed = try_parse_datetime_series(datetime_series)
    result = pd.Series(np.nan, index=parsed.index, dtype=float, name=parsed.name)
    valid_mask = parsed.notna()
    if not valid_mask.any():
        return result

    start = parsed.loc[valid_mask].iloc[0]
    result.loc[valid_mask] = (parsed.loc[valid_mask] - start).dt.total_seconds()
    return result


def to_relative_hours(datetime_series: pd.Series) -> pd.Series:
    return to_relative_seconds(datetime_series) / 3600.0
