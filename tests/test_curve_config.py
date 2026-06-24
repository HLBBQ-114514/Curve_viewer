from __future__ import annotations

from curve_viewer.core.curve_config import PlotCurveConfig, PlotDisplayOptions, PlotViewConfig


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
    assert options.curve_name_format == "file_y"
    assert options.legend_position == "top_right"


def test_plot_view_config_has_display_options() -> None:
    view = PlotViewConfig()

    assert isinstance(view.display_options, PlotDisplayOptions)
