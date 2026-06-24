from __future__ import annotations

import numpy as np
import pandas as pd


def _as_float_array(values) -> np.ndarray:
    if isinstance(values, (pd.Series, pd.Index)):
        raw = values.values
    else:
        raw = np.asarray(values)

    raw = np.asarray(raw).reshape(-1)
    if np.issubdtype(raw.dtype, np.datetime64):
        return raw.astype("datetime64[ns]").astype("int64").astype(float) / 1_000_000_000.0

    converted = pd.to_numeric(pd.Series(raw), errors="coerce")
    return np.asarray(converted.values, dtype=float)


def downsample_min_max(x, y, max_points: int = 5000):
    """Bucketed min/max downsampling that keeps local peaks better than stride sampling."""
    if max_points < 2:
        raise ValueError("max_points must be at least 2.")

    x_arr = _as_float_array(x)
    y_arr = _as_float_array(y)
    if x_arr.shape[0] != y_arr.shape[0]:
        raise ValueError("x and y must have the same length.")

    finite_mask = np.isfinite(x_arr) & np.isfinite(y_arr)
    x_clean = x_arr[finite_mask]
    y_clean = y_arr[finite_mask]
    point_count = x_clean.shape[0]

    if point_count <= max_points:
        return x_clean.copy(), y_clean.copy()

    bucket_count = max(1, max_points // 2)
    edges = np.linspace(0, point_count, bucket_count + 1, dtype=int)
    keep_indices: list[int] = []

    for start, end in zip(edges[:-1], edges[1:]):
        if end <= start:
            continue
        bucket_y = y_clean[start:end]
        min_index = start + int(np.argmin(bucket_y))
        max_index = start + int(np.argmax(bucket_y))
        keep_indices.extend(sorted({min_index, max_index}))

    unique_indices = np.array(sorted(set(keep_indices)), dtype=int)
    if unique_indices.shape[0] > max_points:
        selector = np.linspace(0, unique_indices.shape[0] - 1, max_points, dtype=int)
        unique_indices = unique_indices[selector]

    return x_clean[unique_indices].copy(), y_clean[unique_indices].copy()
