from __future__ import annotations

import configparser

from curve_viewer.core.plot_enums import (
    BACKGROUND_BLACK,
    BACKGROUND_DEFAULT,
    DOWNSAMPLE_LTTB,
    DOWNSAMPLE_MIN_MAX,
    DRAW_MODE_LINE,
    DRAW_MODE_LINE_POINTS,
    X_AXIS_MODE_RAW,
    X_AXIS_MODE_RELATIVE_HOURS,
)
from curve_viewer.core.settings_manager import (
    AppSettings,
    SETTINGS_SCHEMA_VERSION,
    load_app_settings,
    plot_display_options_to_dict,
    save_app_settings,
)


def test_default_app_settings_can_be_created() -> None:
    settings = AppSettings()

    assert settings.settings_schema_version == SETTINGS_SCHEMA_VERSION
    assert settings.plot_display.draw_mode == DRAW_MODE_LINE
    assert settings.plot_display.x_axis_mode == X_AXIS_MODE_RAW
    assert settings.window_width == 1400
    assert settings.window_height == 900
    assert settings.csv_encoding_order == ("utf-8-sig", "utf-8", "gb18030", "gbk")
    assert settings.recent_folder_dir == ""
    assert settings.folder_include_subdirs is False
    assert settings.folder_auto_read_headers is False


def test_save_and_load_ini_roundtrip(tmp_path) -> None:
    path = tmp_path / "app_settings.ini"
    settings = AppSettings()
    settings.plot_display.draw_mode = DRAW_MODE_LINE_POINTS
    settings.plot_display.background_mode = BACKGROUND_BLACK
    settings.plot_display.x_axis_mode = X_AXIS_MODE_RELATIVE_HOURS
    settings.plot_display.default_line_width = 3.5
    settings.plot_display.max_display_points = 12000
    settings.plot_display.downsample_method = DOWNSAMPLE_LTTB
    settings.plot_display.show_time_gaps = False
    settings.plot_display.gap_factor = 20.0
    settings.plot_display.gap_min_seconds = 300.0
    settings.plot_display.gap_max_regions = 12
    settings.recent_import_dir = str(tmp_path / "import")
    settings.recent_export_dir = str(tmp_path / "export")
    settings.recent_folder_dir = str(tmp_path / "folder")
    settings.folder_include_subdirs = True
    settings.folder_auto_read_headers = True
    settings.window_width = 1600
    settings.window_height = 1000
    settings.window_maximized = True
    settings.csv_encoding_order = ("utf-8", "gbk")

    save_app_settings(settings, path)
    config = configparser.ConfigParser(interpolation=None)
    config.read(path, encoding="utf-8")
    loaded = load_app_settings(path)

    assert config["app"]["settings_schema_version"] == "1"
    assert config["folder"]["include_subdirs"] == "true"
    assert config["folder"]["auto_read_headers"] == "true"
    assert loaded.settings_schema_version == SETTINGS_SCHEMA_VERSION
    assert loaded.plot_display.draw_mode == DRAW_MODE_LINE_POINTS
    assert loaded.plot_display.background_mode == BACKGROUND_BLACK
    assert loaded.plot_display.x_axis_mode == X_AXIS_MODE_RELATIVE_HOURS
    assert loaded.plot_display.default_line_width == 3.5
    assert loaded.plot_display.max_display_points == 12000
    assert loaded.plot_display.downsample_method == DOWNSAMPLE_LTTB
    assert loaded.plot_display.show_time_gaps is False
    assert loaded.plot_display.gap_factor == 20.0
    assert loaded.plot_display.gap_min_seconds == 300.0
    assert loaded.plot_display.gap_max_regions == 12
    assert loaded.recent_import_dir.endswith("import")
    assert loaded.recent_export_dir.endswith("export")
    assert loaded.recent_folder_dir.endswith("folder")
    assert loaded.folder_include_subdirs is True
    assert loaded.folder_auto_read_headers is True
    assert loaded.window_width == 1600
    assert loaded.window_height == 1000
    assert loaded.window_maximized is True
    assert loaded.csv_encoding_order == ("utf-8", "gbk")


def test_plot_display_options_save_uses_english_keys() -> None:
    settings = AppSettings()
    settings.plot_display.draw_mode = "线 + 点"
    settings.plot_display.background_mode = "黑色"
    settings.plot_display.x_axis_mode = "相对时间（小时）"
    settings.plot_display.downsample_method = "LTTB 趋势抽稀"

    values = plot_display_options_to_dict(settings.plot_display)

    assert values["draw_mode"] == DRAW_MODE_LINE_POINTS
    assert values["background_mode"] == BACKGROUND_BLACK
    assert values["x_axis_mode"] == X_AXIS_MODE_RELATIVE_HOURS
    assert values["downsample_method"] == DOWNSAMPLE_LTTB
    for key in ("draw_mode", "background_mode", "x_axis_mode", "downsample_method"):
        values[key].encode("ascii")


