from __future__ import annotations

import time

import pandas as pd

import curve_viewer.main as main_module
from curve_viewer.core.column_detect import detect_columns
from curve_viewer.core.curve_config import PlotCurveConfig, PlotViewConfig
from curve_viewer.core.data_source import build_data_source
from curve_viewer.core import plot_enums as enums
from curve_viewer.core.session import CurveViewerSession
from curve_viewer.core.time_convert import try_parse_datetime_series


def test_main_module_imports_without_starting_gui() -> None:
    assert callable(main_module.main)


def test_core_structures_can_be_created() -> None:
    dataframe = pd.DataFrame({"x": [1, 2, 3], "y": [10.0, 11.0, 12.0]})
    columns = detect_columns(dataframe)
    data_source = build_data_source("sample.csv", "csv", dataframe, columns)
    curve = PlotCurveConfig(source_id=data_source.source_id, x_column="x", y_column="y")
    view = PlotViewConfig(curves=[curve])

    session = CurveViewerSession()
    session.add_data_source(data_source)
    session.add_view(view)

    assert session.get_data_source(data_source.source_id) is data_source
    assert session.get_active_view() is view


def test_time_convert_smoke() -> None:
    parsed = try_parse_datetime_series(pd.Series(["2024-01-01"]))
    assert parsed.notna().all()


def _process_events_until(app, predicate, timeout_seconds: float = 3.0) -> None:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        app.processEvents()
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("Timed out waiting for Qt async operation.")


