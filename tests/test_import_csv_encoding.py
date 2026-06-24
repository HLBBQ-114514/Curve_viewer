from __future__ import annotations

from pathlib import Path

from curve_viewer.core.import_csv import load_csv


def _write_text(path: Path, text: str, encoding: str) -> None:
    path.write_bytes(text.encode(encoding))


def test_load_utf8_sig_csv_preserves_chinese_header_and_text(tmp_path: Path) -> None:
    path = tmp_path / "utf8_sig.csv"
    _write_text(path, "时间,备注\n1,中文文本\n", "utf-8-sig")

    dataframe = load_csv(str(path))

    assert list(dataframe.columns) == ["时间", "备注"]
    assert dataframe.loc[0, "备注"] == "中文文本"


def test_load_utf8_csv_preserves_chinese_header_and_text(tmp_path: Path) -> None:
    path = tmp_path / "utf8.csv"
    _write_text(path, "时间,备注\n1,混合 English 中文\n", "utf-8")

    dataframe = load_csv(str(path))

    assert list(dataframe.columns) == ["时间", "备注"]
    assert dataframe.loc[0, "备注"] == "混合 English 中文"


def test_load_gb18030_csv_preserves_chinese_header_and_text(tmp_path: Path) -> None:
    path = tmp_path / "gb18030.csv"
    _write_text(path, "时间,备注\n1,中文文本\n", "gb18030")

    dataframe = load_csv(str(path))

    assert list(dataframe.columns) == ["时间", "备注"]
    assert dataframe.loc[0, "备注"] == "中文文本"


def test_load_gbk_csv_preserves_chinese_header_and_text(tmp_path: Path) -> None:
    path = tmp_path / "gbk.csv"
    _write_text(path, "时间,备注\n1,中文文本\n", "gbk")

    dataframe = load_csv(str(path))

    assert list(dataframe.columns) == ["时间", "备注"]
    assert dataframe.loc[0, "备注"] == "中文文本"
