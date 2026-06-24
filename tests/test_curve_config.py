from __future__ import annotations

from curve_viewer.core.curve_config import PlotCurveConfig, PlotDisplayOptions, PlotViewConfig
from curve_viewer.core.plot_enums import (
    BACKGROUND_BLACK,
    BACKGROUND_DEFAULT,
    COLOR_SCHEME_DEFAULT,
    COLOR_SCHEME_HIGH_CONTRAST,
    CURVE_NAME_FILE_Y,
    CURVE_NAME_Y_ONLY,
    DRAW_MODE_LINE,
    DRAW_MODE_LINE_POINTS,
    LEGEND_BOTTOM_LEFT,
    LEGEND_TOP_RIGHT,
    NAN_POLICY_BREAK,
    NAN_POLICY_CONNECT,
)


def test_plot_curve_config_defaults() -> None:
    curve = PlotCurveConfig()

    assert curve.visible is True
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
    assert options.curve_name_format == CURVE_NAME_FILE_Y
    assert options.legend_position == LEGEND_TOP_RIGHT
    assert options.nan_policy == NAN_POLICY_BREAK
    assert options.color_scheme == COLOR_SCHEME_DEFAULT


def test_plot_display_options_normalizes_legacy_labels() -> None:
    options = PlotDisplayOptions(
        draw_mode="线 + 点",
        background_mode="黑色",
        curve_name_format="Y列名",
        legend_position="左下",
        nan_policy="忽略空值连接",
        color_scheme="高对比",
    )

    assert options.draw_mode == DRAW_MODE_LINE_POINTS
    assert options.background_mode == BACKGROUND_BLACK
    assert options.curve_name_format == CURVE_NAME_Y_ONLY
    assert options.legend_position == LEGEND_BOTTOM_LEFT
    assert options.nan_policy == NAN_POLICY_CONNECT
    assert options.color_scheme == COLOR_SCHEME_HIGH_CONTRAST


def test_plot_display_options_unknown_values_fall_back_to_defaults() -> None:
    options = PlotDisplayOptions(
        draw_mode="bad",
        background_mode="bad",
        curve_name_format="bad",
        legend_position="bad",
        nan_policy="bad",
        color_scheme="bad",
    )

    assert options.draw_mode == DRAW_MODE_LINE
    assert options.background_mode == BACKGROUND_DEFAULT
    assert options.curve_name_format == CURVE_NAME_FILE_Y
    assert options.legend_position == LEGEND_TOP_RIGHT
    assert options.nan_policy == NAN_POLICY_BREAK
    assert options.color_scheme == COLOR_SCHEME_DEFAULT


def test_plot_display_options_enum_values_are_ascii_keys() -> None:
    options = PlotDisplayOptions(
        draw_mode="线 + 点",
        background_mode="黑色",
        curve_name_format="Y列名",
        legend_position="左下",
        nan_policy="忽略空值连接",
        color_scheme="高对比",
    )

    values = [
        options.draw_mode,
        options.background_mode,
        options.curve_name_format,
        options.legend_position,
        options.nan_policy,
        options.color_scheme,
    ]
    for value in values:
        value.encode("ascii")


def test_plot_view_config_has_display_options() -> None:
    view = PlotViewConfig()

    assert isinstance(view.display_options, PlotDisplayOptions)
