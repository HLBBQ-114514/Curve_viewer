from __future__ import annotations

from pathlib import Path

from curve_viewer.core.folder_index import (
    FILE_STATE_INDEXED,
    FolderFileEntry,
    scan_folder_for_data_files,
)


def test_folder_file_entry_defaults() -> None:
    entry = FolderFileEntry(
        file_id="file-1",
        file_path="sample.csv",
        file_name="sample.csv",
        file_type="csv",
        file_size=10,
        modified_time=1.0,
    )

    assert entry.state == FILE_STATE_INDEXED
    assert entry.columns == []
    assert entry.source_id is None


def test_scan_folder_returns_supported_files_without_reading_contents(tmp_path: Path) -> None:
    csv_path = tmp_path / "a.csv"
    xlsx_path = tmp_path / "b.xlsx"
    xlsm_path = tmp_path / "c.xlsm"
    xls_path = tmp_path / "d.xls"
    txt_path = tmp_path / "e.txt"
    temp_excel = tmp_path / "~$temp.xlsx"
    for path in (csv_path, xlsx_path, xlsm_path, xls_path, txt_path, temp_excel):
        path.write_text("not real table", encoding="utf-8")

    entries = scan_folder_for_data_files(str(tmp_path))

    names = [entry.file_name for entry in entries]
    assert names == ["a.csv", "b.xlsx", "c.xlsm", "d.xls"]
    assert all(entry.state == FILE_STATE_INDEXED for entry in entries)
    assert all(entry.file_size > 0 for entry in entries)
    assert [entry.file_type for entry in entries] == ["csv", "excel", "excel", "excel"]


def test_scan_folder_is_not_recursive_by_default(tmp_path: Path) -> None:
    (tmp_path / "root.csv").write_text("x,y\n1,2\n", encoding="utf-8")
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "nested.csv").write_text("x,y\n1,2\n", encoding="utf-8")

    entries = scan_folder_for_data_files(str(tmp_path))

    assert [entry.file_name for entry in entries] == ["root.csv"]


def test_scan_folder_can_include_subdirs(tmp_path: Path) -> None:
    (tmp_path / "root.csv").write_text("x,y\n1,2\n", encoding="utf-8")
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / "nested.csv").write_text("x,y\n1,2\n", encoding="utf-8")

    entries = scan_folder_for_data_files(str(tmp_path), include_subdirs=True)

    assert [entry.file_name for entry in entries] == ["nested.csv", "root.csv"]
