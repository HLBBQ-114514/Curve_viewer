from __future__ import annotations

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
