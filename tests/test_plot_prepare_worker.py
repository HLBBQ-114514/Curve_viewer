from __future__ import annotations

import pandas as pd

from curve_viewer.core.curve_config import PlotCurveConfig, PlotDisplayOptions
from curve_viewer.core.plot_enums import X_AXIS_MODE_ABSOLUTE_DATETIME, X_AXIS_MODE_RAW, X_AXIS_MODE_RELATIVE_HOURS, Y_AXIS_RIGHT
from curve_viewer.ui.plot_prepare_worker import (
    PlotPrepareRequest,
    PlotPrepareWorker,
    prepare_plot_data,
)


def _request(options: PlotDisplayOptions, point_count: int = 200) -> PlotPrepareRequest:
    dataframe = pd.DataFrame(
        {
            "time": pd.date_range("2024-01-01 00:00:00", periods=point_count, freq="h"),
            "x": range(point_count),
            "y": [float(i) for i in range(point_count)],
        }
    )
    curve = PlotCurveConfig(
        source_id="source-1",
        source_name="sample.csv",
        x_column="time" if options.x_axis_mode != X_AXIS_MODE_RAW else "x",
        y_column="y",
        display_name="sample / y",
    )
    return PlotPrepareRequest(
        source_id="source-1",
        file_name="sample.csv",
        dataframe=dataframe,
        x_column=curve.x_column,
        y_columns=["y"],
        curve_configs={curve.curve_id: curve},
        display_options=options,
        view_id="view-1",
        request_id="request-1",
    )


def test_plot_prepare_request_can_be_created() -> None:
    options = PlotDisplayOptions()
    request = _request(options)

    assert request.source_id == "source-1"
    assert request.x_column == "x"
    assert request.y_columns == ["y"]
    assert request.view_id == "view-1"
    assert request.request_id == "request-1"


def test_plot_prepare_worker_can_be_constructed_without_starting_thread() -> None:
    worker = PlotPrepareWorker(_request(PlotDisplayOptions()))

    assert hasattr(worker, "started")
    assert hasattr(worker, "progress")
    assert hasattr(worker, "finished")
    assert hasattr(worker, "failed")
    assert hasattr(worker, "cancelled")
    worker.cancel()


def test_prepare_plot_data_raw_mode_and_downsample_limit() -> None:
    options = PlotDisplayOptions(x_axis_mode=X_AXIS_MODE_RAW, max_display_points=1000)
    result = prepare_plot_data(_request(options, point_count=2000))

    assert result.curve_count == 1
    assert result.view_id == "view-1"
    assert result.request_id == "request-1"
    assert result.raw_point_count == 2000
    assert result.displayed_point_count <= 1000
    assert result.curves[0].displayed_point_count <= 1000
    assert result.curves[0].x_values[0] >= 0


def test_prepare_plot_data_relative_hours() -> None:
    options = PlotDisplayOptions(x_axis_mode=X_AXIS_MODE_RELATIVE_HOURS, max_display_points=5000)
    result = prepare_plot_data(_request(options))

    assert result.curve_count == 1
    assert result.x_axis_metadata["unit"] == "h"
    assert result.curves[0].x_values[0] == 0
    assert result.curves[0].x_values[1] == 1
    assert result.displayed_point_count == 200


def test_prepare_plot_data_preserves_curve_axis() -> None:
    options = PlotDisplayOptions(x_axis_mode=X_AXIS_MODE_RAW, max_display_points=1000)
    request = _request(options, point_count=10)
    curve = next(iter(request.curve_configs.values()))
    curve.axis = Y_AXIS_RIGHT

    result = prepare_plot_data(request)

    assert result.curves[0].axis == Y_AXIS_RIGHT


def test_prepare_plot_data_does_not_require_ui_objects() -> None:
    options = PlotDisplayOptions(x_axis_mode=X_AXIS_MODE_RAW)
    progress_messages: list[str] = []

    result = prepare_plot_data(_request(options), progress_callback=progress_messages.append)

    assert result.curves
    assert progress_messages
    assert any("X" in message for message in progress_messages)


def test_prepare_plot_data_filters_raw_x_range_without_mutating_dataframe() -> None:
    options = PlotDisplayOptions(x_axis_mode=X_AXIS_MODE_RAW, max_display_points=1000)
    request = _request(options, point_count=10)
    original = request.dataframe.copy(deep=True)
    request.x_range_filter = (2.0, 5.0)

    result = prepare_plot_data(request)

    assert result.raw_point_count == 4
    assert result.displayed_point_count == 4
    assert result.curves[0].x_values.tolist() == [2.0, 3.0, 4.0, 5.0]
    pd.testing.assert_frame_equal(request.dataframe, original)


def test_prepare_plot_data_filters_relative_hours_range() -> None:
    options = PlotDisplayOptions(x_axis_mode=X_AXIS_MODE_RELATIVE_HOURS, max_display_points=1000)
    request = _request(options, point_count=10)
    request.x_range_filter = (2.0, 4.0)

    result = prepare_plot_data(request)

    assert result.raw_point_count == 3
    assert result.curves[0].x_values.tolist() == [2.0, 3.0, 4.0]


def test_prepare_plot_data_filters_absolute_datetime_epoch_seconds_range() -> None:
    options = PlotDisplayOptions(x_axis_mode=X_AXIS_MODE_ABSOLUTE_DATETIME, max_display_points=1000)
    request = _request(options, point_count=10)
    start = pd.Timestamp("2024-01-01 02:00:00").value / 1_000_000_000.0
    end = pd.Timestamp("2024-01-01 04:00:00").value / 1_000_000_000.0
    request.x_range_filter = (start, end)

    result = prepare_plot_data(request)

    assert result.raw_point_count == 3
    assert result.curves[0].x_values[0] == start
    assert result.curves[0].x_values[-1] == end


def test_prepare_plot_data_breaks_original_x_gaps_without_mutating_dataframe() -> None:
    dataframe = pd.DataFrame({"x": [0.0, 1.0, 2.0, 50.0, 51.0], "y": [1.0, 2.0, 3.0, 4.0, 5.0]})
    original = dataframe.copy(deep=True)
    options = PlotDisplayOptions(x_axis_mode=X_AXIS_MODE_RAW, max_display_points=1000)
    curve = PlotCurveConfig(source_id="source-1", x_column="x", y_column="y", display_name="y")
    request = PlotPrepareRequest(
        source_id="source-1",
        file_name="sample.csv",
        dataframe=dataframe,
        x_column="x",
        y_columns=["y"],
        curve_configs={curve.curve_id: curve},
        display_options=options,
        view_id="view-1",
        request_id="request-1",
    )

    result = prepare_plot_data(request)

    assert result.gap_count == 1
    assert result.curves[0].gap_count == 1
    assert result.curves[0].displayed_point_count == 5
    assert result.curves[0].x_values.size > result.curves[0].displayed_point_count
    assert any(pd.isna(result.curves[0].x_values))
    pd.testing.assert_frame_equal(dataframe, original)


def test_prepare_plot_data_local_visible_range_shows_full_points_under_threshold() -> None:
    options = PlotDisplayOptions(x_axis_mode=X_AXIS_MODE_RAW, max_display_points=100)
    request = _request(options, point_count=1000)
    request.visible_x_range = (20.0, 30.0)
    request.pixel_width = 100

    result = prepare_plot_data(request)

    assert result.raw_point_count == 1000
    assert result.curves[0].displayed_point_count == 11
    assert result.curves[0].x_values.tolist() == [float(i) for i in range(20, 31)]