def test_missing_fields_fall_back_to_defaults(tmp_path) -> None:
    path = tmp_path / "partial.ini"
    path.write_text("[plot_display]\ndraw_mode = line_points\n", encoding="utf-8")

    loaded = load_app_settings(path)

    assert loaded.settings_schema_version == SETTINGS_SCHEMA_VERSION
    assert loaded.plot_display.draw_mode == DRAW_MODE_LINE_POINTS
    assert loaded.plot_display.background_mode == BACKGROUND_DEFAULT
    assert loaded.plot_display.downsample_method == DOWNSAMPLE_MIN_MAX
    assert loaded.plot_display.gap_factor == 10.0
    assert loaded.plot_display.gap_min_seconds == 60.0
    assert loaded.plot_display.gap_max_regions == 50
    assert loaded.window_width == 1400
    assert loaded.csv_encoding_order == ("utf-8-sig", "utf-8", "gb18030", "gbk")
    assert loaded.recent_folder_dir == ""
    assert loaded.folder_include_subdirs is False
    assert loaded.folder_auto_read_headers is False


def test_missing_schema_version_is_treated_as_v1(tmp_path) -> None:
    path = tmp_path / "no_schema.ini"
    path.write_text(
        "\n".join(
            [
                "[plot_display]",
                "draw_mode = line_points",
                "x_axis_mode = relative_hours",
            ]
        ),
        encoding="utf-8",
    )

    loaded = load_app_settings(path)

    assert loaded.settings_schema_version == SETTINGS_SCHEMA_VERSION
    assert loaded.plot_display.draw_mode == DRAW_MODE_LINE_POINTS
    assert loaded.plot_display.x_axis_mode == X_AXIS_MODE_RELATIVE_HOURS


def test_schema_version_above_supported_is_clamped(tmp_path) -> None:
    path = tmp_path / "future_schema.ini"
    path.write_text(
        "\n".join(
            [
                "[app]",
                "settings_schema_version = 999",
                "",
                "[plot_display]",
                "draw_mode = line_points",
            ]
        ),
        encoding="utf-8",
    )

    loaded = load_app_settings(path)

    assert loaded.settings_schema_version == SETTINGS_SCHEMA_VERSION


def test_invalid_and_legacy_values_are_normalized(tmp_path) -> None:
    path = tmp_path / "legacy.ini"
    config = configparser.ConfigParser()
    config["plot_display"] = {
        "draw_mode": "线 + 点",
        "background_mode": "bad",
        "x_axis_mode": "相对时间（小时）",
        "default_line_width": "bad",
        "default_symbol_size": "99",
        "grid_alpha": "bad",
        "max_display_points": "999999",
        "downsample_method": "LTTB 趋势抽稀",
        "gap_factor": "999",
        "gap_min_seconds": "999999",
        "gap_max_regions": "999999",
    }
    config["window"] = {
        "width": "bad",
        "height": "300",
        "maximized": "yes",
    }
    with path.open("w", encoding="utf-8") as handle:
        config.write(handle)

    loaded = load_app_settings(path)

    assert loaded.plot_display.draw_mode == DRAW_MODE_LINE_POINTS
    assert loaded.plot_display.background_mode == BACKGROUND_DEFAULT
    assert loaded.plot_display.x_axis_mode == X_AXIS_MODE_RELATIVE_HOURS
    assert loaded.plot_display.default_line_width == 2.0
    assert loaded.plot_display.default_symbol_size == 12
    assert loaded.plot_display.grid_alpha == 0.35
    assert loaded.plot_display.max_display_points == 200000
    assert loaded.plot_display.downsample_method == DOWNSAMPLE_LTTB
    assert loaded.plot_display.gap_factor == 100.0
    assert loaded.plot_display.gap_min_seconds == 86400.0
    assert loaded.plot_display.gap_max_regions == 1000
    assert loaded.window_width == 1400
    assert loaded.window_height == 480
    assert loaded.window_maximized is True


def test_bool_int_float_and_csv_encoding_parse(tmp_path) -> None:
    path = tmp_path / "settings.ini"
    path.write_text(
        "\n".join(
            [
                "[plot_display]",
                "show_grid = no",
                "antialias = yes",
                "default_line_width = 4.5",
                "legend_font_size = 14",
                "gap_factor = 8.5",
                "gap_min_seconds = 120",
                "gap_max_regions = 25",
                "",
                "[import]",
                "csv_encoding_order = utf-8, gb18030, gbk",
                "",
                "[folder]",
                f"recent_folder_dir = {tmp_path}",
                "include_subdirs = yes",
                "auto_read_headers = no",
            ]
        ),
        encoding="utf-8",
    )

    loaded = load_app_settings(path)

    assert loaded.plot_display.show_grid is False
    assert loaded.plot_display.antialias is True
    assert loaded.plot_display.default_line_width == 4.5
    assert loaded.plot_display.legend_font_size == 14
    assert loaded.plot_display.gap_factor == 8.5
    assert loaded.plot_display.gap_min_seconds == 120.0
    assert loaded.plot_display.gap_max_regions == 25
    assert loaded.csv_encoding_order == ("utf-8", "gb18030", "gbk")
    assert loaded.recent_folder_dir == str(tmp_path)
    assert loaded.folder_include_subdirs is True
    assert loaded.folder_auto_read_headers is False
