from __future__ import annotations

import traceback
from dataclasses import dataclass
from pathlib import Path

from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot

from curve_viewer.core.column_detect import detect_columns
from curve_viewer.core.data_source import CurveDataSource, build_data_source
from curve_viewer.core.import_csv import CSV_READ_ENCODINGS, load_csv
from curve_viewer.core.import_excel import list_excel_sheets, load_excel


@dataclass(frozen=True)
class ImportRequest:
    file_path: str
    file_type: str
    sheet_name: str | None = None
    csv_encoding_order: tuple[str, ...] = CSV_READ_ENCODINGS


class ImportWorker(QObject):
    started = pyqtSignal(str)
    progress = pyqtSignal(str)
    finished = pyqtSignal(object)
    failed = pyqtSignal(str, str)
    cancelled = pyqtSignal()

    def __init__(self, request: ImportRequest) -> None:
        super().__init__()
        self.request = request
        self._cancel_requested = False

    def cancel(self) -> None:
        self._cancel_requested = True

    @pyqtSlot()
    def run(self) -> None:
        try:
            self.started.emit(self.request.file_path)
            source = self._load_source()
            if self._cancel_requested:
                self.cancelled.emit()
                return
            self.finished.emit(source)
        except _ImportCancelled:
            self.cancelled.emit()
        except Exception as exc:
            self.failed.emit(str(exc), traceback.format_exc())

    def _load_source(self) -> CurveDataSource:
        file_path = Path(self.request.file_path)
        file_type = self.request.file_type.lower()

        self.progress.emit("正在读取文件...")
        if file_type == "csv":
            dataframe = load_csv(str(file_path), encodings=self.request.csv_encoding_order)
            sheet_name = None
        elif file_type == "excel":
            sheet_name = self.request.sheet_name
            if sheet_name is None:
                self.progress.emit("正在读取 Excel sheet...")
                sheet_names = list_excel_sheets(str(file_path))
                sheet_name = sheet_names[0] if sheet_names else None
            dataframe = load_excel(str(file_path), sheet_name=sheet_name)
        else:
            raise ValueError(f"Unsupported import file type: {self.request.file_type}")

        if self._cancel_requested:
            raise _ImportCancelled()

        self.progress.emit("正在识别列类型...")
        columns = detect_columns(dataframe)
        if self._cancel_requested:
            raise _ImportCancelled()

        self.progress.emit("正在构建数据源...")
        return build_data_source(
            file_path=str(file_path),
            file_type=file_type,
            dataframe=dataframe,
            columns=columns,
            sheet_name=sheet_name,
        )


class _ImportCancelled(Exception):
    pass