def test_gui_smoke_constructs_core_widgets(tmp_path) -> None:
    from curve_viewer.qt_bootstrap import configure_qt_plugin_paths

    configure_qt_plugin_paths()

    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import QApplication

    from curve_viewer.ui.curve_config_panel import CurveConfigPanel
    from curve_viewer.ui.main_window import MainWindow
    from curve_viewer.ui.plot_view_settings_dialog import PlotViewSettingsDialog
    from curve_viewer.ui.plot_widget import CurvePlotWidget

    app = QApplication.instance() or QApplication([])
    main_window = MainWindow(settings_path=tmp_path / "app_settings.ini")
    plot_widget = CurvePlotWidget()
    settings_dialog = PlotViewSettingsDialog()
    panel = CurveConfigPanel()

    for method_name in (
        "clear_plot",
        "plot_curves",
        "set_curve_visible",
        "set_curve_axis",
        "update_curve_style",
        "set_grid_visible",
        "set_legend_visible",
        "set_antialias",
        "set_show_symbols",
        "apply_display_options",
        "refresh_curves",
        "capture_view_range",
        "restore_view_range",
        "set_background_mode",
        "set_axis_titles",
        "reset_view",
        "export_png",
        "has_visible_curves",
        "plot_prepared_curves",
        "enable_x_range_selection",
        "clear_x_range_selection",
        "get_x_range_selection",
        "set_x_range_selection",
        "set_gap_regions",
        "clear_gap_regions",
    ):
        assert hasattr(plot_widget, method_name)

    assert hasattr(panel, "curve_visibility_changed")
    assert hasattr(panel, "curve_name_changed")
    assert hasattr(panel, "curve_style_changed")
    assert hasattr(panel, "curve_axis_changed")
    assert hasattr(main_window, "start_import_file")
    assert hasattr(main_window, "_set_import_actions_enabled")
    assert hasattr(main_window, "_cancel_import")
    assert hasattr(main_window, "start_plot_prepare")
    assert hasattr(main_window, "_set_plot_prepare_actions_enabled")
    assert hasattr(main_window, "_cancel_plot_prepare")
    assert hasattr(main_window, "export_current_plot_data")
    assert hasattr(main_window, "start_export_data")
    assert hasattr(main_window, "_set_export_actions_enabled")
    assert hasattr(main_window, "select_data_folder")
    assert hasattr(main_window, "load_folder_entries")
    assert hasattr(main_window, "_start_metadata_load")
    assert hasattr(main_window, "_start_data_load")
    assert hasattr(main_window, "_ensure_folder_entry_ready_for_plot")
    assert hasattr(main_window, "current_view_state")
    assert hasattr(main_window, "update_current_view_state")
    assert hasattr(main_window, "request_render_current_view")
    assert hasattr(main_window, "apply_curve_config_update")
    assert hasattr(main_window, "apply_display_options_update")
    assert hasattr(main_window, "build_plot_prepare_request_from_state")
    assert hasattr(main_window, "plot_browser")
    assert hasattr(main_window, "create_plot_from_x_range")
    assert main_window.plot_browser.count() >= 1
    assert main_window.current_plot_page().view_id == main_window.plot_browser.current_view_id()
    main_window._set_import_actions_enabled(False)
    main_window._set_import_actions_enabled(True)
    main_window._set_plot_prepare_actions_enabled(False)
    main_window._set_plot_prepare_actions_enabled(True)
    main_window._set_export_actions_enabled(False)
    main_window._set_export_actions_enabled(True)
    folder_csv = tmp_path / "folder_sample.csv"
    pd.DataFrame({"x": [1, 2], "y": [3.0, 4.0]}).to_csv(folder_csv, index=False)
    entries = main_window.load_folder_entries(str(tmp_path))
    assert [entry.file_name for entry in entries] == ["folder_sample.csv"]
    assert main_window.source_list.count() == 1
    assert main_window.source_list.item(0).data(Qt.UserRole + 1) == "folder_entry"
    data_source = main_window.load_file(str(folder_csv), show_errors=False)
    assert data_source is not None
    curve = PlotCurveConfig(source_id=data_source.source_id, source_name=data_source.file_name, x_column="x", y_column="y")
    page = main_window.current_plot_page()
    page.set_view_config(PlotViewConfig(view_id=page.view_id, title="State smoke", curves=[curve]))
    request = main_window.build_plot_prepare_request_from_state(page.state, data_source, request_id="request-smoke")
    assert request.view_id == page.view_id
    assert request.request_id == "request-smoke"
    assert request.x_column == "x"
    assert request.y_columns == ["y"]
    assert request.use_visible_x_range is False
    assert request.visible_x_range is None
    page._last_downsample_visible_range = (0.0, 100.0)
    page._last_downsample_view_key = main_window._downsample_view_key(page, data_source, (0.0, 100.0))
    assert main_window._should_refresh_for_view_range(page, data_source, (5.0, 105.0)) is False
    calls = []

    def fake_start_plot_prepare(*args, **kwargs):
        calls.append(kwargs)

    main_window.start_plot_prepare = fake_start_plot_prepare
    main_window._plot_prepare_thread = None
    page._last_downsample_visible_range = (0.0, 100.0)
    page._last_downsample_view_key = main_window._downsample_view_key(page, data_source, (0.0, 100.0))
    main_window._on_x_view_range_changed((0.0, 50.0))
    assert calls == []
    plot_widget._apply_x_axis_metadata({"x_axis_mode": enums.X_AXIS_MODE_ABSOLUTE_DATETIME, "axis_label": "time"})
    assert getattr(plot_widget.x_axis, "autoSIPrefix", False) is False
    assert "x1e" not in plot_widget.x_axis.labelString()
    assert "2026" in plot_widget.x_axis.tickStrings([1773255638.0], 1, 1)[0]
    plot_widget._apply_x_axis_metadata(
        {
            "x_axis_mode": enums.X_AXIS_MODE_RAW,
            "axis_display_mode": enums.X_AXIS_MODE_ABSOLUTE_DATETIME,
            "axis_label": "time",
        }
    )
    assert plot_widget.x_axis.x_axis_mode == enums.X_AXIS_MODE_ABSOLUTE_DATETIME
    assert "x1e" not in plot_widget.x_axis.labelString()
    plot_widget._apply_x_axis_metadata({"x_axis_mode": enums.X_AXIS_MODE_RELATIVE_HOURS, "axis_label": "Time / h"})
    assert "x0.001" not in plot_widget.x_axis.labelString()
    plot_widget._apply_x_axis_metadata({"x_axis_mode": enums.X_AXIS_MODE_RAW, "axis_label": "x"})
    assert getattr(plot_widget.x_axis, "autoSIPrefix", True) is True
    assert settings_dialog.tabs.count() == 4
    assert settings_dialog.draw_mode_combo.currentData() in enums.VALID_DRAW_MODES
    assert settings_dialog.background_mode_combo.currentData() in enums.VALID_BACKGROUND_MODES
    assert settings_dialog.name_format_combo.currentData() in enums.VALID_CURVE_NAME_FORMATS
    assert settings_dialog.x_axis_mode_combo.currentData() in enums.VALID_X_AXIS_MODES
    assert settings_dialog.legend_position_combo.currentData() in enums.VALID_LEGEND_POSITIONS
    assert settings_dialog.nan_policy_combo.currentData() in enums.VALID_NAN_POLICIES
    assert settings_dialog.color_scheme_combo.currentData() in enums.VALID_COLOR_SCHEMES
    assert settings_dialog.downsample_method_combo.currentData() in enums.VALID_DOWNSAMPLE_METHODS
    settings_dialog.default_line_width_spin.setValue(3.5)
    settings_dialog.default_symbol_size_spin.setValue(9)
    settings_dialog.max_display_points_spin.setValue(12000)
    settings_dialog.legend_font_size_spin.setValue(12)
    settings_dialog.gap_factor_spin.setValue(18.0)
    settings_dialog.gap_min_seconds_spin.setValue(180.0)
    settings_dialog.gap_max_regions_spin.setValue(20)
    settings_dialog.x_axis_mode_combo.setCurrentIndex(
        settings_dialog.x_axis_mode_combo.findData(enums.X_AXIS_MODE_RELATIVE_HOURS)
    )
    settings_dialog.downsample_method_combo.setCurrentIndex(
        settings_dialog.downsample_method_combo.findData(enums.DOWNSAMPLE_LTTB)
    )
    settings_dialog.plot_title_edit.setText("Test title")
    settings_dialog.show_title_checkbox.setChecked(True)
    options = settings_dialog.display_options()
    assert options.default_line_width == 3.5
    assert options.default_symbol_size == 9
    assert options.max_display_points == 12000
    assert options.legend_font_size == 12
    assert options.gap_factor == 18.0
    assert options.gap_min_seconds == 180.0
    assert options.gap_max_regions == 20
    assert options.x_axis_mode == enums.X_AXIS_MODE_RELATIVE_HOURS
    assert options.downsample_method == enums.DOWNSAMPLE_LTTB
    assert options.plot_title == "Test title"
    assert options.show_title is True
    assert settings_dialog.display_options().curve_name_format == "file_y"
    refresh_calls = []
    main_window.refresh_current_plot = lambda preserve_view=True: refresh_calls.append(preserve_view) or True
    main_window.apply_plot_display_options(options, refresh_current_plot=True, save_settings=False)
    assert refresh_calls == [True]

    settings_dialog.close()
    plot_widget.close()
    panel.close()
    main_window.close()
    assert app is not None


