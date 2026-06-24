from __future__ import annotations

from pathlib import Path

import pandas as pd


def load_csv(path: str) -> pd.DataFrame:
    """Load a CSV file without changing column names or data meaning."""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"CSV file does not exist: {file_path}")

    errors: list[str] = []
    for encoding in ("utf-8-sig", "gbk"):
        try:
            return pd.read_csv(file_path, encoding=encoding)
        except Exception as exc:  # pandas raises parser and codec errors here.
            errors.append(f"{encoding}: {exc}")

    joined = "; ".join(errors)
    raise RuntimeError(f"Failed to load CSV file {file_path}. Tried utf-8-sig and gbk. {joined}")
