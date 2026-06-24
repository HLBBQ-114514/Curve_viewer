from __future__ import annotations

from dataclasses import dataclass, field
from uuid import uuid4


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
    curve_name_format: str = "file_y"
    legend_position: str = "top_right"
    grid_alpha: float = 0.35
    color_scheme: str = "default"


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
