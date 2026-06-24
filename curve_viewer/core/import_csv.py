from __future__ import annotations

from pathlib import Path

import pandas as pd

CSV_READ_ENCODINGS = ("utf-8-sig", "utf-8", "gb18030", "gbk")
DEFAULT_CSV_EXPORT_ENCODING = "utf-8-sig"


def load_csv(path: str, encodings: tuple[str, ...] | None = None) -> pd.DataFrame:
    """Load a CSV file without changing column names or data meaning."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"CSV file does not exist: {file_path}")

    read_encodings = encodings or CSV_READ_ENCODINGS
    errors: list[str] = []
    for encoding in read_encodings:
        try:
            return pd.read_csv(file_path, encoding=encoding)
        except Exception as exc:  # pandas raises parser and codec errors here.
            errors.append(f"{encoding}: {exc}")

    joined = "; ".join(errors)
    tried = ", ".join(read_encodings)
    raise RuntimeError(f"Failed to load CSV file {file_path}. Tried {tried}. {joined}")
