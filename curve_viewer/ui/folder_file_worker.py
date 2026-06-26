from __future__ import annotations

import traceback
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot

from curve_viewer.core.column_detect import detect_columns
from curve_viewer.core.data_source import CurveDataSource, TableColumnInfo, build_data_source
from curve_viewer.core.folder_index import FolderFileEntry
from curve_viewer.core.import_csv import CSV_READ_ENCODINGS, load_csv
from curve_viewer.core.import_excel import list_excel_sheets, load_excel


@dataclass
class MetadataRequest:
    file_entry: FolderFileEntry
    csv_encoding_order: tuple[str, ...] = CSV_READ_ENCODINGS
    preview_rows: int = 50


@dataclass
class MetadataResult:
    file_id: str
    sheets: list[str]
    columns: list[TableColumnInfo]
    sheet_name: str | None = None


@dataclass
class DataLoadRequest:
    file_entry: FolderFileEntry
    csv_encoding_order: tuple[str, ...] = CSV_READ_ENCODINGS
    sheet_name: str | None = None


@dataclass
class DataLoadResult:
    file_id: str
    data_source: CurveDataSource


class MetadataWorker(QObject):
    started = pyqtSignal(str)
    progress = pyqtSignal(str)
    finished = pyqtSignal(object)
    failed = pyqtSignal(str, str, str)
    cancelled = pyqtSignal(str)

    def __init__(self, request: MetadataRequest) -> None:
        super().__init__()
        self.request = request
        self._cancel_requested = False

    def cancel(self) -> None:
        self._cancel_requested = True

    @pyqtSlot()
    def run(self) -> None:
        entry = self.request.file_entry
        try:
            self.started.emit(entry.file_id)
            result = read_file_metadata(self.request, self._is_cancelled, self.progress.emit)
            if self._cancel_requested:
                self.cancelled.emit(entry.file_id)
                return
            self.finished.emit(result)
        except _FolderFileCancelled:
            self.cancelled.emit(entry.file_id)
        except Exception as exc:
            self.failed.emit(entry.file_id, str(exc), traceback.format_exc())

    def _is_cancelled(self) -> bool:
        return self._cancel_requested


class DataLoadWorker(QObject):
    started = pyqtSignal(str)
    progress = pyqtSignal(str)
    finished = pyqtSignal(object)
    failed = pyqtSignal(str, str, str)
    cancelled = pyqtSignal(str)

    def __init__(self, request: DataLoadRequest) -> None:
        super().__init__()
        self.request = request
        self._cancel_requested = False

    def cancel(self) -> None:
        self._cancel_requested = True

    @pyqtSlot()
    def run(self) -> None:
        entry = self.request.file_entry
        try:
            self.started.emit(entry.file_id)
            result = load_folder_file_data(self.request, self._is_cancelled, self.progress.emit)
            if self._cancel_requested:
                self.cancelled.emit(entry.file_id)
                return
            self.finished.emit(result)
        except _FolderFileCancelled:
            self.cancelled.emit(entry.file_id)
        except Exception as exc:
            self.failed.emit(entry.file_id, str(exc), traceback.format_exc())

    def _is_cancelled(self) -> bool:
        return self._cancel_requested


def read_file_metadata(
    request: MetadataRequest,
    is_cancelled=None,
    progress_callback=None,
) -> MetadataResult:
    entry = request.file_entry
    _check_cancelled(is_cancelled)
    _emit(progress_callback, f"Reading header: {entry.file_name}")

    if entry.file_type == "csv":
        dataframe = _read_csv_preview(entry.file_path, request.csv_encoding_order, request.preview_rows)
        sheets: list[str] = []
        sheet_name = None
    else:
        sheets = list_excel_sheets(entry.file_path)
        sheet_name = sheets[0] if sheets else None
        dataframe = pd.read_excel(entry.file_path, sheet_name=sheet_name or 0, engine="openpyxl", nrows=request.preview_rows)

    _check_cancelled(is_cancelled)
    columns = detect_columns(dataframe)
    return MetadataResult(file_id=entry.file_id, sheets=sheets, columns=columns, sheet_name=sheet_name)


def load_folder_file_data(
    request: DataLoadRequest,
    is_cancelled=None,
    progress_callback=None,
) -> DataLoadResult:
    entry = request.file_entry
    _check_cancelled(is_cancelled)
    _emit(progress_callback, f"Loading data: {entry.file_name}")

    if entry.file_type == "csv":
        dataframe = load_csv(entry.file_path, encodings=request.csv_encoding_order)
        sheet_name = None
    else:
        sheet_name = request.sheet_name or (entry.sheets[0] if entry.sheets else None)
        dataframe = load_excel(entry.file_path, sheet_name=sheet_name)

    _check_cancelled(is_cancelled)
    columns = detect_columns(dataframe)
    data_source = build_data_source(
        file_path=entry.file_path,
        file_type=entry.file_type,
        dataframe=dataframe,
        columns=columns,
        sheet_name=sheet_name,
    )
    return DataLoadResult(file_id=entry.file_id, data_source=data_source)


def _read_csv_preview(path: str, encodings: tuple[str, ...], preview_rows: int) -> pd.DataFrame:
    errors: list[str] = []
    for encoding in encodings:
        try:
            return pd.read_csv(Path(path), encoding=encoding, nrows=preview_rows)
        except Exception as exc:
            errors.append(f"{encoding}: {exc}")
    raise RuntimeError(f"Failed to read CSV header for {path}. {'; '.join(errors)}")


def _check_cancelled(is_cancelled) -> None:
    if is_cancelled is not None and is_cancelled():
        raise _FolderFileCancelled()


def _emit(progress_callback, message: str) -> None:
    if progress_callback is not None:
        progress_callback(message)


class _FolderFileCancelled(Exception):
    pass
