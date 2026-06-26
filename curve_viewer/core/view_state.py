from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field, replace

from curve_viewer.core.curve_config import PlotCurveConfig, PlotDisplayOptions, PlotViewConfig
from curve_viewer.core.plot_enums import X_AXIS_MODE_RAW, normalize_x_axis_mode


@dataclass
class PlotViewState:
    """Lightweight state for one plot tab.

    This object stores only configuration and references. It must not contain
    DataFrame objects, downsampled arrays, Qt widgets, or pyqtgraph items.
    """

    view_id: str
    title: str
    source_id: str | None = None
    x_column: str = ""
    y_columns: list[str] = field(default_factory=list)
    display_options: PlotDisplayOptions = field(default_factory=PlotDisplayOptions)
    curve_configs: dict[str, PlotCurveConfig] = field(default_factory=dict)
    x_range_selection_enabled: bool = False
    x_range_selection: tuple[float, float] | None = None
    x_range_filter: tuple[float, float] | None = None
    x_range_axis_mode: str = X_AXIS_MODE_RAW
    view_range: object | None = None
    dirty: bool = False
    latest_request_id: str = ""

    def __post_init__(self) -> None:
        self.display_options = self.display_options.normalized()
        self.x_range_axis_mode = normalize_x_axis_mode(self.x_range_axis_mode)
        self.curve_configs = {str(key): value for key, value in self.curve_configs.items()}
        if self.x_range_selection is not None:
            self.x_range_selection = _ordered_range(self.x_range_selection)
        if self.x_range_filter is not None:
            self.x_range_filter = _ordered_range(self.x_range_filter)

    @classmethod
    def from_view_config(
        cls,
        view_config: PlotViewConfig,
        display_options: PlotDisplayOptions | None = None,
        title: str | None = None,
    ) -> "PlotViewState":
        options = (display_options or view_config.display_options).normalized()
        curves = {curve.curve_id: curve for curve in view_config.curves}
        source_id = view_config.curves[0].source_id if view_config.curves else None
        x_column = view_config.curves[0].x_column if view_config.curves else ""
        y_columns = [curve.y_column for curve in view_config.curves]
        return cls(
            view_id=view_config.view_id,
            title=title or view_config.title,
            source_id=source_id,
            x_column=x_column,
            y_columns=y_columns,
            display_options=options,
            curve_configs=curves,
            dirty=bool(curves),
        )

    def to_view_config(self) -> PlotViewConfig | None:
        if not self.curve_configs:
            return None
        return PlotViewConfig(
            view_id=self.view_id,
            title=self.title,
            curves=list(self.curve_configs.values()),
            display_options=replace(self.display_options),
        )

    def set_view_config(self, view_config: PlotViewConfig | None) -> None:
        if view_config is None:
            self.source_id = None
            self.x_column = ""
            self.y_columns = []
            self.curve_configs.clear()
            self.x_range_selection_enabled = False
            self.x_range_selection = None
            self.x_range_filter = None
            self.x_range_axis_mode = self.display_options.x_axis_mode
            self.dirty = False
            self.latest_request_id = ""
            return

        view_config.view_id = self.view_id
        self.title = view_config.title or self.title
        self.display_options = self.display_options.normalized()
        self.curve_configs = {curve.curve_id: curve for curve in view_config.curves}
        if view_config.curves:
            first_curve = view_config.curves[0]
            self.source_id = first_curve.source_id
            self.x_column = first_curve.x_column
            self.y_columns = [curve.y_column for curve in view_config.curves]
        else:
            self.source_id = None
            self.x_column = ""
            self.y_columns = []
        self.dirty = bool(view_config.curves)

    def clone_for_new_view(self, new_view_id: str, title: str) -> "PlotViewState":
        cloned = deepcopy(self)
        cloned.view_id = new_view_id
        cloned.title = title
        cloned.latest_request_id = ""
        cloned.dirty = True
        return cloned

    def clone_with_x_range(
        self,
        new_view_id: str,
        title: str,
        x_range_filter: tuple[float, float],
        axis_mode: str,
    ) -> "PlotViewState":
        cloned = self.clone_for_new_view(new_view_id, title)
        cloned.x_range_filter = _ordered_range(x_range_filter)
        cloned.x_range_axis_mode = normalize_x_axis_mode(axis_mode)
        cloned.x_range_selection_enabled = False
        cloned.x_range_selection = None
        return cloned


def _ordered_range(values: tuple[float, float]) -> tuple[float, float]:
    left, right = values
    return (float(min(left, right)), float(max(left, right)))
