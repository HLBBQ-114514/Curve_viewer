from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyqtgraph as pg
import pyqtgraph.exporters
from PyQt5.QtCore import QTimer, pyqtSignal
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QVBoxLayout, QWidget

from curve_viewer.core.curve_config import PlotCurveConfig, PlotDisplayOptions, PlotViewConfig
from curve_viewer.core.data_source import CurveDataSource
from curve_viewer.core.display_downsample import DownsampleConfig, build_display_mandatory_indices, downsample_indices_for_display
from curve_viewer.core.plot_enums import (
    BACKGROUND_BLACK,
    BACKGROUND_DEFAULT,
    BACKGROUND_WHITE,
    COLOR_SCHEME_HIGH_CONTRAST,
    COLOR_SCHEME_SOFT,
    DOWNSAMPLE_NONE,
    DRAW_MODE_LINE,
    DRAW_MODE_LINE_POINTS,
    DRAW_MODE_POINTS,
    LEGEND_BOTTOM_LEFT,
    LEGEND_BOTTOM_RIGHT,
    LEGEND_TOP_LEFT,
    NAN_POLICY_BREAK,
    NAN_POLICY_CONNECT,
    X_AXIS_MODE_ABSOLUTE_DATETIME,
    X_AXIS_MODE_RAW,
    Y_AXIS_LEFT,
    Y_AXIS_RIGHT,
    normalize_y_axis,
)
from curve_viewer.core.time_gap_detection import TimeGapConfig, build_gap_broken_line_arrays, detect_time_gaps
from curve_viewer.core.time_convert import convert_x_series_for_plot


DEFAULT_COLORS = [
    "#1f77b4",
    "#d62728",
    "#2ca02c",
    "#9467bd",
    "#ff7f0e",
    "#17becf",
    "#8c564b",
    "#e377c2",
]
HIGH_CONTRAST_COLORS = [
    "#000000",
    "#e41a1c",
    "#377eb8",
    "#4daf4a",
    "#984ea3",
    "#ff7f00",
    "#a65628",
    "#f781bf",
]
SOFT_COLORS = [
    "#4c78a8",
    "#f58518",
    "#54a24b",
    "#e45756",
    "#72b7b2",
    "#b279a2",
    "#ff9da6",
    "#9d755d",
]


class _CurveXAxis(pg.AxisItem):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.x_axis_mode = X_AXIS_MODE_RAW
        self.datetime_format = "%Y-%m-%d %H:%M:%S"

    def set_axis_mode(self, mode: str, datetime_format: str) -> None:
        self.x_axis_mode = mode
        self.datetime_format = datetime_format or "%Y-%m-%d %H:%M:%S"
        if mode == X_AXIS_MODE_RAW:
            self._set_auto_si_prefix(True)
        else:
            self._set_auto_si_prefix(False)
            self._clear_si_prefix()

    def _set_auto_si_prefix(self, enabled: bool) -> None:
        try:
            self.enableAutoSIPrefix(enabled)
        except AttributeError:
            self.autoSIPrefix = enabled

    def _clear_si_prefix(self) -> None:
        self.autoSIPrefixScale = 1.0
        self.labelUnitPrefix = ""
        self.labelUnits = ""
        try:
            self._updateLabel()
        except Exception:
            pass

    def set_axis_label(self, text: str) -> None:
        if self.x_axis_mode == X_AXIS_MODE_ABSOLUTE_DATETIME:
            self.setLabel(text=text or "", units="", unitPrefix="", siPrefixEnableRanges=())
            self._set_auto_si_prefix(False)
            self._clear_si_prefix()
        else:
            self.setLabel(text=text or "")

    def tickStrings(self, values, scale, spacing):  # noqa: N802 - PyQtGraph API
        if self.x_axis_mode != X_AXIS_MODE_ABSOLUTE_DATETIME:
            return super().tickStrings(values, scale, spacing)

        labels = []
        for value in values:
            try:
                labels.append(pd.Timestamp(float(value), unit="s").strftime(self.datetime_format))
            except Exception:
                labels.append("")
        return labels


