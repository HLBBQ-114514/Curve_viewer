from __future__ import annotations

import base64
import zlib
from pathlib import Path

import pandas as pd
import pytest

from curve_viewer.core.excel_reader import ExcelImportError, list_excel_sheets, sniff_excel_format
from curve_viewer.core.import_excel import load_excel


_SAMPLE_XLS_ZLIB_BASE64 = (
    "eNrtWD1oFEEU/mZz/ySXvfMiJEI4AkaNacTGJlkVNJUxaqGIoJfcgpLjIkcKY2M0XikIVopNII1N1MYoKmhnIUS0EAThTksrQcEiufXNd7t4iSlyoPGH+Zb55u2bNzPvbt683dlXi6nK7P2uKlZhEC2oeXFEGnRKSjy4sSHtnqfFoI5J8Qz+KcRjspCRMB63vYzqNdTrXYWFe6HnwsAHKadwHsMTRTe7gdhPH3JK+zAgrHBbNEl00qs0eYy8iXyXlk/Ie6m5Rh4Q24o6iUVnuG+PH8UnrB62JaHHXWCfd9TsQgde6Ci+dF3VbcPYVzqXK/ydDd2hVsxB1m3ILbqlXKGCjCzgHL56WeBLsFOfZY1+Y/UKov+2Uh9dQ3/DCgHT8M4wwMuSUxda6on0cCF/7KzrTi6JTgemVU+/F6RMJXQa5ra1V2zbNoZzq3Ae7ZRT7GfLeEt3Pr8+NDrinKZmmqm6ntC3ah/g4bLuIZ2TbKEbtO0j7yRf4ahbKHeRMxKKUveOdPjCwRnaXGVrr8yzm3jjbGuQt4tc/nTkYXf5o7ND5Pmh6sXM/FtnFj3ygMlLf33NoF/1q1s3NR45Qa38zf+e3PlTIohZtu+75z+12rGMBMUUuX6n/x3l26tV9k9lDkX7CDlJe21prWFp0SZBTtNy0ErjgVZLKvqBBAwMDAwMDAwMDAz+MJT/mq9f+PVBIOwfJqL+d51lKTXzmeS/xVFMyDUpB9MDKEpdwlRT8bMZYRWMpdbZJ/heqHFcZi9hHKP0Y7zp+JXjl2r8PevuaP+6LdTs/LVm/PzN838HSra+3w=="
)


def _write_sample_xls(path: Path) -> None:
    path.write_bytes(zlib.decompress(base64.b64decode(_SAMPLE_XLS_ZLIB_BASE64)))


def test_xlsx_lists_sheets_and_reads_data(tmp_path: Path) -> None:
    path = tmp_path / "sample.xlsx"
    pd.DataFrame({"x": [1, 2], "y": [3.0, 4.0]}).to_excel(path, index=False, sheet_name="SheetA")

    assert sniff_excel_format(path) == "xlsx"
    assert list_excel_sheets(path) == ["SheetA"]
    assert load_excel(str(path), sheet_name="SheetA").to_dict("list") == {"x": [1, 2], "y": [3, 4]}


def test_legacy_xls_lists_sheets_and_reads_data(tmp_path: Path) -> None:
    path = tmp_path / "legacy.xls"
    _write_sample_xls(path)

    assert sniff_excel_format(path) == "xls"
    assert list_excel_sheets(path) == ["OldSheet"]
    assert load_excel(str(path), sheet_name="OldSheet").to_dict("list") == {"x": [1, 2], "y": [3, 4]}


def test_zip_content_misnamed_as_xls_uses_file_header(tmp_path: Path) -> None:
    xlsx_path = tmp_path / "actual.xlsx"
    misnamed_path = tmp_path / "renamed.xls"
    pd.DataFrame({"x": [1], "y": [2]}).to_excel(xlsx_path, index=False, sheet_name="Data")
    misnamed_path.write_bytes(xlsx_path.read_bytes())

    assert sniff_excel_format(misnamed_path) == "xlsx_zip_misnamed"
    assert list_excel_sheets(misnamed_path) == ["Data"]


def test_corrupted_excel_error_is_clear(tmp_path: Path) -> None:
    path = tmp_path / "broken.xls"
    path.write_text("not an excel file", encoding="utf-8")

    with pytest.raises(ExcelImportError, match="Unsupported or corrupted Excel file"):
        list_excel_sheets(path)
