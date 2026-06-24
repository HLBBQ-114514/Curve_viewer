from __future__ import annotations

import pandas as pd

import curve_viewer.main as main_module
from curve_viewer.core.column_detect import detect_columns
from curve_viewer.core.curve_config import PlotCurveConfig, PlotViewConfig
from curve_viewer.core.data_source import build_data_source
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


def test_gui_smoke_constructs_core_widgets() -> None:
    from curve_viewer.qt_bootstrap import configure_qt_plugin_paths

    configure_qt_plugin_paths()

    from PyQt5.QtWidgets import QApplication

    from curve_viewer.ui.curve_config_panel import CurveConfigPanel
    from curve_viewer.ui.main_window import MainWindow
    from curve_viewer.ui.plot_view_settings_dialog import PlotViewSettingsDialog
    from curve_viewer.ui.plot_widget import CurvePlotWidget

    app = QApplication.instance() or QApplication([])
    main_window = MainWindow()
    plot_widget = CurvePlotWidget()
    settings_dialog = PlotViewSettingsDialog()
    panel = CurveConfigPanel()

    for method_name in (
        "clear_plot",
        "plot_curves",
        "set_curve_visible",
        "update_curve_style",
        "set_grid_visible",
        "set_legend_visible",
        "set_antialias",
        "set_show_symbols",
        "apply_display_options",
        "reset_view",
        "export_png",
        "has_visible_curves",
    ):
        assert hasattr(plot_widget, method_name)

    assert hasattr(panel, "curve_visibility_changed")
    assert hasattr(panel, "curve_name_changed")
    assert hasattr(panel, "curve_style_changed")
    assert settings_dialog.draw_mode_combo.currentData() == "line"
    assert settings_dialog.background_mode_combo.currentData() == "default"
    assert settings_dialog.name_format_combo.currentData() == "file_y"
    assert settings_dialog.legend_position_combo.currentData() == "top_right"
    assert settings_dialog.nan_policy_combo.currentData() == "break"
    assert settings_dialog.color_scheme_combo.currentData() == "default"
    assert settings_dialog.display_options().curve_name_format == "file_y"

    settings_dialog.close()
    plot_widget.close()
    panel.close()
    main_window.close()
    assert app is not None
