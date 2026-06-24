from __future__ import annotations

import pandas as pd

from curve_viewer.core.column_detect import detect_columns


def test_detect_numeric_scientific_datetime_and_text_columns() -> None:
    dataframe = pd.DataFrame(
        {
            "numeric": [1, 2, 3],
            "scientific": ["1e3", "2.5e4", "3.0E-2"],
            "datetime": ["2024-01-01", "2024-01-02", "2024-01-03"],
            "text": ["alpha", "beta", "gamma"],
            "empty": [None, None, None],
        }
    )

    result = {column.name: column for column in detect_columns(dataframe)}

    assert result["numeric"].inferred_kind == "numeric"
    assert result["scientific"].inferred_kind == "numeric"
    assert result["datetime"].inferred_kind == "datetime"
    assert result["text"].inferred_kind == "text"
    assert result["empty"].inferred_kind == "unknown"
    assert result["numeric"].non_null_count == 3
    assert result["empty"].null_count == 3
