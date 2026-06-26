from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4

from curve_viewer.core.plot_enums import (
    BACKGROUND_DEFAULT,
    COLOR_SCHEME_DEFAULT,
    DOWNSAMPLE_MIN_MAX,
    CURVE_NAME_FILE_Y,
    DRAW_MODE_LINE,
    LEGEND_TOP_RIGHT,
    NAN_POLICY_BREAK,
    X_AXIS_MODE_RAW,
    Y_AXIS_LEFT,
    normalize_background_mode,
    normalize_color_scheme,
    normalize_curve_name_format,
    normalize_downsample_method,
    normalize_draw_mode,
    normalize_legend_position,
    normalize_nan_policy,
    normalize_x_axis_mode,
    normalize_y_axis,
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
    axis: str = Y_AXIS_LEFT
    visible: bool = True
    color: str | None = None
    line_width: float = 2.0
    show_symbols: bool | None = None
    symbol_size: int | None = None
    name_is_custom: bool = False
    line_width_is_custom: bool = False

    def __post_init__(self) -> None:
        self.axis = normalize_y_axis(self.axis)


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
    show_title: bool = False
    plot_title: str = ""
    x_axis_title: str = ""
    y_axis_title: str = ""
    x_axis_mode: str = X_AXIS_MODE_RAW
    datetime_display_format: str = "%Y-%m-%d %H:%M:%S"
    curve_name_format: str = CURVE_NAME_FILE_Y
    legend_position: str = LEGEND_TOP_RIGHT
    legend_font_size: int = 10
    nan_policy: str = NAN_POLICY_BREAK
    max_display_points: int = 5000
    downsample_method: str = DOWNSAMPLE_MIN_MAX
    grid_alpha: float = 0.35
    color_scheme: str = COLOR_SCHEME_DEFAULT
    show_time_gaps: bool = True
    gap_factor: float = 10.0
    gap_min_seconds: float = 60.0
    gap_max_regions: int = 50

    def __post_init__(self) -> None:
        self.default_line_width = _clamp_float(self.default_line_width, 1.0, 6.0)
        self.default_symbol_size = _clamp_int(self.default_symbol_size, 1, 12)
        self.grid_alpha = _clamp_float(self.grid_alpha, 0.0, 1.0)
        self.legend_font_size = _clamp_int(self.legend_font_size, 8, 16)
        self.max_display_points = _clamp_int(self.max_display_points, 1000, 200000)
        self.gap_factor = _clamp_float(self.gap_factor, 2.0, 100.0)
        self.gap_min_seconds = _clamp_float(self.gap_min_seconds, 0.0, 86400.0)
        self.gap_max_regions = _clamp_int(self.gap_max_regions, 0, 1000)
        self.draw_mode = normalize_draw_mode(self.draw_mode)
        self.background_mode = normalize_background_mode(self.background_mode)
        self.curve_name_format = normalize_curve_name_format(self.curve_name_format)
        self.legend_position = normalize_legend_position(self.legend_position)
        self.nan_policy = normalize_nan_policy(self.nan_policy)
        self.color_scheme = normalize_color_scheme(self.color_scheme)
        self.x_axis_mode = normalize_x_axis_mode(self.x_axis_mode)
        self.downsample_method = normalize_downsample_method(self.downsample_method)
        self.default_show_symbols = self.draw_mode != DRAW_MODE_LINE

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
            show_title=self.show_title,
            plot_title=self.plot_title,
            x_axis_title=self.x_axis_title,
            y_axis_title=self.y_axis_title,
            x_axis_mode=self.x_axis_mode,
            datetime_display_format=self.datetime_display_format,
            curve_name_format=self.curve_name_format,
            legend_position=self.legend_position,
            legend_font_size=self.legend_font_size,
            nan_policy=self.nan_policy,
            max_display_points=self.max_display_points,
            downsample_method=self.downsample_method,
            grid_alpha=self.grid_alpha,
            color_scheme=self.color_scheme,
            show_time_gaps=self.show_time_gaps,
            gap_factor=self.gap_factor,
            gap_min_seconds=self.gap_min_seconds,
            gap_max_regions=self.gap_max_regions,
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


def _clamp_float(value: object, minimum: float, maximum: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = minimum
    return max(minimum, min(maximum, number))


def _clamp_int(value: object, minimum: int, maximum: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = minimum
    return max(minimum, min(maximum, number))
