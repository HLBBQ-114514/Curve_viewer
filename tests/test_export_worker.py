from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from curve_viewer.core.plot_enums import (
    X_AXIS_MODE_ABSOLUTE_DATETIME,
    X_AXIS_MODE_RAW,
    X_AXIS_MODE_RELATIVE_HOURS,
)
from curve_viewer.ui.export_worker import (
    EXCEL_MAX_ROWS,
    ExportRequest,
    ExportWorker,
    build_export_dataframe,
    ensure_excel_row_limit,
    sanitize_excel_sheet_name,
)


def _dataframe(point_count: int = 10) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "time": pd.date_range("2024-01-01 00:00:00", periods=point_count, freq="h"),
            "x": range(point_count),
            "y": [float(i) for i in range(point_count)],
            "z": [float(i * 10) for i in range(point_count)],
        }
    )


def _request(
    dataframe: pd.DataFrame,
    x_axis_mode: str = X_AXIS_MODE_RAW,
    x_column: str = "x",
    x_range_filter: tuple[float, float] | None = None,
    y_columns: list[str] | None = None,
    file_path: str = "out.csv",
    file_type: str = "csv",
) -> ExportRequest:
    return ExportRequest(
        file_path=file_path,
        file_type=file_type,
        source_id="source-1",
        file_name="sample.csv",
        dataframe=dataframe,
        x_column=x_column,
        y_columns=y_columns or ["y"],
        x_axis_mode=x_axis_mode,
        x_range_filter=x_range_filter,
    )


def test_export_request_can_be_created() -> None:
    request = _request(_dataframe())

    assert request.source_id == "source-1"
    assert request.file_type == "csv"
    assert request.csv_encoding == "utf-8-sig"


def test_build_export_dataframe_filters_raw_range_without_mutating_dataframe() -> None:
    dataframe = _dataframe()
    original = dataframe.copy(deep=True)
    request = _request(dataframe, x_range_filter=(2.0, 5.0), y_columns=["y", "z", "y"])

    exported = build_export_dataframe(request)

    assert exported.columns.tolist() == ["x", "_plot_x", "y", "z"]
    assert exported["x"].tolist() == [2, 3, 4, 5]
    assert exported["_plot_x"].tolist() == [2.0, 3.0, 4.0, 5.0]
    pd.testing.assert_frame_equal(dataframe, original)


def test_build_export_dataframe_filters_relative_hours_range() -> None:
    dataframe = _dataframe()
    request = _request(
        dataframe,
        x_axis_mode=X_AXIS_MODE_RELATIVE_HOURS,
        x_column="time",
        x_range_filter=(2.0, 4.0),
    )

    exported = build_export_dataframe(request)

    assert exported["time"].tolist() == list(pd.date_range("2024-01-01 02:00:00", periods=3, freq="h"))
    assert exported["_plot_x"].tolist() == [2.0, 3.0, 4.0]


def test_build_export_dataframe_filters_absolute_datetime_epoch_range() -> None:
    dataframe = _dataframe()
    start = pd.Timestamp("2024-01-01 02:00:00").value / 1_000_000_000.0
    end = pd.Timestamp("2024-01-01 04:00:00").value / 1_000_000_000.0
    request = _request(
        dataframe,
        x_axis_mode=X_AXIS_MODE_ABSOLUTE_DATETIME,
        x_column="time",
        x_range_filter=(start, end),
    )

    exported = build_export_dataframe(request)

    assert exported["y"].tolist() == [2.0, 3.0, 4.0]
    assert exported["_plot_x"].tolist() == [
        "2024-01-01 02:00:00",
        "2024-01-01 03:00:00",
        "2024-01-01 04:00:00",
    ]


def test_build_export_dataframe_uses_original_dataframe_not_downsampled_points() -> None:
    dataframe = _dataframe(20)
    request = _request(dataframe, x_range_filter=(0.0, 19.0))

    exported = build_export_dataframe(request)

    assert len(exported) == 20
    assert exported["y"].tolist() == [float(i) for i in range(20)]


def test_csv_export_uses_utf8_sig(tmp_path: Path) -> None:
    csv_path = tmp_path / "export.csv"
    dataframe = pd.DataFrame({"时间": [1, 2], "压力": [10.0, 11.0]})
    request = _request(
        dataframe,
        x_column="时间",
        y_columns=["压力"],
        file_path=str(csv_path),
        file_type="csv",
    )
    failures: list[tuple[str, str]] = []
    worker = ExportWorker(request)
    worker.failed.connect(lambda summary, details: failures.append((summary, details)))

    worker.run()

    assert not failures
    assert csv_path.read_bytes().startswith(b"\xef\xbb\xbf")
    loaded = pd.read_csv(csv_path, encoding="utf-8-sig")
    assert loaded.columns.tolist() == ["时间", "_plot_x", "压力"]


def test_excel_row_limit_is_enforced() -> None:
    with pytest.raises(ValueError):
        ensure_excel_row_limit(EXCEL_MAX_ROWS + 1)


def test_excel_sheet_name_is_sanitized() -> None:
    assert sanitize_excel_sheet_name("a:b/c?d*e[f]") == "a_b_c_d_e_f_"
    assert len(sanitize_excel_sheet_name("x" * 100)) == 31
