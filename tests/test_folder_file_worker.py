from __future__ import annotations

import base64
import zlib
from pathlib import Path

import pandas as pd

from curve_viewer.core.folder_index import FolderFileEntry
from curve_viewer.ui.folder_file_worker import (
    DataLoadRequest,
    MetadataRequest,
    MetadataWorker,
    DataLoadWorker,
    load_folder_file_data,
    read_file_metadata,
)


_SAMPLE_XLS_ZLIB_BASE64 = (
    "eNrtWD1oFEEU/mZz/ySXvfMiJEI4AkaNacTGJlkVNJUxaqGIoJfcgpLjIkcKY2M0XikIVopNII1N1MYoKmhnIUS0EAThTksrQcEiufXNd7t4iSlyoPGH+Zb55u2bNzPvbt683dlXi6nK7P2uKlZhEC2oeXFEGnRKSjy4sSHtnqfFoI5J8Qz+KcRjspCRMB63vYzqNdTrXYWFe6HnwsAHKadwHsMTRTe7gdhPH3JK+zAgrHBbNEl00qs0eYy8iXyXlk/Ie6m5Rh4Q24o6iUVnuG+PH8UnrB62JaHHXWCfd9TsQgde6Ci+dF3VbcPYVzqXK/ydDd2hVsxB1m3ILbqlXKGCjCzgHL56WeBLsFOfZY1+Y/UKov+2Uh9dQ3/DCgHT8M4wwMuSUxda6on0cCF/7KzrTi6JTgemVU+/F6RMJXQa5ra1V2zbNoZzq3Ae7ZRT7GfLeEt3Pr8+NDrinKZmmqm6ntC3ah/g4bLuIZ2TbKEbtO0j7yRf4ahbKHeRMxKKUveOdPjCwRnaXGVrr8yzm3jjbGuQt4tc/nTkYXf5o7ND5Pmh6sXM/FtnFj3ygMlLf33NoF/1q1s3NR45Qa38zf+e3PlTIohZtu+75z+12rGMBMUUuX6n/x3l26tV9k9lDkX7CDlJe21prWFp0SZBTtNy0ErjgVZLKvqBBAwMDAwMDAwMDAz+MJT/mq9f+PVBIOwfJqL+d51lKTXzmeS/xVFMyDUpB9MDKEpdwlRT8bMZYRWMpdbZJ/heqHFcZi9hHKP0Y7zp+JXjl2r8PevuaP+6LdTs/LVm/PzN838HSra+3w=="
)


def _entry(path: Path, file_type: str) -> FolderFileEntry:
    stat = path.stat()
    return FolderFileEntry(
        file_id=f"file-{path.stem}",
        file_path=str(path),
        file_name=path.name,
        file_type=file_type,
        file_size=stat.st_size,
        modified_time=stat.st_mtime,
    )


def _write_sample_xls(path: Path) -> None:
    path.write_bytes(zlib.decompress(base64.b64decode(_SAMPLE_XLS_ZLIB_BASE64)))


def test_folder_file_worker_requests_and_classes_can_be_created(tmp_path: Path) -> None:
    csv_path = tmp_path / "sample.csv"
    csv_path.write_text("x,y\n1,2\n", encoding="utf-8")
    entry = _entry(csv_path, "csv")

    metadata_request = MetadataRequest(entry)
    data_request = DataLoadRequest(entry)

    assert metadata_request.file_entry is entry
    assert data_request.file_entry is entry
    assert isinstance(MetadataWorker(metadata_request), MetadataWorker)
    assert isinstance(DataLoadWorker(data_request), DataLoadWorker)


def test_read_csv_metadata_reads_preview_columns(tmp_path: Path) -> None:
    csv_path = tmp_path / "sample.csv"
    pd.DataFrame({"time": ["2024-01-01", "2024-01-02"], "value": [1.0, 2.0]}).to_csv(csv_path, index=False)
    entry = _entry(csv_path, "csv")

    result = read_file_metadata(MetadataRequest(entry, preview_rows=1))

    assert result.file_id == entry.file_id
    assert result.sheets == []
    assert [column.name for column in result.columns] == ["time", "value"]


def test_load_csv_data_builds_data_source(tmp_path: Path) -> None:
    csv_path = tmp_path / "sample.csv"
    pd.DataFrame({"x": [1, 2, 3], "y": [10.0, 11.0, 12.0]}).to_csv(csv_path, index=False)
    entry = _entry(csv_path, "csv")

    result = load_folder_file_data(DataLoadRequest(entry))

    assert result.file_id == entry.file_id
    assert result.data_source.file_name == "sample.csv"
    assert result.data_source.dataframe.shape == (3, 2)
    assert [column.name for column in result.data_source.columns] == ["x", "y"]


def test_read_excel_metadata_and_load_data(tmp_path: Path) -> None:
    excel_path = tmp_path / "sample.xlsx"
    original = pd.DataFrame({"x": [1, 2], "y": [3.0, 4.0]})
    original.to_excel(excel_path, index=False, sheet_name="SheetA")
    entry = _entry(excel_path, "excel")

    metadata = read_file_metadata(MetadataRequest(entry, preview_rows=1))
    entry.sheets = metadata.sheets
    loaded = load_folder_file_data(DataLoadRequest(entry))

    assert metadata.sheets == ["SheetA"]
    assert [column.name for column in metadata.columns] == ["x", "y"]
    assert loaded.data_source.sheet_name == "SheetA"
    assert loaded.data_source.dataframe.shape == original.shape
    assert loaded.data_source.dataframe.to_dict("list") == {"x": [1, 2], "y": [3, 4]}


def test_read_legacy_xls_metadata_and_load_data(tmp_path: Path) -> None:
    excel_path = tmp_path / "legacy.xls"
    _write_sample_xls(excel_path)
    entry = _entry(excel_path, "excel")

    metadata = read_file_metadata(MetadataRequest(entry, preview_rows=1))
    entry.sheets = metadata.sheets
    loaded = load_folder_file_data(DataLoadRequest(entry))

    assert metadata.sheets == ["OldSheet"]
    assert [column.name for column in metadata.columns] == ["x", "y"]
    assert loaded.data_source.sheet_name == "OldSheet"
    assert loaded.data_source.dataframe.to_dict("list") == {"x": [1, 2], "y": [3, 4]}
