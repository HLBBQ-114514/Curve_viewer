from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from curve_viewer.core.data_source import TableColumnInfo

FILE_STATE_INDEXED = "indexed"
FILE_STATE_METADATA_LOADING = "metadata_loading"
FILE_STATE_METADATA_LOADED = "metadata_loaded"
FILE_STATE_DATA_LOADING = "data_loading"
FILE_STATE_LOADED = "loaded"
FILE_STATE_FAILED = "failed"

VALID_FILE_STATES = {
    FILE_STATE_INDEXED,
    FILE_STATE_METADATA_LOADING,
    FILE_STATE_METADATA_LOADED,
    FILE_STATE_DATA_LOADING,
    FILE_STATE_LOADED,
    FILE_STATE_FAILED,
}

SUPPORTED_DATA_EXTENSIONS = {".csv", ".xlsx", ".xlsm", ".xls"}


@dataclass
class FolderFileEntry:
    file_id: str
    file_path: str
    file_name: str
    file_type: str
    file_size: int
    modified_time: float
    state: str = FILE_STATE_INDEXED
    sheets: list[str] = field(default_factory=list)
    columns: list[TableColumnInfo] = field(default_factory=list)
    source_id: str | None = None
    error_message: str = ""


def scan_folder_for_data_files(folder_path: str, include_subdirs: bool = False) -> list[FolderFileEntry]:
    folder = Path(folder_path)
    if not folder.exists() or not folder.is_dir():
        raise NotADirectoryError(f"Folder does not exist: {folder}")

    paths = folder.rglob("*") if include_subdirs else folder.iterdir()
    entries: list[FolderFileEntry] = []
    for path in paths:
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        if suffix not in SUPPORTED_DATA_EXTENSIONS:
            continue
        if path.name.startswith("~$") and suffix in {".xlsx", ".xlsm", ".xls"}:
            continue
        stat = path.stat()
        entries.append(
            FolderFileEntry(
                file_id=f"folder-file-{uuid4().hex}",
                file_path=str(path),
                file_name=path.name,
                file_type=_file_type_from_suffix(suffix),
                file_size=int(stat.st_size),
                modified_time=float(stat.st_mtime),
            )
        )
    entries.sort(key=lambda entry: entry.file_name.lower())
    return entries


def normalize_file_state(value: object) -> str:
    text = str(value or "").strip()
    return text if text in VALID_FILE_STATES else FILE_STATE_INDEXED


def _file_type_from_suffix(suffix: str) -> str:
    return "csv" if suffix.lower() == ".csv" else "excel"
