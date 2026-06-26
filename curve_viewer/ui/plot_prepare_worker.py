from __future__ import annotations

import time
import traceback
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot

from curve_viewer.core.curve_config import PlotCurveConfig, PlotDisplayOptions
from curve_viewer.core.display_downsample import (
    DownsampleConfig,
    adaptive_downsample_indices,
    build_display_mandatory_indices,
)
from curve_viewer.core.plot_enums import DRAW_MODE_POINTS, NAN_POLICY_BREAK, NAN_POLICY_CONNECT, normalize_y_axis
from curve_viewer.core.time_gap_detection import build_gap_broken_line_arrays, detect_time_gaps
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
    visible_x_range: tuple[float, float] | None = None
    pixel_width: int = 300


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
    gap_count: int = 0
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
    gap_count: int = 0
    max_gap: float = 0.0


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
        prepared = _prepare_xy_values(
            x_input,
            y_input,
            max_points=options.max_display_points,
            nan_policy=options.nan_policy,
            draw_mode=options.draw_mode,
            visible_x_range=request.visible_x_range,
            pixel_width=request.pixel_width,
        )
        if prepared is None:
            warnings.append(f"No finite data for curve: {y_column}")
            continue
        x_ds, y_ds, displayed_count, gap_count, max_gap = prepared
        displayed_point_count += displayed_count
        if gap_count:
            x_axis_metadata["gap_count"] = int(x_axis_metadata.get("gap_count", 0)) + gap_count
            x_axis_metadata["max_gap"] = max(float(x_axis_metadata.get("max_gap", 0.0)), max_gap)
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
                gap_count=gap_count,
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
        gap_count=int(x_axis_metadata.get("gap_count", 0)),
        max_gap=float(x_axis_metadata.get("max_gap", 0.0)),
    )


def _prepare_xy_values(
    x_values: np.ndarray,
    y_values: np.ndarray,
    *,
    max_points: int,
    nan_policy: str,
    draw_mode: str,
    visible_x_range: tuple[float, float] | None,
    pixel_width: int,
) -> tuple[np.ndarray, np.ndarray, int, int, float] | None:
    x_values = np.asarray(x_values, dtype=float)
    y_values = np.asarray(y_values, dtype=float)
    finite_x = np.isfinite(x_values)
    if not finite_x.any():
        return None

    if visible_x_range is None:
        x_visible_base = x_values[finite_x]
        x_min = float(np.nanmin(x_visible_base))
        x_max = float(np.nanmax(x_visible_base))
    else:
        left, right = visible_x_range
        x_min = float(min(left, right))
        x_max = float(max(left, right))

    visible_finite_x = finite_x & (x_values >= x_min) & (x_values <= x_max)
    visible_x_indices = np.flatnonzero(visible_finite_x)
    if visible_x_indices.size == 0:
        return None

    gaps = detect_time_gaps(x_values)
    gap_boundary_indices = [index for gap in gaps for index in (gap.left_index, gap.right_index)]
    mandatory = build_display_mandatory_indices(
        x_values,
        x_min=x_min,
        x_max=x_max,
        gap_indices=gap_boundary_indices,
    )

    if nan_policy == NAN_POLICY_BREAK and visible_x_indices.size <= max_points:
        display_indices = np.union1d(visible_x_indices, mandatory)
        display_indices = display_indices[
            np.isfinite(x_values[display_indices]) & (x_values[display_indices] >= x_min) & (x_values[display_indices] <= x_max)
        ]
    else:
        y_for_downsample = y_values
        if nan_policy == NAN_POLICY_CONNECT:
            finite_y = np.isfinite(y_values)
            if not (finite_x & finite_y).any():
                return None
        else:
            finite_y = np.isfinite(y_values)
            if not (visible_finite_x & finite_y).any():
                return None
        config = DownsampleConfig(enabled=True, max_points_without_downsample=max_points)
        display_indices = adaptive_downsample_indices(
            x_values,
            y_for_downsample,
            x_min=x_min,
            x_max=x_max,
            pixel_width=pixel_width,
            config=config,
            mandatory_indices=mandatory,
        )
        display_indices = display_indices[
            np.isfinite(x_values[display_indices]) & (x_values[display_indices] >= x_min) & (x_values[display_indices] <= x_max)
        ]

    if display_indices.size == 0:
        return None

    if nan_policy == NAN_POLICY_CONNECT:
        display_indices = display_indices[np.isfinite(y_values[display_indices])]
        if display_indices.size == 0:
            return None

    displayed_point_count = int(display_indices.size)
    should_break_gaps = draw_mode != DRAW_MODE_POINTS
    if should_break_gaps and gaps:
        x_display, y_display = build_gap_broken_line_arrays(x_values, y_values, display_indices, gaps)
    else:
        x_display = x_values[display_indices].copy()
        y_display = y_values[display_indices].copy()

    gap_count = len(gaps)
    max_gap = max((gap.dx for gap in gaps), default=0.0)
    return x_display, y_display, displayed_point_count, gap_count, float(max_gap)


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