def test_settings_apply_refreshes_existing_plot_without_duplicate_items(tmp_path) -> None:
    from curve_viewer.qt_bootstrap import configure_qt_plugin_paths

    configure_qt_plugin_paths()

    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import QApplication

    from curve_viewer.core.curve_config import PlotDisplayOptions
    from curve_viewer.core.plot_enums import DRAW_MODE_LINE_POINTS
    from curve_viewer.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    csv_path = tmp_path / "sample.csv"
    pd.DataFrame({"x": [0, 1, 2, 3], "y": [1.0, 2.0, 3.0, 4.0]}).to_csv(csv_path, index=False)

    window = MainWindow(settings_path=tmp_path / "app_settings.ini")
    assert window.load_file(str(csv_path)) is not None
    window.config_panel.x_combo.setCurrentText("x")
    for row in range(window.config_panel.y_list.count()):
        item = window.config_panel.y_list.item(row)
        item.setSelected(item.data(Qt.UserRole) == "y")
    window.plot_current_source()
    _process_events_until(app, lambda: window._plot_prepare_thread is None)

    assert len(window.plot_widget.curve_items) == 1
    assert len(window._current_curve_payloads) == 1
    curve_id = next(iter(window.plot_widget.curve_items))
    window.on_curve_visibility_changed(curve_id, False)

    options = PlotDisplayOptions(
        default_line_width=4.0,
        default_symbol_size=9,
        draw_mode=DRAW_MODE_LINE_POINTS,
        max_display_points=1000,
    )
    window.apply_plot_display_options(options, refresh_current_plot=True)
    _process_events_until(app, lambda: window._plot_prepare_thread is None)

    assert len(window.plot_widget.curve_items) == 1
    assert window.plot_widget.curve_configs[curve_id].visible is False
    assert window.current_view_config is not None
    assert window.current_view_config.curves[0].line_width == 4.0
    assert window.display_options.draw_mode == DRAW_MODE_LINE_POINTS

    window.close()
    assert app is not None
