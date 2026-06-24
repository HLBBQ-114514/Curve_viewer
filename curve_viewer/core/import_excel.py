from __future__ import annotations

from pathlib import Path

import pandas as pd


def list_excel_sheets(path: str) -> list[str]:
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Excel file does not exist: {file_path}")

    try:
        with pd.ExcelFile(file_path, engine="openpyxl") as excel_file:
            return list(excel_file.sheet_names)
    except Exception as exc:
        raise RuntimeError(f"Failed to list Excel sheets for {file_path}: {exc}") from exc


def load_excel(path: str, sheet_name: str | None = None) -> pd.DataFrame:
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Excel file does not exist: {file_path}")

    selected_sheet: str | int = sheet_name if sheet_name is not None else 0
    try:
        return pd.read_excel(file_path, sheet_name=selected_sheet, engine="openpyxl")
    except Exception as exc:
        sheet_info = sheet_name if sheet_name is not None else "first sheet"
        raise RuntimeError(f"Failed to load Excel file {file_path} ({sheet_info}): {exc}") from exc
