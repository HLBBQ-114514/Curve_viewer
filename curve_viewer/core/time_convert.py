from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd

from curve_viewer.core.plot_enums import (
    X_AXIS_MODE_ABSOLUTE_DATETIME,
    X_AXIS_MODE_RAW,
    X_AXIS_MODE_RELATIVE_DAYS,
    X_AXIS_MODE_RELATIVE_HOURS,
    X_AXIS_MODE_RELATIVE_MINUTES,
    X_AXIS_MODE_RELATIVE_SECONDS,
    normalize_x_axis_mode,
)

EXCEL_DATE_ORIGIN = "1899-12-30"


def _parse_numeric_datetime(numeric: pd.Series) -> pd.Series:
    result = pd.Series(pd.NaT, index=numeric.index, dtype="datetime64[ns]", name=numeric.name)
    finite = numeric.replace([np.inf, -np.inf], np.nan).dropna()
    if finite.empty:
        return result

    magnitude = float(finite.abs().median())
    if magnitude >= 1e17:
        parsed = pd.to_datetime(numeric, unit="ns", errors="coerce")
    elif magnitude >= 1e14:
        parsed = pd.to_datetime(numeric, unit="us", errors="coerce")
    elif magnitude >= 1e11:
        parsed = pd.to_datetime(numeric, unit="ms", errors="coerce")
    elif magnitude >= 1e8:
        parsed = pd.to_datetime(numeric, unit="s", errors="coerce")
    elif finite.between(1, 1000000).mean() >= 0.8:
        parsed = pd.to_datetime(numeric, unit="D", origin=EXCEL_DATE_ORIGIN, errors="coerce")
    else:
        return result

    return pd.Series(parsed, index=numeric.index, name=numeric.name)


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
        return _parse_numeric_datetime(numeric)

    parsed = _to_datetime_mixed(values)

    numeric_dates = _parse_numeric_datetime(numeric)
    fill_mask = parsed.isna() & numeric_dates.notna()
    if fill_mask.any():
        parsed.loc[fill_mask] = numeric_dates.loc[fill_mask]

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


def datetime_series_to_epoch_seconds(series: pd.Series) -> pd.Series:
    parsed = try_parse_datetime_series(series)
    result = pd.Series(np.nan, index=parsed.index, dtype=float, name=parsed.name)
    valid_mask = parsed.notna()
    if not valid_mask.any():
        return result
    nanoseconds = parsed.loc[valid_mask].astype("datetime64[ns]").astype("int64").astype(float)
    result.loc[valid_mask] = nanoseconds / 1_000_000_000.0
    return result


def datetime_series_to_relative_seconds(series: pd.Series) -> pd.Series:
    return to_relative_seconds(series)


def _raw_numeric_values(series: pd.Series) -> np.ndarray:
    values = pd.Series(series, copy=False)
    if pd.api.types.is_datetime64_any_dtype(values):
        epoch_seconds = datetime_series_to_epoch_seconds(values)
        return np.asarray(epoch_seconds.values, dtype=float)
    numeric = pd.to_numeric(values, errors="coerce")
    return np.asarray(numeric.values, dtype=float)


def _raw_values_for_plot(series: pd.Series, metadata: dict) -> np.ndarray:
    values = pd.Series(series, copy=False)
    if pd.api.types.is_datetime64_any_dtype(values):
        metadata["is_datetime"] = True
        metadata["axis_display_mode"] = X_AXIS_MODE_ABSOLUTE_DATETIME
        metadata["unit"] = "datetime"
        parsed = try_parse_datetime_series(values)
        metadata["datetime_origin"] = _datetime_origin_iso(parsed)
        return np.asarray(datetime_series_to_epoch_seconds(values).values, dtype=float)

    numeric = pd.to_numeric(values, errors="coerce")
    if not numeric.notna().any():
        parsed = try_parse_datetime_series(values)
        if parsed.notna().any():
            metadata["is_datetime"] = True
            metadata["axis_display_mode"] = X_AXIS_MODE_ABSOLUTE_DATETIME
            metadata["unit"] = "datetime"
            metadata["datetime_origin"] = _datetime_origin_iso(parsed)
            return np.asarray(datetime_series_to_epoch_seconds(values).values, dtype=float)

    return np.asarray(numeric.values, dtype=float)


def _datetime_origin_iso(parsed: pd.Series) -> str:
    valid = parsed.dropna()
    if valid.empty:
        return ""
    return valid.iloc[0].isoformat()


def convert_x_series_for_plot(series: pd.Series, x_axis_mode: str) -> tuple[np.ndarray, dict]:
    mode = normalize_x_axis_mode(x_axis_mode)
    metadata = {
        "is_datetime": False,
        "x_axis_mode": mode,
        "axis_label": str(series.name or "X"),
        "unit": "",
        "datetime_origin": "",
        "warning": "",
    }

    if mode == X_AXIS_MODE_RAW:
        return _raw_values_for_plot(series, metadata), metadata

    parsed = try_parse_datetime_series(series)
    valid_mask = parsed.notna()
    if not valid_mask.any():
        metadata["x_axis_mode"] = X_AXIS_MODE_RAW
        metadata["warning"] = "X axis datetime parse failed; using raw numeric values."
        return _raw_numeric_values(series), metadata

    metadata["is_datetime"] = True
    metadata["datetime_origin"] = _datetime_origin_iso(parsed)

    if mode == X_AXIS_MODE_ABSOLUTE_DATETIME:
        metadata["axis_label"] = str(series.name or "Time")
        metadata["unit"] = "datetime"
        return np.asarray(datetime_series_to_epoch_seconds(series).values, dtype=float), metadata

    relative_seconds = to_relative_seconds(parsed)
    if mode == X_AXIS_MODE_RELATIVE_MINUTES:
        metadata["axis_label"] = "Time / min"
        metadata["unit"] = "min"
        return np.asarray((relative_seconds / 60.0).values, dtype=float), metadata
    if mode == X_AXIS_MODE_RELATIVE_HOURS:
        metadata["axis_label"] = "Time / h"
        metadata["unit"] = "h"
        return np.asarray((relative_seconds / 3600.0).values, dtype=float), metadata
    if mode == X_AXIS_MODE_RELATIVE_DAYS:
        metadata["axis_label"] = "Time / day"
        metadata["unit"] = "day"
        return np.asarray((relative_seconds / 86400.0).values, dtype=float), metadata

    metadata["axis_label"] = "Time / s"
    metadata["unit"] = "s"
    return np.asarray(relative_seconds.values, dtype=float), metadata
