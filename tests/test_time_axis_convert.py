from __future__ import annotations

import numpy as np
import pandas as pd

from curve_viewer.core.plot_enums import (
    X_AXIS_MODE_ABSOLUTE_DATETIME,
    X_AXIS_MODE_RAW,
    X_AXIS_MODE_RELATIVE_DAYS,
    X_AXIS_MODE_RELATIVE_HOURS,
    X_AXIS_MODE_RELATIVE_MINUTES,
    X_AXIS_MODE_RELATIVE_SECONDS,
)
from curve_viewer.core.time_convert import (
    convert_x_series_for_plot,
    datetime_series_to_epoch_seconds,
    try_parse_datetime_series,
)


def _epoch_seconds(value: str) -> float:
    return pd.Timestamp(value).value / 1_000_000_000.0


def test_datetime_strings_convert_to_epoch_seconds() -> None:
    series = pd.Series(["2024-09-04 11:30:48", "2024/09/04 11:31:48"], name="time")

    x_values, metadata = convert_x_series_for_plot(series, X_AXIS_MODE_ABSOLUTE_DATETIME)

    assert metadata["is_datetime"] is True
    assert metadata["x_axis_mode"] == X_AXIS_MODE_ABSOLUTE_DATETIME
    assert np.isclose(x_values[0], _epoch_seconds("2024-09-04 11:30:48"))
    assert x_values[0] < 1e11


def test_datetime64_does_not_use_nanosecond_integer_axis() -> None:
    series = pd.Series(pd.to_datetime(["2024-01-01", "2024-01-02"]), name="time")

    seconds = datetime_series_to_epoch_seconds(series)
    x_values, metadata = convert_x_series_for_plot(series, X_AXIS_MODE_ABSOLUTE_DATETIME)

    assert metadata["is_datetime"] is True
    assert seconds.iloc[0] == x_values[0]
    assert np.nanmax(x_values) < 1e11


def test_excel_serial_dates_convert_to_datetime_axis() -> None:
    series = pd.Series([45292, 45293], name="excel_time")
    parsed = try_parse_datetime_series(series)

    x_values, metadata = convert_x_series_for_plot(series, X_AXIS_MODE_ABSOLUTE_DATETIME)

    assert parsed.iloc[0].date().isoformat() == "2024-01-01"
    assert metadata["is_datetime"] is True
    assert np.isclose(x_values[0], _epoch_seconds("2024-01-01"))


def test_epoch_millisecond_microsecond_and_nanosecond_values_are_detected() -> None:
    base = pd.Timestamp("2024-01-01")
    expected = _epoch_seconds("2024-01-01")
    values = [
        int(base.value / 1_000_000),
        int(base.value / 1_000),
        int(base.value),
    ]

    for value in values:
        x_values, metadata = convert_x_series_for_plot(pd.Series([value]), X_AXIS_MODE_ABSOLUTE_DATETIME)
        assert metadata["is_datetime"] is True
        assert np.isclose(x_values[0], expected)
        assert x_values[0] < 1e11


def test_relative_time_units_start_at_zero() -> None:
    series = pd.Series(["2024-01-01 00:00:00", "2024-01-02 12:00:00"], name="time")

    seconds, seconds_meta = convert_x_series_for_plot(series, X_AXIS_MODE_RELATIVE_SECONDS)
    minutes, minutes_meta = convert_x_series_for_plot(series, X_AXIS_MODE_RELATIVE_MINUTES)
    hours, hours_meta = convert_x_series_for_plot(series, X_AXIS_MODE_RELATIVE_HOURS)
    days, days_meta = convert_x_series_for_plot(series, X_AXIS_MODE_RELATIVE_DAYS)

    assert seconds[0] == 0
    assert seconds[1] == 129600
    assert minutes[1] == 2160
    assert hours[1] == 36
    assert days[1] == 1.5
    assert seconds_meta["unit"] == "s"
    assert minutes_meta["unit"] == "min"
    assert hours_meta["unit"] == "h"
    assert days_meta["unit"] == "day"


def test_non_datetime_values_fall_back_without_crashing() -> None:
    series = pd.Series(["a", "b"], name="bad_time")

    x_values, metadata = convert_x_series_for_plot(series, X_AXIS_MODE_RELATIVE_HOURS)

    assert metadata["x_axis_mode"] == X_AXIS_MODE_RAW
    assert metadata["warning"]
    assert np.isnan(x_values).all()


def test_raw_numeric_mode_keeps_numeric_values() -> None:
    series = pd.Series([1.0, 2.5, 4.0], name="x")

    x_values, metadata = convert_x_series_for_plot(series, X_AXIS_MODE_RAW)

    assert metadata["x_axis_mode"] == X_AXIS_MODE_RAW
    assert x_values.tolist() == [1.0, 2.5, 4.0]


def test_raw_datetime_mode_marks_axis_for_datetime_display() -> None:
    series = pd.Series(pd.to_datetime(["2026-03-11 19:00:38", "2026-03-11 19:01:38"]), name="time")

    x_values, metadata = convert_x_series_for_plot(series, X_AXIS_MODE_RAW)

    assert metadata["x_axis_mode"] == X_AXIS_MODE_RAW
    assert metadata["axis_display_mode"] == X_AXIS_MODE_ABSOLUTE_DATETIME
    assert metadata["is_datetime"] is True
    assert np.isclose(x_values[0], _epoch_seconds("2026-03-11 19:00:38"))
    assert np.nanmax(x_values) < 1e11
