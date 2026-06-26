from __future__ import annotations

import numpy as np

from curve_viewer.core.curve_config import PlotCurveConfig, PlotDisplayOptions
from curve_viewer.core.plot_enums import Y_AXIS_LEFT, Y_AXIS_RIGHT


def _app():
    from curve_viewer.qt_bootstrap import configure_qt_plugin_paths

    configure_qt_plugin_paths()

    from PyQt5.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def test_curve_config_panel_has_axis_column_and_signal() -> None:
    app = _app()

    from curve_viewer.ui.curve_config_panel import CurveConfigPanel
    from PyQt5.QtCore import Qt

    panel = CurveConfigPanel()
    curve = PlotCurveConfig(source_name="very_long_file_name.csv", x_column="x", y_column="y", axis=Y_AXIS_RIGHT)
    panel.update_curve_table([curve])

    assert hasattr(panel, "curve_axis_changed")
    assert panel.curve_table.columnCount() == 8
    assert panel.curve_table.horizontalHeaderItem(panel.COL_AXIS).text() == "Y轴"
    assert panel.curve_table.item(0, panel.COL_AXIS).data(Qt.UserRole + 1) == Y_AXIS_RIGHT
    assert panel.curve_table.horizontalHeaderItem(panel.COL_SOURCE).text() == "文件"
    assert panel.curve_table.item(0, panel.COL_SOURCE).toolTip() == "very_long_file_name.csv"

    panel.close()
    assert app is not None


def test_plot_widget_draws_left_and_right_axis_curves_and_hides_right_axis() -> None:
    app = _app()

    from curve_viewer.ui.plot_widget import CurvePlotWidget
    from curve_viewer.ui.plot_prepare_worker import PreparedCurvePayload, PlotPrepareResult

    widget = CurvePlotWidget()
    x_values = np.asarray([0.0, 1.0, 2.0])
    result = PlotPrepareResult(
        view_id="view-1",
        request_id="request-1",
        curves=[
            PreparedCurvePayload(
                curve_id="left-curve",
                display_name="left",
                source_id="source-1",
                file_name="sample.csv",
                x_column="x",
                y_column="left_y",
                axis=Y_AXIS_LEFT,
                x_values=x_values,
                y_values=np.asarray([1.0, 2.0, 3.0]),
                color="#1f77b4",
                line_width=2.0,
                visible=True,
                raw_point_count=3,
                displayed_point_count=3,
            ),
            PreparedCurvePayload(
                curve_id="right-curve",
                display_name="right",
                source_id="source-1",
                file_name="sample.csv",
                x_column="x",
                y_column="right_y",
                axis=Y_AXIS_RIGHT,
                x_values=x_values,
                y_values=np.asarray([100.0, 200.0, 300.0]),
                color="#d62728",
                line_width=2.0,
                visible=True,
                raw_point_count=3,
                displayed_point_count=3,
            ),
        ],
        x_axis_metadata={"x_axis_mode": "raw", "axis_label": "x"},
        curve_count=2,
        raw_point_count=6,
        displayed_point_count=6,
        elapsed_seconds=0.0,
        warnings=[],
    )

    widget.plot_prepared_curves(result, display_options=PlotDisplayOptions())

    assert widget.curve_configs["right-curve"].axis == Y_AXIS_RIGHT
    assert widget.plot_item.getAxis("right").isVisible()

    widget.set_curve_visible("right-curve", False)

    assert not widget.plot_item.getAxis("right").isVisible()
    widget.close()
    assert app is not None


def test_plot_widget_gap_regions_do_not_replace_x_range_selection() -> None:
    app = _app()

    from curve_viewer.ui.plot_widget import CurvePlotWidget

    widget = CurvePlotWidget()
    widget.set_x_range_selection(1.0, 2.0)
    selection_before = widget.get_x_range_selection()

    widget.set_gap_regions([(3.0, 4.0)], visible=True)

    assert hasattr(widget, "set_gap_regions")
    assert hasattr(widget, "clear_gap_regions")
    assert widget.get_x_range_selection() == selection_before
    assert len(widget._gap_regions) == 1

    widget.clear_gap_regions()

    assert widget.get_x_range_selection() == selection_before
    assert len(widget._gap_regions) == 0
    widget.close()
    assert app is not None


def test_plot_widget_gap_regions_are_limited_and_not_rebuilt_for_same_ranges() -> None:
    app = _app()

    from curve_viewer.ui.plot_widget import CurvePlotWidget

    widget = CurvePlotWidget()
    widget.apply_display_options(PlotDisplayOptions(gap_max_regions=1), refresh=False)
    widget.set_gap_regions([(1.0, 2.0), (3.0, 4.0)], visible=True)
    first_regions = list(widget._gap_regions)

    widget.set_gap_regions([(1.0, 2.0), (3.0, 4.0)], visible=True)

    assert len(widget._gap_regions) == 1
    assert widget._gap_regions == first_regions

    widget.set_gap_regions([(1.0, 2.0)], visible=False)

    assert len(widget._gap_regions) == 0
    widget.close()
    assert app is not None
