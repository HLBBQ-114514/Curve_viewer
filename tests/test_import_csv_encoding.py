from __future__ import annotations

from pathlib import Path

from curve_viewer.core.import_csv import load_csv

COL_TIME = "\u65f6\u95f4"
COL_NOTE = "\u5907\u6ce8"
TEXT_CN = "\u4e2d\u6587\u6587\u672c"
TEXT_MIXED = "\u6df7\u5408 English \u4e2d\u6587"


def _write_text(path: Path, text: str, encoding: str) -> None:
    path.write_bytes(text.encode(encoding))


def test_load_utf8_sig_csv_preserves_chinese_header_and_text(tmp_path: Path) -> None:
    path = tmp_path / "utf8_sig.csv"
    _write_text(path, f"{COL_TIME},{COL_NOTE}\n1,{TEXT_CN}\n", "utf-8-sig")

    dataframe = load_csv(str(path))

    assert list(dataframe.columns) == [COL_TIME, COL_NOTE]
    assert dataframe.loc[0, COL_NOTE] == TEXT_CN


def test_load_utf8_csv_preserves_chinese_header_and_text(tmp_path: Path) -> None:
    path = tmp_path / "utf8.csv"
    _write_text(path, f"{COL_TIME},{COL_NOTE}\n1,{TEXT_MIXED}\n", "utf-8")

    dataframe = load_csv(str(path))

    assert list(dataframe.columns) == [COL_TIME, COL_NOTE]
    assert dataframe.loc[0, COL_NOTE] == TEXT_MIXED


def test_load_gb18030_csv_preserves_chinese_header_and_text(tmp_path: Path) -> None:
    path = tmp_path / "gb18030.csv"
    _write_text(path, f"{COL_TIME},{COL_NOTE}\n1,{TEXT_CN}\n", "gb18030")

    dataframe = load_csv(str(path))

    assert list(dataframe.columns) == [COL_TIME, COL_NOTE]
    assert dataframe.loc[0, COL_NOTE] == TEXT_CN


def test_load_gbk_csv_preserves_chinese_header_and_text(tmp_path: Path) -> None:
    path = tmp_path / "gbk.csv"
    _write_text(path, f"{COL_TIME},{COL_NOTE}\n1,{TEXT_CN}\n", "gbk")

    dataframe = load_csv(str(path))

    assert list(dataframe.columns) == [COL_TIME, COL_NOTE]
    assert dataframe.loc[0, COL_NOTE] == TEXT_CN
