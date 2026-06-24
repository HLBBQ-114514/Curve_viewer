from __future__ import annotations

from typing import Any

import pandas as pd

from curve_viewer.core.data_source import TableColumnInfo
from curve_viewer.core.time_convert import try_parse_datetime_series


NUMERIC_RATIO_THRESHOLD = 0.9
DATETIME_RATIO_THRESHOLD = 0.8


def _min_max(values: pd.Series) -> tuple[Any | None, Any | None]:
    non_null = values.dropna()
    if non_null.empty:
        return None, None
    try:
        return non_null.min(), non_null.max()
    except Exception:
        return None, None


def _text_min_max(values: pd.Series) -> tuple[str | None, str | None]:
    non_null = values.dropna()
    if non_null.empty:
        return None, None
    text_values = non_null.astype(str)
    return text_values.min(), text_values.max()


def _detect_single_column(name: str, series: pd.Series) -> TableColumnInfo:
    non_null_count = int(series.notna().sum())
    null_count = int(series.isna().sum())
    dtype = str(series.dtype)

    if non_null_count == 0:
        return TableColumnInfo(
            name=str(name),
            dtype=dtype,
            inferred_kind="unknown",
            non_null_count=non_null_count,
            null_count=null_count,
        )

    if pd.api.types.is_numeric_dtype(series):
        min_value, max_value = _min_max(series)
        return TableColumnInfo(str(name), dtype, "numeric", non_null_count, null_count, min_value, max_value)

    if pd.api.types.is_datetime64_any_dtype(series):
        parsed = pd.to_datetime(series, errors="coerce")
        min_value, max_value = _min_max(parsed)
        return TableColumnInfo(str(name), dtype, "datetime", non_null_count, null_count, min_value, max_value)

    non_null = series.dropna()
    numeric_values = pd.to_numeric(non_null, errors="coerce")
    numeric_ratio = float(numeric_values.notna().mean()) if len(non_null) else 0.0
    if numeric_ratio >= NUMERIC_RATIO_THRESHOLD:
        min_value, max_value = _min_max(numeric_values)
        return TableColumnInfo(str(name), dtype, "numeric", non_null_count, null_count, min_value, max_value)

    datetime_values = try_parse_datetime_series(non_null)
    datetime_ratio = float(datetime_values.notna().mean()) if len(non_null) else 0.0
    if datetime_ratio >= DATETIME_RATIO_THRESHOLD:
        min_value, max_value = _min_max(datetime_values)
        return TableColumnInfo(str(name), dtype, "datetime", non_null_count, null_count, min_value, max_value)

    min_value, max_value = _text_min_max(non_null)
    return TableColumnInfo(str(name), dtype, "text", non_null_count, null_count, min_value, max_value)


def detect_columns(df: pd.DataFrame) -> list[TableColumnInfo]:
    return [_detect_single_column(str(column), df[column]) for column in df.columns]
