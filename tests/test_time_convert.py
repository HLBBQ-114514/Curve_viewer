from __future__ import annotations

from datetime import date

import pandas as pd

from curve_viewer.core.time_convert import (
    excel_serial_to_datetime,
    to_relative_hours,
    to_relative_seconds,
    try_parse_datetime_series,
)


def test_parse_datetime_strings() -> None:
    series = pd.Series(["2024-01-01 00:00:00", "2024/01/02 12:30:00", None, "not-a-date"])
    parsed = try_parse_datetime_series(series)

    assert parsed.iloc[0].year == 2024
    assert parsed.iloc[1].month == 1
    assert pd.isna(parsed.iloc[2])
    assert pd.isna(parsed.iloc[3])


def test_excel_serial_to_datetime() -> None:
    assert excel_serial_to_datetime(25569).date() == date(1970, 1, 1)
    assert excel_serial_to_datetime(45292).date() == date(2024, 1, 1)


def test_relative_seconds_and_hours() -> None:
    series = pd.Series(["2024-01-01 00:00:00", "2024-01-01 01:00:00", None])

    seconds = to_relative_seconds(series)
    hours = to_relative_hours(series)

    assert seconds.iloc[0] == 0
    assert seconds.iloc[1] == 3600
    assert hours.iloc[0] == 0
    assert hours.iloc[1] == 1
    assert pd.isna(seconds.iloc[2])
