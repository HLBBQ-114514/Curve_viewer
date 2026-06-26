from __future__ import annotations

from pathlib import Path

import pandas as pd

from curve_viewer.core.excel_reader import ExcelImportError, list_excel_sheets as _list_excel_sheets
from curve_viewer.core.excel_reader import read_excel_sheet


def list_excel_sheets(path: str) -> list[str]:
    file_path = Path(path)
    return _list_excel_sheets(file_path)


def load_excel(path: str, sheet_name: str | None = None, **kwargs) -> pd.DataFrame:
    file_path = Path(path)
    selected_sheet: str | int = sheet_name if sheet_name is not None else 0
    try:
        return read_excel_sheet(file_path, sheet_name=selected_sheet, **kwargs)
    except ExcelImportError as exc:
        sheet_info = sheet_name if sheet_name is not None else "first sheet"
        raise ExcelImportError(f"Failed to load Excel file {file_path} ({sheet_info}): {exc}") from exc
