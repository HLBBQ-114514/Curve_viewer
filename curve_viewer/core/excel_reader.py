from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


class ExcelImportError(RuntimeError):
    """Raised when an Excel file cannot be identified or read clearly."""


_ZIP_SIGNATURES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
_OLE2_SIGNATURE = b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1"


def sniff_excel_format(file_path: str | Path) -> str:
    path = Path(file_path)
    if not path.exists():
        raise ExcelImportError(f"Excel file does not exist: {path}")
    if not path.is_file():
        raise ExcelImportError(f"Excel path is not a file: {path}")

    with path.open("rb") as file:
        header = file.read(16)

    suffix = path.suffix.lower()
    if header.startswith(_ZIP_SIGNATURES):
        if suffix == ".xls":
            return "xlsx_zip_misnamed"
        return "xlsx"

    if header.startswith(_OLE2_SIGNATURE):
        return "xls"

    lower_header = header.lower()
    if lower_header.startswith(b"<html") or lower_header.startswith(b"<!doctyp"):
        return "html_xls"

    raise ExcelImportError(
        f"Unsupported or corrupted Excel file: {path.name}. "
        "Expected .xlsx/.xlsm zip format or legacy .xls OLE format."
    )


def resolve_excel_engine(file_path: str | Path) -> tuple[str, str]:
    detected_format = sniff_excel_format(file_path)

    if detected_format in {"xlsx", "xlsx_zip_misnamed"}:
        return "openpyxl", detected_format

    if detected_format == "xls":
        try:
            import xlrd  # noqa: F401
        except ImportError as exc:
            raise ExcelImportError(
                "This is a legacy .xls file. Please install xlrd to import it: pip install xlrd"
            ) from exc
        return "xlrd", detected_format

    if detected_format == "html_xls":
        return "html", detected_format

    raise ExcelImportError(f"Unsupported Excel format: detected={detected_format}")


def list_excel_sheets(file_path: str | Path) -> list[str]:
    engine, _detected_format = resolve_excel_engine(file_path)

    try:
        if engine == "html":
            return ["Sheet1"]

        with pd.ExcelFile(file_path, engine=engine) as excel_file:
            return list(excel_file.sheet_names)
    except ExcelImportError:
        raise
    except Exception as exc:
        raise ExcelImportError(f"Failed to list Excel sheets for {file_path}: {exc}") from exc


def read_excel_sheet(
    file_path: str | Path,
    sheet_name: str | int | None = 0,
    **kwargs: Any,
) -> pd.DataFrame:
    engine, _detected_format = resolve_excel_engine(file_path)

    try:
        if engine == "html":
            html_kwargs = dict(kwargs)
            html_kwargs.pop("nrows", None)
            tables = pd.read_html(file_path, **html_kwargs)
            if not tables:
                raise ExcelImportError(f"No table found in HTML-style xls: {file_path}")
            return tables[0]

        selected_sheet: str | int = sheet_name if sheet_name is not None else 0
        return pd.read_excel(file_path, sheet_name=selected_sheet, engine=engine, **kwargs)
    except ExcelImportError:
        raise
    except Exception as exc:
        raise ExcelImportError(f"Failed to read Excel sheet {sheet_name!r} from {file_path}: {exc}") from exc
