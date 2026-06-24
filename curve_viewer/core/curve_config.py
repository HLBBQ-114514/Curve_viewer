from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4

from curve_viewer.core.plot_enums import (
    BACKGROUND_DEFAULT,
    COLOR_SCHEME_DEFAULT,
    CURVE_NAME_FILE_Y,
    DRAW_MODE_LINE,
    LEGEND_TOP_RIGHT,
    NAN_POLICY_BREAK,
    normalize_background_mode,
    normalize_color_scheme,
    normalize_curve_name_format,
    normalize_draw_mode,
    normalize_legend_position,
    normalize_nan_policy,
)


def _new_curve_id() -> str:
    return f"curve-{uuid4().hex}"


def _new_view_id() -> str:
    return f"view-{uuid4().hex}"


@dataclass
class PlotCurveConfig:
    curve_id: str = field(default_factory=_new_curve_id)
    source_id: str = ""
    source_name: str = ""
    x_column: str = ""
    y_column: str = ""
    display_name: str = ""
    axis: str = "left"
    visible: bool = True
    color: str | None = None
    line_width: float = 2.0
    show_symbols: bool | None = None
    symbol_size: int | None = None


@dataclass
class PlotDisplayOptions:
    show_grid: bool = True
    show_legend: bool = True
    antialias: bool = True
    default_line_width: float = 2.0
    default_show_symbols: bool = False
    default_symbol_size: int = 5
    draw_mode: str = DRAW_MODE_LINE
    background_mode: str = BACKGROUND_DEFAULT
    curve_name_format: str = CURVE_NAME_FILE_Y
    legend_position: str = LEGEND_TOP_RIGHT
    nan_policy: str = NAN_POLICY_BREAK
    grid_alpha: float = 0.35
    color_scheme: str = COLOR_SCHEME_DEFAULT

    def __post_init__(self) -> None:
        self.draw_mode = normalize_draw_mode(self.draw_mode)
        self.background_mode = normalize_background_mode(self.background_mode)
        self.curve_name_format = normalize_curve_name_format(self.curve_name_format)
        self.legend_position = normalize_legend_position(self.legend_position)
        self.nan_policy = normalize_nan_policy(self.nan_policy)
        self.color_scheme = normalize_color_scheme(self.color_scheme)

    def normalized(self) -> "PlotDisplayOptions":
        return PlotDisplayOptions(
            show_grid=self.show_grid,
            show_legend=self.show_legend,
            antialias=self.antialias,
            default_line_width=self.default_line_width,
            default_show_symbols=self.default_show_symbols,
            default_symbol_size=self.default_symbol_size,
            draw_mode=self.draw_mode,
            background_mode=self.background_mode,
            curve_name_format=self.curve_name_format,
            legend_position=self.legend_position,
            nan_policy=self.nan_policy,
            grid_alpha=self.grid_alpha,
            color_scheme=self.color_scheme,
        )


@dataclass
class PlotViewConfig:
    view_id: str = field(default_factory=_new_view_id)
    title: str = "Curve Viewer"
    x_scale: str = "linear"
    left_y_scale: str = "linear"
    right_y_scale: str = "linear"
    time_mode: str = "raw"
    curves: list[PlotCurveConfig] = field(default_factory=list)
    display_options: PlotDisplayOptions = field(default_factory=PlotDisplayOptions)
