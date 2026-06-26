from __future__ import annotations

import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot

from curve_viewer.core.time_convert import convert_x_series_for_plot, try_parse_datetime_series
from curve_viewer.core.plot_enums import X_AXIS_MODE_ABSOLUTE_DATETIME, normalize_x_axis_mode


EXCEL_MAX_ROWS = 1_048_576


@dataclass
class ExportRequest:
    file_path: str
    file_type: str
    source_id: str
    file_name: str
    dataframe: Any
    x_column: str
    y_columns: list[str]
    x_axis_mode: str
    x_range_filter: tuple[float, float] | None
    csv_encoding: str = "utf-8-sig"


class ExportWorker(QObject):
    started = pyqtSignal(str)
    progress = pyqtSignal(str)
    finished = pyqtSignal(str, int, int)
    failed = pyqtSignal(str, str)
    cancelled = pyqtSignal()

    def __init__(self, request: ExportRequest) -> None:
        super().__init__()
        self.request = request
        self._cancel_requested = False

    def cancel(self) -> None:
        self._cancel_requested = True

    @pyqtSlot()
    def run(self) -> None:
        output_path = Path(self.request.file_path)
        try:
            self.started.emit(str(output_path))
            self.progress.emit("Preparing export data...")
            dataframe = build_export_dataframe(self.request, self._is_cancelled)
            self._check_cancelled()

            file_type = self.request.file_type.lower()
            output_path.parent.mkdir(parents=True, exist_ok=True)
            if file_type == "csv":
                self.progress.emit("Writing CSV...")
                dataframe.to_csv(output_path, index=False, encoding=self.request.csv_encoding)
            elif file_type in {"xlsx", "excel"}:
                ensure_excel_row_limit(len(dataframe))
                self.progress.emit("Writing Excel...")
                sheet_name = sanitize_excel_sheet_name(Path(self.request.file_name).stem or "Export")
                dataframe.to_excel(output_path, index=False, sheet_name=sheet_name)
            else:
                raise ValueError(f"Unsupported export type: {self.request.file_type}")

            self._check_cancelled()
            self.finished.emit(str(output_path), int(len(dataframe)), int(len(dataframe.columns)))
        except _ExportCancelled:
            _remove_partial_file(output_path)
            self.cancelled.emit()
        except Exception as exc:
            self.failed.emit(str(exc), traceback.format_exc())

    def _is_cancelled(self) -> bool:
        return self._cancel_requested

    def _check_cancelled(self) -> None:
        if self._cancel_requested:
            raise _ExportCancelled()


def build_export_dataframe(request: ExportRequest, is_cancelled=None) -> pd.DataFrame:
    dataframe = request.dataframe
    if request.x_column not in dataframe:
        raise ValueError(f"X column not found: {request.x_column}")

    y_columns = _unique_existing_columns(request.y_columns, dataframe)
    if not y_columns:
        raise ValueError("No visible Y columns to export.")

    mode = normalize_x_axis_mode(request.x_axis_mode)
    x_values, _ = convert_x_series_for_plot(dataframe[request.x_column], mode)
    mask = _build_x_range_mask(x_values, request.x_range_filter)
    if request.x_range_filter is not None and not mask.any():
        raise ValueError("No rows in selected X range.")

    _check_cancelled(is_cancelled)
    export_columns = [request.x_column] + [column for column in y_columns if column != request.x_column]
    result = dataframe.loc[mask, export_columns].copy()
    result.insert(1, "_plot_x", _plot_x_for_export(dataframe[request.x_column], x_values, mode)[mask])
    _check_cancelled(is_cancelled)
    return result


def _plot_x_for_export(series: pd.Series, x_values: np.ndarray, x_axis_mode: str) -> np.ndarray:
    if normalize_x_axis_mode(x_axis_mode) == X_AXIS_MODE_ABSOLUTE_DATETIME:
        parsed = try_parse_datetime_series(series)
        formatted = parsed.dt.strftime("%Y-%m-%d %H:%M:%S")
        return formatted.where(parsed.notna(), "").to_numpy(dtype=object)
    return np.asarray(x_values, dtype=float)


def _build_x_range_mask(x_values: np.ndarray, x_range_filter: tuple[float, float] | None) -> np.ndarray:
    values = np.asarray(x_values, dtype=float)
    finite = np.isfinite(values)
    if x_range_filter is None:
        return finite
    left, right = x_range_filter
    x_min = float(min(left, right))
    x_max = float(max(left, right))
    return finite & (values >= x_min) & (values <= x_max)


def _unique_existing_columns(columns: list[str], dataframe: pd.DataFrame) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for column in columns:
        if column in dataframe and column not in seen:
            result.append(column)
            seen.add(column)
    return result


def sanitize_excel_sheet_name(name: str) -> str:
    cleaned = "".join("_" if character in r":\/?*[]" else character for character in str(name))
    cleaned = cleaned.strip() or "Export"
    return cleaned[:31]


def ensure_excel_row_limit(row_count: int) -> None:
    if int(row_count) > EXCEL_MAX_ROWS:
        raise ValueError(
            f"Excel export supports at most {EXCEL_MAX_ROWS} rows; "
            f"current export has {int(row_count)} rows. Please export CSV instead."
        )


def _remove_partial_file(path: Path) -> None:
    try:
        if path.exists():
            path.unlink()
    except OSError:
        pass


def _check_cancelled(is_cancelled) -> None:
    if is_cancelled is not None and is_cancelled():
        raise _ExportCancelled()


class _ExportCancelled(Exception):
    pass
