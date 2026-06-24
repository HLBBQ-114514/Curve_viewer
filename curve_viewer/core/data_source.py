from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd


@dataclass
class TableColumnInfo:
    name: str
    dtype: str
    inferred_kind: str
    non_null_count: int
    null_count: int
    min_value: Any | None = None
    max_value: Any | None = None


@dataclass
class CurveDataSource:
    source_id: str
    file_path: str
    file_name: str
    file_type: str
    sheet_name: str | None
    dataframe: pd.DataFrame
    columns: list[TableColumnInfo] = field(default_factory=list)


def make_source_id() -> str:
    return f"source-{uuid4().hex}"


def build_data_source(
    file_path: str,
    file_type: str,
    dataframe: pd.DataFrame,
    columns: list[TableColumnInfo],
    sheet_name: str | None = None,
    source_id: str | None = None,
) -> CurveDataSource:
    path = Path(file_path)
    return CurveDataSource(
        source_id=source_id or make_source_id(),
        file_path=str(path),
        file_name=path.name,
        file_type=file_type,
        sheet_name=sheet_name,
        dataframe=dataframe,
        columns=columns,
    )