class CurvePlotWidget(QWidget):
    x_range_selection_changed = pyqtSignal(object)
    x_view_range_changed = pyqtSignal(object)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.display_options = PlotDisplayOptions()
        self.curve_items: dict[str, pg.PlotDataItem] = {}
        self.curve_configs: dict[str, PlotCurveConfig] = {}
        self.curve_data: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        self.curve_axes: dict[str, str] = {}
        self._last_curve_payloads: list[dict[str, Any]] = []
        self.last_x_axis_metadata: dict[str, Any] = {}
        self._default_background_mode = BACKGROUND_DEFAULT
        self._x_range_region: pg.LinearRegionItem | None = None
        self._gap_regions: list[pg.LinearRegionItem] = []
        self._gap_region_ranges: tuple[tuple[float, float], ...] = ()
        self._suppress_view_range_signal = False
        self._range_change_timer = QTimer(self)
        self._range_change_timer.setSingleShot(True)
        self._range_change_timer.setInterval(400)
        self._range_change_timer.timeout.connect(self._emit_stable_x_view_range)

        self.x_axis = _CurveXAxis(orientation="bottom")
        self.plot_widget = pg.PlotWidget(axisItems={"bottom": self.x_axis})
        self.plot_item = self.plot_widget.getPlotItem()
        self.legend = self.plot_item.addLegend()
        self.right_viewbox = pg.ViewBox()
        self.plot_item.showAxis("right")
        self.plot_item.scene().addItem(self.right_viewbox)
        self.plot_item.getAxis("right").linkToView(self.right_viewbox)
        self.right_viewbox.setXLink(self.plot_item.vb)
        self.plot_item.vb.sigResized.connect(self._sync_right_viewbox_geometry)
        self.plot_item.vb.sigRangeChanged.connect(self._on_view_range_changed)
        self._sync_right_viewbox_geometry()
        self._update_right_axis_visibility()

        self.plot_widget.setMouseEnabled(x=True, y=True)
        self.plot_widget.getViewBox().setMouseMode(pg.ViewBox.PanMode)
        self.apply_display_options(self.display_options, refresh=False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.plot_widget)

    def clear(self) -> None:
        self.clear_plot()

    def clear_plot(self) -> None:
        self._remove_curve_items()
        self._last_curve_payloads.clear()
        self._clear_legend()
        self.clear_x_range_selection()
        self.clear_gap_regions()

    def restore_all(self) -> None:
        self.reset_view()

    def reset_view(self) -> None:
        self._suppress_view_range_signal = True
        try:
            self.plot_item.enableAutoRange(axis=pg.ViewBox.XYAxes, enable=True)
            self.right_viewbox.enableAutoRange(axis=pg.ViewBox.YAxis, enable=True)
            self.plot_item.autoRange()
            self.right_viewbox.autoRange()
        finally:
            self._suppress_view_range_signal = False

    def plot_curves(
        self,
        curve_payloads_or_source,
        view_config: PlotViewConfig | None = None,
        display_options: PlotDisplayOptions | None = None,
        preserve_view: bool = False,
        max_points: int | None = None,
    ) -> int:
        if display_options is not None:
            self.apply_display_options(display_options, refresh=False)
        elif view_config is not None:
            self.apply_display_options(view_config.display_options, refresh=False)

        if isinstance(curve_payloads_or_source, list):
            payloads = curve_payloads_or_source
            if view_config is not None:
                self.plot_item.setTitle(self._visible_title(view_config.title))
        else:
            if view_config is None:
                raise ValueError("view_config is required when plotting from a data source.")
            payloads = self._build_payloads_from_source(curve_payloads_or_source, view_config)

        self._last_curve_payloads = payloads
        return self._render_payloads(preserve_view=preserve_view, max_points=max_points)

    def plot_prepared_curves(
        self,
        result,
        display_options: PlotDisplayOptions | None = None,
        preserve_view: bool = False,
    ) -> int:
        render_reason = str((result.x_axis_metadata or {}).get("render_reason") or "")
        if render_reason == "view_range_changed" and self._update_existing_curve_data(result, preserve_view=preserve_view):
            return int(result.curve_count)

        if display_options is not None:
            self.apply_display_options(display_options, refresh=False)

        view_range = self.capture_view_range() if preserve_view else None
        self._remove_curve_items()
        self.apply_display_options(self.display_options, refresh=False)

        for payload in result.curves:
            curve = PlotCurveConfig(
                curve_id=payload.curve_id,
                source_id=payload.source_id,
                source_name=payload.file_name,
                x_column=payload.x_column,
                y_column=payload.y_column,
                axis=getattr(payload, "axis", Y_AXIS_LEFT),
                display_name=payload.display_name,
                visible=payload.visible,
                color=payload.color,
                line_width=payload.line_width,
                show_symbols=payload.show_symbols,
                symbol_size=payload.symbol_size,
                name_is_custom=payload.name_is_custom,
                line_width_is_custom=payload.line_width_is_custom,
            )
            item = self._create_plot_item(curve, payload.x_values, payload.y_values)
            item.setVisible(curve.visible)
            self._add_curve_item(item, curve)
            self.curve_items[curve.curve_id] = item
            self.curve_configs[curve.curve_id] = curve
            self.curve_axes[curve.curve_id] = curve.axis
            self.curve_data[curve.curve_id] = (payload.x_values, payload.y_values)

        self.last_x_axis_metadata = dict(result.x_axis_metadata or {})
        self._apply_x_axis_metadata(self.last_x_axis_metadata)
        self.set_gap_regions(
            self.last_x_axis_metadata.get("gap_ranges") or [],
            visible=self.display_options.show_time_gaps,
        )
        self._rebuild_legend()
        self._update_right_axis_visibility()
        if preserve_view and view_range:
            self.restore_view_range(view_range)
        else:
            self.reset_view()
        return int(result.curve_count)

    def _update_existing_curve_data(self, result, preserve_view: bool = True) -> bool:
        payloads = list(getattr(result, "curves", []) or [])
        if not payloads:
            return False
        if any(payload.curve_id not in self.curve_items for payload in payloads):
            return False
        view_range = self.capture_view_range() if preserve_view else None
        for payload in payloads:
            curve = self.curve_configs.get(payload.curve_id)
            item = self.curve_items.get(payload.curve_id)
            if curve is None or item is None:
                return False
            self._apply_item_style(item, curve, payload.x_values, payload.y_values)
            item.setVisible(curve.visible)
            self.curve_data[curve.curve_id] = (payload.x_values, payload.y_values)
        self.last_x_axis_metadata = dict(result.x_axis_metadata or {})
        self.set_gap_regions(
            self.last_x_axis_metadata.get("gap_ranges") or [],
            visible=self.display_options.show_time_gaps,
        )
        self._update_right_axis_visibility()
        if preserve_view and view_range:
            self.restore_view_range(view_range)
        return True

    def refresh_curves(self, display_options: PlotDisplayOptions | None = None, preserve_view: bool = True) -> int:
        if display_options is not None:
            self.apply_display_options(display_options, refresh=False)
        if not self._last_curve_payloads:
            self.apply_display_options(self.display_options, refresh=False)
            return 0
        return self._render_payloads(preserve_view=preserve_view)

    def apply_display_options(self, display_options: PlotDisplayOptions, refresh: bool = True) -> None:
        self.display_options = display_options.normalized()
        pg.setConfigOptions(antialias=self.display_options.antialias)
        self.set_background_mode(self.display_options.background_mode)
        self.set_plot_title(self.display_options.plot_title, self.display_options.show_title)
        self.set_axis_titles(self.display_options.x_axis_title, self.display_options.y_axis_title)
        self._apply_x_axis_metadata()
        self.set_gap_regions(
            self.last_x_axis_metadata.get("gap_ranges") or [],
            visible=self.display_options.show_time_gaps,
        )
        self.set_grid_style(self.display_options.grid_alpha)
        self.set_legend_visible(self.display_options.show_legend)
        self._apply_legend_options()
        if refresh:
            self.refresh_curves(preserve_view=True)

    def capture_view_range(self):
        view_range = self.plot_item.vb.viewRange()
        return [list(view_range[0]), list(view_range[1])]

    def restore_view_range(self, view_range) -> None:
        if not view_range:
            return
        try:
            self._suppress_view_range_signal = True
            self.plot_item.setXRange(view_range[0][0], view_range[0][1], padding=0)
            self.plot_item.setYRange(view_range[1][0], view_range[1][1], padding=0)
        except Exception:
            self.reset_view()
        finally:
            self._suppress_view_range_signal = False

    def set_background_mode(self, mode: str) -> None:
        if mode == BACKGROUND_WHITE:
            self.plot_widget.setBackground("w")
        elif mode == BACKGROUND_BLACK:
            self.plot_widget.setBackground("k")
        else:
            self.plot_widget.setBackground(None)

    def set_plot_title(self, title: str, visible: bool) -> None:
        self.plot_item.setTitle(title if visible and title else "")

    def set_axis_titles(self, x_title: str, y_title: str) -> None:
        self.x_axis.set_axis_label(x_title or "")
        self.plot_item.setLabel("left", y_title or "")

    def _apply_x_axis_metadata(self, metadata: dict[str, Any] | None = None) -> None:
        metadata = metadata or {}
        mode = str(metadata.get("x_axis_mode") or self.display_options.x_axis_mode)
        axis_display_mode = str(metadata.get("axis_display_mode") or mode)
        self.x_axis.set_axis_mode(axis_display_mode, self.display_options.datetime_display_format)
        axis_label = self.display_options.x_axis_title or str(metadata.get("axis_label") or "")
        self.x_axis.set_axis_label(axis_label)

    def set_grid_style(self, alpha: float) -> None:
        self.display_options.grid_alpha = max(0.0, min(1.0, float(alpha)))
        self.set_grid_visible(self.display_options.show_grid)

    def set_grid_visible(self, visible: bool) -> None:
        self.display_options.show_grid = visible
        alpha = self.display_options.grid_alpha if visible else 0.0
        self.plot_item.showGrid(x=visible, y=visible, alpha=alpha)

    def set_legend_visible(self, visible: bool) -> None:
        self.display_options.show_legend = visible
        self.legend.setVisible(visible)
        self._rebuild_legend()

    def set_antialias(self, enabled: bool) -> None:
        self.display_options.antialias = enabled
        pg.setConfigOptions(antialias=enabled)
        self.refresh_curves(preserve_view=True)

    def set_show_symbols(self, enabled: bool, symbol_size: int = 5) -> None:
        self.display_options.default_show_symbols = enabled
        self.display_options.default_symbol_size = symbol_size
        self.refresh_curves(preserve_view=True)

    def set_curve_visible(self, curve_id: str, visible: bool) -> None:
        config = self.curve_configs.get(curve_id)
        item = self.curve_items.get(curve_id)
        if config is None or item is None:
            return
        config.visible = visible
        item.setVisible(visible)
        self._rebuild_legend()
        self._update_right_axis_visibility()

    def update_curve_style(self, curve_id: str, style: dict) -> None:
        config = self.curve_configs.get(curve_id)
        item = self.curve_items.get(curve_id)
        data = self.curve_data.get(curve_id)
        if config is None or item is None or data is None:
            return

        if "display_name" in style:
            config.display_name = str(style["display_name"])
            config.name_is_custom = bool(style.get("name_is_custom", config.name_is_custom))
        if "line_width" in style:
            config.line_width = float(style["line_width"])
            config.line_width_is_custom = bool(style.get("line_width_is_custom", True))
        if "color" in style and style["color"]:
            config.color = str(style["color"])
        if "axis" in style:
            self.set_curve_axis(curve_id, str(style["axis"]))
            return
        if "show_symbols" in style:
            config.show_symbols = bool(style["show_symbols"])
        if "symbol_size" in style:
            config.symbol_size = int(style["symbol_size"])

        self._apply_item_style(item, config, *data)
        self._rebuild_legend()

    def set_curve_axis(self, curve_id: str, axis: str) -> None:
        config = self.curve_configs.get(curve_id)
        item = self.curve_items.get(curve_id)
        if config is None or item is None:
            return
        old_axis = normalize_y_axis(config.axis)
        new_axis = normalize_y_axis(axis)
        if old_axis == new_axis:
            return
        self._remove_item_from_axis(item, old_axis)
        config.axis = new_axis
        self.curve_axes[curve_id] = new_axis
        self._add_curve_item(item, config)
        self._update_right_axis_visibility()
        self._rebuild_legend()

    def export_png(self, path: str) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            exporter = pyqtgraph.exporters.ImageExporter(self.plot_item)
            exporter.export(str(target))
        except Exception:
            image = self.plot_widget.grab()
            if not image.save(str(target), "PNG"):
                raise RuntimeError(f"Failed to save PNG: {target}")

    def has_visible_curves(self) -> bool:
        return any(config.visible for config in self.curve_configs.values())

    def enable_x_range_selection(self, enabled: bool) -> None:
        if not enabled:
            self.clear_x_range_selection()
            return
        if self._x_range_region is None:
            x_min, x_max = self._default_x_range_selection()
            self.set_x_range_selection(x_min, x_max)
        self.x_range_selection_changed.emit(self.get_x_range_selection())

    def clear_x_range_selection(self) -> None:
        if self._x_range_region is None:
            return
        try:
            self._x_range_region.sigRegionChangeFinished.disconnect(self._on_x_range_region_changed)
        except TypeError:
            pass
        self.plot_item.removeItem(self._x_range_region)
        self._x_range_region = None
        self.x_range_selection_changed.emit(None)

    def set_gap_regions(self, gap_ranges, visible: bool = True) -> None:
        max_regions = max(0, int(getattr(self.display_options, "gap_max_regions", 50)))
        normalized_ranges: list[tuple[float, float]] = []
        if visible:
            for left, right in list(gap_ranges or [])[:max_regions]:
                try:
                    x_min = float(min(left, right))
                    x_max = float(max(left, right))
                except Exception:
                    continue
                if not np.isfinite(x_min) or not np.isfinite(x_max) or x_max <= x_min:
                    continue
                normalized_ranges.append((x_min, x_max))
        new_ranges = tuple(normalized_ranges)
        if new_ranges == self._gap_region_ranges:
            return

        self.clear_gap_regions()
        self._gap_region_ranges = new_ranges
        if not visible:
            return
        for x_min, x_max in new_ranges:
            region = pg.LinearRegionItem(
                values=(x_min, x_max),
                orientation=pg.LinearRegionItem.Vertical,
                movable=False,
                brush=pg.mkBrush(255, 170, 0, 45),
            )
            region.setZValue(-20)
            self.plot_item.addItem(region)
            self._gap_regions.append(region)

    def clear_gap_regions(self) -> None:
        for region in list(self._gap_regions):
            try:
                self.plot_item.removeItem(region)
            except Exception:
                pass
        self._gap_regions.clear()
        self._gap_region_ranges = ()

    def get_x_range_selection(self) -> tuple[float, float] | None:
        if self._x_range_region is None:
            return None
        left, right = self._x_range_region.getRegion()
        x_min = float(min(left, right))
        x_max = float(max(left, right))
        return x_min, x_max

    def set_x_range_selection(self, x_min: float, x_max: float) -> None:
        left = float(min(x_min, x_max))
        right = float(max(x_min, x_max))
        if self._x_range_region is None:
            self._x_range_region = pg.LinearRegionItem(
                values=(left, right),
                orientation=pg.LinearRegionItem.Vertical,
                movable=True,
            )
            self._x_range_region.setZValue(100)
            self._x_range_region.sigRegionChangeFinished.connect(self._on_x_range_region_changed)
            self.plot_item.addItem(self._x_range_region)
        else:
            self._x_range_region.setRegion((left, right))
        self.x_range_selection_changed.emit((left, right))

    def _on_x_range_region_changed(self) -> None:
        self.x_range_selection_changed.emit(self.get_x_range_selection())

    def _on_view_range_changed(self, *args) -> None:
        return

    def _emit_stable_x_view_range(self) -> None:
        return

    def _default_x_range_selection(self) -> tuple[float, float]:
        x_values: list[np.ndarray] = []
        for x_data, _ in self.curve_data.values():
            finite = np.asarray(x_data, dtype=float)
            finite = finite[np.isfinite(finite)]
            if finite.size:
                x_values.append(finite)
        if x_values:
            values = np.concatenate(x_values)
            x_min = float(np.nanmin(values))
            x_max = float(np.nanmax(values))
        else:
            view_range = self.capture_view_range()
            x_min, x_max = float(view_range[0][0]), float(view_range[0][1])
        if not np.isfinite(x_min) or not np.isfinite(x_max) or x_min == x_max:
            x_min, x_max = 0.0, 1.0
        width = x_max - x_min
        return x_min + width * 0.25, x_max - width * 0.25

    def _build_payloads_from_source(self, data_source: CurveDataSource, view_config: PlotViewConfig) -> list[dict[str, Any]]:
        payloads: list[dict[str, Any]] = []
        for curve in view_config.curves:
            if curve.x_column not in data_source.dataframe or curve.y_column not in data_source.dataframe:
                continue
            y_values = np.asarray(pd.to_numeric(data_source.dataframe[curve.y_column], errors="coerce").values, dtype=float)
            payloads.append(
                {
                    "curve": curve,
                    "x_raw_series": data_source.dataframe[curve.x_column],
                    "y_values": y_values,
                }
            )
        return payloads

    def _render_payloads(self, preserve_view: bool = False, max_points: int | None = None) -> int:
        view_range = self.capture_view_range() if preserve_view else None
        self._remove_curve_items()
        self.apply_display_options(self.display_options, refresh=False)

        drawn_count = 0
        first_axis_metadata: dict[str, Any] | None = None
        point_limit = max_points or self.display_options.max_display_points
        for index, payload in enumerate(self._last_curve_payloads):
            curve: PlotCurveConfig = payload["curve"]
            if not curve.color:
                curve.color = self._color_for_index(index)
            if not curve.line_width_is_custom:
                curve.line_width = self.display_options.default_line_width
            curve.show_symbols = self._curve_should_show_symbols()
            curve.symbol_size = self.display_options.default_symbol_size

            prepared = self._prepare_payload_data(payload, point_limit)
            if prepared is None:
                continue
            x_ds, y_ds, axis_metadata = prepared
            if first_axis_metadata is None:
                first_axis_metadata = axis_metadata

            curve.axis = normalize_y_axis(curve.axis)
            item = self._create_plot_item(curve, x_ds, y_ds)
            item.setVisible(curve.visible)
            self._add_curve_item(item, curve)
            self.curve_items[curve.curve_id] = item
            self.curve_configs[curve.curve_id] = curve
            self.curve_axes[curve.curve_id] = curve.axis
            self.curve_data[curve.curve_id] = (x_ds, y_ds)
            drawn_count += 1

        self.last_x_axis_metadata = first_axis_metadata or {}
        self._apply_x_axis_metadata(first_axis_metadata)
        self._rebuild_legend()
        self._update_right_axis_visibility()
        if preserve_view and view_range:
            self.restore_view_range(view_range)
        else:
            self.reset_view()
        return drawn_count

    def _prepare_payload_data(self, payload: dict[str, Any], max_points: int) -> tuple[np.ndarray, np.ndarray, dict[str, Any]] | None:
        if "x_raw_series" in payload:
            x_values, axis_metadata = convert_x_series_for_plot(payload["x_raw_series"], self.display_options.x_axis_mode)
        else:
            x_values = np.asarray(payload["x_values"], dtype=float)
            axis_metadata = {
                "is_datetime": False,
                "x_axis_mode": X_AXIS_MODE_RAW,
                "axis_label": self.display_options.x_axis_title or "X",
                "unit": "",
                "datetime_origin": "",
                "warning": "",
            }
        y_values = np.asarray(payload["y_values"], dtype=float)
        finite_x = np.isfinite(x_values)
        if not finite_x.any():
            return None

        try:
            view_range = self.capture_view_range()
            x_min, x_max = float(view_range[0][0]), float(view_range[0][1])
            if not np.isfinite(x_min) or not np.isfinite(x_max) or x_max <= x_min:
                raise ValueError
        except Exception:
            finite_values = x_values[finite_x]
            x_min, x_max = float(np.nanmin(finite_values)), float(np.nanmax(finite_values))

        left, right = min(x_min, x_max), max(x_min, x_max)
        visible_finite_x = finite_x & (x_values >= left) & (x_values <= right)
        visible_x_indices = np.flatnonzero(visible_finite_x)
        if visible_x_indices.size == 0:
            return None

        min_gap_seconds = None if self.display_options.x_axis_mode == X_AXIS_MODE_RAW else self.display_options.gap_min_seconds
        gaps = detect_time_gaps(
            x_values,
            config=TimeGapConfig(
                enabled=self.display_options.show_time_gaps,
                factor=self.display_options.gap_factor,
                min_gap_seconds=min_gap_seconds,
                max_regions=self.display_options.gap_max_regions,
            ),
        )
        gap_boundary_indices = [index for gap in gaps for index in (gap.left_index, gap.right_index)]
        mandatory = build_display_mandatory_indices(
            x_values,
            x_min=left,
            x_max=right,
            gap_indices=gap_boundary_indices,
        )
        pixel_width = max(1, int(self.plot_item.vb.width()))

        if self.display_options.downsample_method == DOWNSAMPLE_NONE:
            display_indices = np.union1d(visible_x_indices, mandatory)
            if self.display_options.nan_policy == NAN_POLICY_CONNECT:
                display_indices = display_indices[np.isfinite(y_values[display_indices])]
        elif self.display_options.nan_policy == NAN_POLICY_CONNECT:
            if not (visible_finite_x & np.isfinite(y_values)).any():
                return None
            display_indices = downsample_indices_for_display(
                x_values,
                y_values,
                x_min=left,
                x_max=right,
                pixel_width=pixel_width,
                max_points=max_points,
                method=self.display_options.downsample_method,
                config=DownsampleConfig(max_points_without_downsample=max_points),
                mandatory_indices=mandatory,
            )
            display_indices = display_indices[np.isfinite(y_values[display_indices])]
        elif visible_x_indices.size <= max_points:
            display_indices = np.union1d(visible_x_indices, mandatory)
        else:
            if not (visible_finite_x & np.isfinite(y_values)).any():
                return None
            display_indices = downsample_indices_for_display(
                x_values,
                y_values,
                x_min=left,
                x_max=right,
                pixel_width=pixel_width,
                max_points=max_points,
                method=self.display_options.downsample_method,
                config=DownsampleConfig(max_points_without_downsample=max_points),
                mandatory_indices=mandatory,
            )

        display_indices = display_indices[
            np.isfinite(x_values[display_indices])
            & (x_values[display_indices] >= left)
            & (x_values[display_indices] <= right)
        ]
        if display_indices.size == 0:
            return None

        if self.display_options.draw_mode != DRAW_MODE_POINTS and gaps:
            x_ds, y_ds = build_gap_broken_line_arrays(x_values, y_values, display_indices, gaps)
        else:
            x_ds = x_values[display_indices].copy()
            y_ds = y_values[display_indices].copy()
        return x_ds, y_ds, axis_metadata

    def _remove_curve_items(self) -> None:
        for curve_id, item in list(self.curve_items.items()):
            self._remove_item_from_axis(item, self.curve_axes.get(curve_id, Y_AXIS_LEFT))
        self.curve_items.clear()
        self.curve_configs.clear()
        self.curve_data.clear()
        self.curve_axes.clear()
        self._update_right_axis_visibility()

    def _add_curve_item(self, item: pg.PlotDataItem, curve: PlotCurveConfig) -> None:
        axis = normalize_y_axis(curve.axis)
        curve.axis = axis
        if axis == Y_AXIS_RIGHT:
            self.right_viewbox.addItem(item)
        else:
            self.plot_item.addItem(item)

    def _remove_item_from_axis(self, item: pg.PlotDataItem, axis: str) -> None:
        try:
            if normalize_y_axis(axis) == Y_AXIS_RIGHT:
                self.right_viewbox.removeItem(item)
            else:
                self.plot_item.removeItem(item)
        except Exception:
            for container in (self.plot_item, self.right_viewbox):
                try:
                    container.removeItem(item)
                except Exception:
                    pass

    def _update_right_axis_visibility(self) -> None:
        visible = any(
            normalize_y_axis(config.axis) == Y_AXIS_RIGHT and config.visible
            for config in self.curve_configs.values()
        )
        self.plot_item.showAxis("right", visible)
        self.right_viewbox.setVisible(visible)
        if visible:
            self._sync_right_viewbox_geometry()
            self.right_viewbox.enableAutoRange(axis=pg.ViewBox.YAxis, enable=True)
            self.right_viewbox.autoRange()

    def _sync_right_viewbox_geometry(self) -> None:
        self.right_viewbox.setGeometry(self.plot_item.vb.sceneBoundingRect())
        self.right_viewbox.linkedViewChanged(self.plot_item.vb, self.right_viewbox.XAxis)

    def _create_plot_item(self, curve: PlotCurveConfig, x_values: np.ndarray, y_values: np.ndarray) -> pg.PlotDataItem:
        item = pg.PlotDataItem()
        self._apply_item_style(item, curve, x_values, y_values)
        return item

    def _apply_item_style(
        self,
        item: pg.PlotDataItem,
        curve: PlotCurveConfig,
        x_values: np.ndarray,
        y_values: np.ndarray,
    ) -> None:
        color = curve.color or DEFAULT_COLORS[0]
        line_width = curve.line_width or self.display_options.default_line_width
        show_line = self.display_options.draw_mode in {DRAW_MODE_LINE, DRAW_MODE_LINE_POINTS}
        show_symbols = self.display_options.draw_mode in {DRAW_MODE_POINTS, DRAW_MODE_LINE_POINTS}
        pen = pg.mkPen(color=color, width=line_width) if show_line else None
        item.setData(
            x_values,
            y_values,
            pen=pen,
            symbol="o" if show_symbols else None,
            symbolSize=self.display_options.default_symbol_size if show_symbols else None,
            symbolBrush=color if show_symbols else None,
            symbolPen=pg.mkPen(color=color, width=1) if show_symbols else None,
            name=curve.display_name,
        )

    def _curve_should_show_symbols(self) -> bool:
        return self.display_options.draw_mode in {DRAW_MODE_POINTS, DRAW_MODE_LINE_POINTS}

    def _clear_legend(self) -> None:
        try:
            self.legend.clear()
        except AttributeError:
            self.legend = self.plot_item.addLegend()
        self.legend.setVisible(self.display_options.show_legend)

    def _rebuild_legend(self) -> None:
        self._clear_legend()
        self._apply_legend_options()
        if not self.display_options.show_legend:
            return
        for curve_id, item in self.curve_items.items():
            config = self.curve_configs.get(curve_id)
            if config is not None and config.visible:
                self.legend.addItem(item, config.display_name or config.y_column)

    def _apply_legend_options(self) -> None:
        self.legend.setVisible(self.display_options.show_legend)
        try:
            self.legend.setLabelTextSize(f"{self.display_options.legend_font_size}pt")
        except Exception:
            pass
        try:
            self.legend.anchor(*self._legend_anchor())
        except Exception:
            pass

    def _legend_anchor(self):
        if self.display_options.legend_position == LEGEND_TOP_LEFT:
            return (0, 0), (0, 0), (10, 10)
        if self.display_options.legend_position == LEGEND_BOTTOM_RIGHT:
            return (1, 1), (1, 1), (-10, -10)
        if self.display_options.legend_position == LEGEND_BOTTOM_LEFT:
            return (0, 1), (0, 1), (10, -10)
        return (1, 0), (1, 0), (-10, 10)

    def _color_for_index(self, index: int) -> str:
        if self.display_options.color_scheme == COLOR_SCHEME_HIGH_CONTRAST:
            colors = HIGH_CONTRAST_COLORS
        elif self.display_options.color_scheme == COLOR_SCHEME_SOFT:
            colors = SOFT_COLORS
        else:
            colors = DEFAULT_COLORS
        return colors[index % len(colors)]

    def _visible_title(self, fallback: str) -> str:
        if self.display_options.show_title:
            return self.display_options.plot_title or fallback
        return ""
