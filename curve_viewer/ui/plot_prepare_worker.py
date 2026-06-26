from __future__ import annotations

import time
import traceback
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot

from curve_viewer.core.curve_config import PlotCurveConfig, PlotDisplayOptions
from curve_viewer.core.downsample import downsample_min_max
from curve_viewer.core.plot_enums import NAN_POLICY_BREAK, NAN_POLICY_CONNECT, normalize_y_axis
from curve_viewer.core.time_convert import convert_x_series_for_plot


@dataclass
class PlotPrepareRequest:
    source_id: str
    file_name: str
    dataframe: Any
    x_column: str
    y_columns: list[str]
    curve_configs: dict[str, PlotCurveConfig]
    display_options: PlotDisplayOptions
    view_id: str = ""
    request_id: str = ""
    x_range_filter: tuple[float, float] | None = None


@dataclass
class PreparedCurvePayload:
    curve_id: str
    display_name: str
    source_id: str
    file_name: str
    x_column: str
    y_column: str
    axis: str
    x_values: np.ndarray
    y_values: np.ndarray
    color: str | None
    line_width: float
    visible: bool
    raw_point_count: int
    displayed_point_count: int
    show_symbols: bool | None = None
    symbol_size: int | None = None
    name_is_custom: bool = False
    line_width_is_custom: bool = False


@dataclass
class PlotPrepareResult:
    view_id: str
    request_id: str
    curves: list[PreparedCurvePayload]
    x_axis_metadata: dict
    curve_count: int
    raw_point_count: int
    displayed_point_count: int
    elapsed_seconds: float
    warnings: list[str]


class PlotPrepareWorker(QObject):
    started = pyqtSignal()
    progress = pyqtSignal(str)
    finished = pyqtSignal(object)
    failed = pyqtSignal(str, str)
    cancelled = pyqtSignal()

    def __init__(self, request: PlotPrepareRequest) -> None:
        super().__init__()
        self.request = request
        self._cancel_requested = False

    def cancel(self) -> None:
        self._cancel_requested = True

    @pyqtSlot()
    def run(self) -> None:
        try:
            self.started.emit()
            result = prepare_plot_data(self.request, self._is_cancelled, self.progress.emit)
            if self._cancel_requested:
                self.cancelled.emit()
                return
            self.finished.emit(result)
        except _PlotPrepareCancelled:
            self.cancelled.emit()
        except Exception as exc:
            self.failed.emit(str(exc), traceback.format_exc())

    def _is_cancelled(self) -> bool:
        return self._cancel_requested


def prepare_plot_data(
    request: PlotPrepareRequest,
    is_cancelled=None,
    progress_callback=None,
) -> PlotPrepareResult:
    started_at = time.perf_counter()
    options = request.display_options.normalized()
    dataframe = request.dataframe
    warnings: list[str] = []

    _emit(progress_callback, "正在转换 X 轴...")
    _check_cancelled(is_cancelled)
    if request.x_column not in dataframe:
        raise ValueError(f"X column not found: {request.x_column}")
    x_values, x_axis_metadata = convert_x_series_for_plot(dataframe[request.x_column], options.x_axis_mode)
    warning = x_axis_metadata.get("warning")
    if warning:
        warnings.append(str(warning))
    x_range_mask = _build_x_range_mask(x_values, request.x_range_filter)
    if request.x_range_filter is not None and not x_range_mask.any():
        warnings.append("No rows in selected X range.")

    prepared_curves: list[PreparedCurvePayload] = []
    raw_point_count = 0
    displayed_point_count = 0

    for curve in request.curve_configs.values():
        y_column = curve.y_column
        _check_cancelled(is_cancelled)
        _emit(progress_callback, f"正在处理曲线：{y_column}")
        if y_column not in dataframe:
            warnings.append(f"Y column not found: {y_column}")
            continue

        y_values = np.asarray(pd.to_numeric(dataframe[y_column], errors="coerce").values, dtype=float)
        raw_length = int(min(len(x_values), len(y_values)))
        x_input = x_values[:raw_length]
        y_input = y_values[:raw_length]
        if request.x_range_filter is not None:
            mask = x_range_mask[:raw_length]
            x_input = x_input[mask]
            y_input = y_input[mask]
        raw_count = int(len(x_input))
        raw_point_count += raw_count
        prepared = _prepare_xy_values(x_input, y_input, options.max_display_points, options.nan_policy)
        if prepared is None:
            warnings.append(f"No finite data for curve: {y_column}")
            continue
        x_ds, y_ds = prepared
        displayed_count = int(len(x_ds))
        displayed_point_count += displayed_count
        prepared_curves.append(
            PreparedCurvePayload(
                curve_id=curve.curve_id,
                display_name=curve.display_name,
                source_id=curve.source_id,
                file_name=curve.source_name or request.file_name,
                x_column=curve.x_column,
                y_column=curve.y_column,
                axis=normalize_y_axis(curve.axis),
                x_values=x_ds,
                y_values=y_ds,
                color=curve.color,
                line_width=curve.line_width,
                visible=curve.visible,
                raw_point_count=raw_count,
                displayed_point_count=displayed_count,
                show_symbols=curve.show_symbols,
                symbol_size=curve.symbol_size,
                name_is_custom=curve.name_is_custom,
                line_width_is_custom=curve.line_width_is_custom,
            )
        )

    elapsed = time.perf_counter() - started_at
    return PlotPrepareResult(
        view_id=request.view_id,
        request_id=request.request_id,
        curves=prepared_curves,
        x_axis_metadata=x_axis_metadata,
        curve_count=len(prepared_curves),
        raw_point_count=raw_point_count,
        displayed_point_count=displayed_point_count,
        elapsed_seconds=elapsed,
        warnings=warnings,
    )


def _prepare_xy_values(
    x_values: np.ndarray,
    y_values: np.ndarray,
    max_points: int,
    nan_policy: str,
) -> tuple[np.ndarray, np.ndarray] | None:
    finite_x = np.isfinite(x_values)
    if nan_policy == NAN_POLICY_CONNECT:
        finite = finite_x & np.isfinite(y_values)
        x_clean = x_values[finite]
        y_clean = y_values[finite]
        if len(x_clean) == 0:
            return None
        return downsample_min_max(x_clean, y_clean, max_points=max_points)

    x_clean = x_values[finite_x]
    y_clean = y_values[finite_x]
    if len(x_clean) == 0:
        return None
    if nan_policy == NAN_POLICY_BREAK and len(x_clean) <= max_points:
        return x_clean.copy(), y_clean.copy()
    finite_y = np.isfinite(y_clean)
    if not finite_y.any():
        return None
    return downsample_min_max(x_clean[finite_y], y_clean[finite_y], max_points=max_points)


def _build_x_range_mask(x_values: np.ndarray, x_range_filter: tuple[float, float] | None) -> np.ndarray:
    if x_range_filter is None:
        return np.ones(len(x_values), dtype=bool)
    left, right = x_range_filter
    x_min = float(min(left, right))
    x_max = float(max(left, right))
    values = np.asarray(x_values, dtype=float)
    return np.isfinite(values) & (values >= x_min) & (values <= x_max)


def _check_cancelled(is_cancelled) -> None:
    if is_cancelled is not None and is_cancelled():
        raise _PlotPrepareCancelled()


def _emit(progress_callback, message: str) -> None:
    if progress_callback is not None:
        progress_callback(message)


class _PlotPrepareCancelled(Exception):
    pass
