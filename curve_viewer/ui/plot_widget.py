from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pyqtgraph as pg
import pyqtgraph.exporters
from PyQt5.QtWidgets import QVBoxLayout, QWidget

from curve_viewer.core.curve_config import PlotCurveConfig, PlotDisplayOptions, PlotViewConfig
from curve_viewer.core.data_source import CurveDataSource
from curve_viewer.core.downsample import downsample_min_max
from curve_viewer.core.time_convert import try_parse_datetime_series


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


class CurvePlotWidget(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.display_options = PlotDisplayOptions()
        self.curve_items: dict[str, pg.PlotDataItem] = {}
        self.curve_configs: dict[str, PlotCurveConfig] = {}
        self.curve_data: dict[str, tuple[np.ndarray, np.ndarray]] = {}

        self.plot_widget = pg.PlotWidget()
        self.plot_item = self.plot_widget.getPlotItem()
        self.legend = self.plot_item.addLegend()

        self.plot_item.setLabel("bottom", "X")
        self.plot_item.setLabel("left", "Y")
        self.plot_widget.setMouseEnabled(x=True, y=True)
        self.plot_widget.getViewBox().setMouseMode(pg.ViewBox.PanMode)
        self.apply_display_options(self.display_options)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.plot_widget)

    def clear(self) -> None:
        self.clear_plot()

    def clear_plot(self) -> None:
        for item in list(self.curve_items.values()):
            self.plot_item.removeItem(item)
        self.curve_items.clear()
        self.curve_configs.clear()
        self.curve_data.clear()
        self._clear_legend()

    def restore_all(self) -> None:
        self.reset_view()

    def reset_view(self) -> None:
        self.plot_item.enableAutoRange(axis=pg.ViewBox.XYAxes, enable=True)
        self.plot_item.autoRange()

    def plot_curves(
        self,
        data_source: CurveDataSource,
        view_config: PlotViewConfig,
        display_options: PlotDisplayOptions | None = None,
        max_points: int = 5000,
    ) -> int:
        if display_options is not None:
            self.apply_display_options(display_options)
        else:
            self.apply_display_options(view_config.display_options)

        self.clear_plot()
        self.plot_item.setTitle(view_config.title)

        drawn_count = 0
        for index, curve in enumerate(view_config.curves):
            if curve.x_column not in data_source.dataframe or curve.y_column not in data_source.dataframe:
                continue

            prepared = self._prepare_curve_data(data_source, curve, max_points)
            if prepared is None:
                continue

            x_ds, y_ds = prepared
            color = curve.color or DEFAULT_COLORS[index % len(DEFAULT_COLORS)]
            curve.color = color
            if curve.line_width <= 0:
                curve.line_width = self.display_options.default_line_width
            if curve.show_symbols is None:
                curve.show_symbols = self.display_options.default_show_symbols
            if curve.symbol_size is None:
                curve.symbol_size = self.display_options.default_symbol_size

            item = self._create_plot_item(curve, x_ds, y_ds)
            item.setVisible(curve.visible)
            self.plot_item.addItem(item)
            self.curve_items[curve.curve_id] = item
            self.curve_configs[curve.curve_id] = replace(curve)
            self.curve_data[curve.curve_id] = (x_ds, y_ds)
            drawn_count += 1

        self._rebuild_legend()
        self.reset_view()
        return drawn_count

    def set_curve_visible(self, curve_id: str, visible: bool) -> None:
        config = self.curve_configs.get(curve_id)
        item = self.curve_items.get(curve_id)
        if config is None or item is None:
            return
        config.visible = visible
        item.setVisible(visible)
        self._rebuild_legend()

    def update_curve_style(self, curve_id: str, style: dict) -> None:
        config = self.curve_configs.get(curve_id)
        item = self.curve_items.get(curve_id)
        data = self.curve_data.get(curve_id)
        if config is None or item is None or data is None:
            return

        if "display_name" in style:
            config.display_name = str(style["display_name"])
        if "line_width" in style:
            config.line_width = float(style["line_width"])
        if "color" in style and style["color"]:
            config.color = str(style["color"])
        if "show_symbols" in style:
            config.show_symbols = bool(style["show_symbols"])
        if "symbol_size" in style:
            config.symbol_size = int(style["symbol_size"])

        self._apply_item_style(item, config, *data)
        self._rebuild_legend()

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
        for curve_id, item in self.curve_items.items():
            config = self.curve_configs[curve_id]
            x_values, y_values = self.curve_data[curve_id]
            self._apply_item_style(item, config, x_values, y_values)

    def set_show_symbols(self, enabled: bool, symbol_size: int = 5) -> None:
        self.display_options.default_show_symbols = enabled
        self.display_options.default_symbol_size = symbol_size
        for curve_id, item in self.curve_items.items():
            config = self.curve_configs[curve_id]
            config.show_symbols = enabled
            config.symbol_size = symbol_size
            x_values, y_values = self.curve_data[curve_id]
            self._apply_item_style(item, config, x_values, y_values)
        self._rebuild_legend()

    def apply_display_options(self, display_options: PlotDisplayOptions) -> None:
        self.display_options = display_options.normalized()
        pg.setConfigOptions(antialias=self.display_options.antialias)
        self.set_grid_visible(self.display_options.show_grid)
        self.legend.setVisible(self.display_options.show_legend)
        for curve_id, item in self.curve_items.items():
            config = self.curve_configs[curve_id]
            if config.show_symbols is None:
                config.show_symbols = self.display_options.default_show_symbols
            if config.symbol_size is None:
                config.symbol_size = self.display_options.default_symbol_size
            x_values, y_values = self.curve_data[curve_id]
            self._apply_item_style(item, config, x_values, y_values)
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

    def _prepare_curve_data(
        self,
        data_source: CurveDataSource,
        curve: PlotCurveConfig,
        max_points: int,
    ) -> tuple[np.ndarray, np.ndarray] | None:
        x_series = data_source.dataframe[curve.x_column]
        y_series = pd.to_numeric(data_source.dataframe[curve.y_column], errors="coerce")
        x_values = self._series_to_plot_x(x_series)
        y_values = np.asarray(y_series.values, dtype=float)
        x_ds, y_ds = downsample_min_max(x_values, y_values, max_points=max_points)
        if len(x_ds) == 0:
            return None
        return x_ds, y_ds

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
        show_symbols = self.display_options.default_show_symbols if curve.show_symbols is None else curve.show_symbols
        symbol_size = curve.symbol_size or self.display_options.default_symbol_size
        pen = pg.mkPen(color=color, width=line_width)
        item.setData(
            x_values,
            y_values,
            pen=pen,
            symbol="o" if show_symbols else None,
            symbolSize=symbol_size if show_symbols else None,
            symbolBrush=color if show_symbols else None,
            symbolPen=pg.mkPen(color=color, width=1) if show_symbols else None,
            name=curve.display_name,
        )

    def _clear_legend(self) -> None:
        try:
            self.legend.clear()
        except AttributeError:
            self.legend = self.plot_item.addLegend()
        self.legend.setVisible(self.display_options.show_legend)

    def _rebuild_legend(self) -> None:
        self._clear_legend()
        if not self.display_options.show_legend:
            return
        for curve_id, item in self.curve_items.items():
            config = self.curve_configs.get(curve_id)
            if config is not None and config.visible:
                self.legend.addItem(item, config.display_name or config.y_column)

    def _series_to_plot_x(self, series: pd.Series) -> np.ndarray:
        numeric_values = pd.to_numeric(series, errors="coerce")
        numeric_ratio = float(numeric_values.notna().mean()) if len(series) else 0.0
        if numeric_ratio >= 0.8:
            return np.asarray(numeric_values.values, dtype=float)

        parsed_datetime = try_parse_datetime_series(series)
        valid_mask = parsed_datetime.notna()
        datetime_ratio = float(valid_mask.mean()) if len(series) else 0.0
        if datetime_ratio >= 0.8:
            x_values = np.full(len(parsed_datetime), np.nan, dtype=float)
            x_values[np.asarray(valid_mask.values, dtype=bool)] = (
                np.asarray(parsed_datetime.loc[valid_mask].astype("int64").values, dtype=float)
                / 1_000_000_000.0
            )
            return x_values

        return np.asarray(numeric_values.values, dtype=float)
