from __future__ import annotations

from curve_viewer.core.curve_config import PlotCurveConfig, PlotDisplayOptions, PlotViewConfig
from curve_viewer.core.plot_enums import (
    BACKGROUND_BLACK,
    BACKGROUND_DEFAULT,
    COLOR_SCHEME_DEFAULT,
    COLOR_SCHEME_HIGH_CONTRAST,
    DOWNSAMPLE_LTTB,
    DOWNSAMPLE_MIN_MAX,
    CURVE_NAME_FILE_Y,
    CURVE_NAME_Y_ONLY,
    DRAW_MODE_LINE,
    DRAW_MODE_LINE_POINTS,
    LEGEND_BOTTOM_LEFT,
    LEGEND_TOP_RIGHT,
    NAN_POLICY_BREAK,
    NAN_POLICY_CONNECT,
    X_AXIS_MODE_ABSOLUTE_DATETIME,
    X_AXIS_MODE_RAW,
    Y_AXIS_LEFT,
    Y_AXIS_RIGHT,
)


def test_plot_curve_config_defaults() -> None:
    curve = PlotCurveConfig()

    assert curve.visible is True
    assert curve.axis == Y_AXIS_LEFT
    assert curve.line_width >= 1.0
    assert curve.show_symbols is None
    assert curve.symbol_size is None


def test_plot_display_options_defaults() -> None:
    options = PlotDisplayOptions()

    assert options.show_grid is True
    assert options.show_legend is True
    assert options.antialias is True
    assert options.default_line_width == 2.0
    assert options.default_show_symbols is False
    assert options.default_symbol_size == 5
    assert options.draw_mode == DRAW_MODE_LINE
    assert options.background_mode == BACKGROUND_DEFAULT
    assert options.show_title is False
    assert options.plot_title == ""
    assert options.x_axis_title == ""
    assert options.y_axis_title == ""
    assert options.x_axis_mode == X_AXIS_MODE_RAW
    assert options.datetime_display_format == "%Y-%m-%d %H:%M:%S"
    assert options.curve_name_format == CURVE_NAME_FILE_Y
    assert options.legend_position == LEGEND_TOP_RIGHT
    assert options.legend_font_size == 10
    assert options.nan_policy == NAN_POLICY_BREAK
    assert options.max_display_points == 5000
    assert options.downsample_method == DOWNSAMPLE_MIN_MAX
    assert options.grid_alpha == 0.35
    assert options.color_scheme == COLOR_SCHEME_DEFAULT
    assert options.show_time_gaps is True
    assert options.gap_factor == 10.0
    assert options.gap_min_seconds == 60.0
    assert options.gap_max_regions == 50


def test_plot_display_options_normalizes_legacy_labels() -> None:
    options = PlotDisplayOptions(
        draw_mode="\u7ebf + \u70b9",
        background_mode="\u9ed1\u8272",
        curve_name_format="Y\u5217\u540d",
        legend_position="\u5de6\u4e0b",
        nan_policy="\u5ffd\u7565\u7a7a\u503c\u8fde\u63a5",
        color_scheme="\u9ad8\u5bf9\u6bd4",
        x_axis_mode="绝对时间",
        downsample_method="LTTB 趋势抽稀",
    )

    assert options.draw_mode == DRAW_MODE_LINE_POINTS
    assert options.background_mode == BACKGROUND_BLACK
    assert options.curve_name_format == CURVE_NAME_Y_ONLY
    assert options.legend_position == LEGEND_BOTTOM_LEFT
    assert options.nan_policy == NAN_POLICY_CONNECT
    assert options.color_scheme == COLOR_SCHEME_HIGH_CONTRAST
    assert options.x_axis_mode == X_AXIS_MODE_ABSOLUTE_DATETIME
    assert options.downsample_method == DOWNSAMPLE_LTTB


def test_plot_display_options_unknown_values_fall_back_to_defaults() -> None:
    options = PlotDisplayOptions(
        draw_mode="bad",
        background_mode="bad",
        curve_name_format="bad",
        legend_position="bad",
        nan_policy="bad",
        color_scheme="bad",
        x_axis_mode="bad",
        downsample_method="bad",
    )

    assert options.draw_mode == DRAW_MODE_LINE
    assert options.background_mode == BACKGROUND_DEFAULT
    assert options.curve_name_format == CURVE_NAME_FILE_Y
    assert options.legend_position == LEGEND_TOP_RIGHT
    assert options.nan_policy == NAN_POLICY_BREAK
    assert options.color_scheme == COLOR_SCHEME_DEFAULT
    assert options.x_axis_mode == X_AXIS_MODE_RAW
    assert options.downsample_method == DOWNSAMPLE_MIN_MAX


def test_plot_display_options_numeric_values_are_clamped() -> None:
    options = PlotDisplayOptions(
        default_line_width=999,
        default_symbol_size=999,
        grid_alpha=9.0,
        legend_font_size=99,
        max_display_points=999999,
        gap_factor=999,
        gap_min_seconds=999999,
        gap_max_regions=999999,
    )

    assert options.default_line_width == 6.0
    assert options.default_symbol_size == 12
    assert options.grid_alpha == 1.0
    assert options.legend_font_size == 16
    assert options.max_display_points == 200000
    assert options.gap_factor == 100.0
    assert options.gap_min_seconds == 86400.0
    assert options.gap_max_regions == 1000

    options = PlotDisplayOptions(
        default_line_width=-1,
        default_symbol_size=-1,
        grid_alpha=-1.0,
        legend_font_size=-1,
        max_display_points=-1,
        gap_factor=-1,
        gap_min_seconds=-1,
        gap_max_regions=-1,
    )

    assert options.default_line_width == 1.0
    assert options.default_symbol_size == 1
    assert options.grid_alpha == 0.0
    assert options.legend_font_size == 8
    assert options.max_display_points == 1000
    assert options.gap_factor == 2.0
    assert options.gap_min_seconds == 0.0
    assert options.gap_max_regions == 0


def test_plot_display_options_enum_values_are_ascii_keys() -> None:
    options = PlotDisplayOptions(
        draw_mode="\u7ebf + \u70b9",
        background_mode="\u9ed1\u8272",
        curve_name_format="Y\u5217\u540d",
        legend_position="\u5de6\u4e0b",
        nan_policy="\u5ffd\u7565\u7a7a\u503c\u8fde\u63a5",
        color_scheme="\u9ad8\u5bf9\u6bd4",
    )

    values = [
        options.draw_mode,
        options.background_mode,
        options.curve_name_format,
        options.legend_position,
        options.nan_policy,
        options.color_scheme,
        options.x_axis_mode,
    ]
    for value in values:
        value.encode("ascii")


def test_plot_view_config_has_display_options() -> None:
    view = PlotViewConfig()

    assert isinstance(view.display_options, PlotDisplayOptions)


def test_plot_curve_config_normalizes_axis() -> None:
    assert PlotCurveConfig(axis=Y_AXIS_RIGHT).axis == Y_AXIS_RIGHT
    assert PlotCurveConfig(axis="右轴").axis == Y_AXIS_RIGHT
    assert PlotCurveConfig(axis="bad").axis == Y_AXIS_LEFT
