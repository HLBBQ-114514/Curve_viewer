from __future__ import annotations

from curve_viewer.core.curve_config import PlotCurveConfig, PlotViewConfig
from curve_viewer.core.plot_enums import X_AXIS_MODE_RELATIVE_HOURS, Y_AXIS_RIGHT


def test_plot_browser_widget_manages_tabs_without_dataframes() -> None:
    from curve_viewer.qt_bootstrap import configure_qt_plugin_paths

    configure_qt_plugin_paths()

    from PyQt5.QtWidgets import QApplication

    from curve_viewer.ui.plot_browser_widget import PlotBrowserWidget

    app = QApplication.instance() or QApplication([])
    browser = PlotBrowserWidget()

    assert browser.count() == 1
    first = browser.current_plot_page()
    assert first is not None
    assert first.state.view_id == first.view_id
    first_id = first.view_id

    second = browser.add_plot_view(title="Plot 2")
    assert browser.count() == 2
    assert second.view_id != first_id

    browser.close_plot_view(first_id)
    assert browser.count() == 1
    assert browser.current_view_id() == second.view_id

    browser.close_current_view()
    assert browser.count() == 1
    assert browser.current_plot_page() is not None

    browser.close()
    assert app is not None


def test_duplicate_plot_page_copies_view_config_not_dataframe() -> None:
    from curve_viewer.qt_bootstrap import configure_qt_plugin_paths

    configure_qt_plugin_paths()

    from PyQt5.QtWidgets import QApplication

    from curve_viewer.ui.plot_browser_widget import PlotBrowserWidget

    app = QApplication.instance() or QApplication([])
    browser = PlotBrowserWidget()
    page = browser.current_plot_page()
    assert page is not None

    curve = PlotCurveConfig(source_id="source-1", x_column="x", y_column="y", display_name="y", axis=Y_AXIS_RIGHT)
    page.set_view_config(PlotViewConfig(view_id=page.view_id, title="Plot 1", curves=[curve]))
    page.current_source_id = "source-1"
    page.x_column = "x"
    page.y_columns = ["y"]
    page.x_range_filter = (2.0, 5.0)
    page.x_range_selection_enabled = True
    page.x_range_selection = (1.0, 6.0)

    duplicate = browser.duplicate_current_view()

    assert duplicate is not None
    assert duplicate.view_id != page.view_id
    assert duplicate.state is not page.state
    assert duplicate.current_view_config is not page.current_view_config
    assert duplicate.current_view_config is not None
    assert duplicate.current_view_config.curves[0].source_id == "source-1"
    assert duplicate.current_view_config.curves[0].axis == Y_AXIS_RIGHT
    assert duplicate.x_range_filter == (2.0, 5.0)
    assert duplicate.x_range_selection == (1.0, 6.0)
    assert not hasattr(duplicate, "dataframe")

    browser.close()
    assert app is not None


def test_range_plot_page_is_derived_from_view_state() -> None:
    from curve_viewer.qt_bootstrap import configure_qt_plugin_paths

    configure_qt_plugin_paths()

    from PyQt5.QtWidgets import QApplication

    from curve_viewer.ui.plot_browser_widget import PlotBrowserWidget

    app = QApplication.instance() or QApplication([])
    browser = PlotBrowserWidget()
    page = browser.current_plot_page()
    assert page is not None

    curve = PlotCurveConfig(source_id="source-1", x_column="time", y_column="pressure", axis=Y_AXIS_RIGHT)
    page.set_view_config(PlotViewConfig(view_id=page.view_id, title="Base", curves=[curve]))
    page.state.display_options.x_axis_mode = X_AXIS_MODE_RELATIVE_HOURS

    ranged = browser.add_x_range_view(page, "Base / range", (4.0, 2.0), X_AXIS_MODE_RELATIVE_HOURS)

    assert ranged.view_id != page.view_id
    assert ranged.state.source_id == "source-1"
    assert ranged.x_column == "time"
    assert ranged.y_columns == ["pressure"]
    assert ranged.x_range_filter == (2.0, 4.0)
    assert ranged.x_range_axis_mode == X_AXIS_MODE_RELATIVE_HOURS
    assert next(iter(ranged.state.curve_configs.values())).axis == Y_AXIS_RIGHT

    browser.close()
    assert app is not None
