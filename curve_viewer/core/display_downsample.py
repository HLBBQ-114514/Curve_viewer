from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np


@dataclass(frozen=True)
class DownsampleConfig:
    enabled: bool = True
    max_points_without_downsample: int = 5000
    points_per_pixel: float = 3.0
    min_bins: int = 300
    preserve_min_max: bool = True
    preserve_first_last: bool = True
    log_x: bool = False


def adaptive_downsample_indices(
    x: Iterable[float],
    y: Iterable[float],
    *,
    x_min: float,
    x_max: float,
    pixel_width: int,
    config: DownsampleConfig | None = None,
    mandatory_indices: Iterable[int] | None = None,
) -> np.ndarray:
    """Return original row indices for display-only adaptive downsampling."""
    cfg = config or DownsampleConfig()
    x_arr = np.asarray(list(x), dtype=float)
    y_arr = np.asarray(list(y), dtype=float)
    if x_arr.shape[0] != y_arr.shape[0]:
        raise ValueError("x and y must have the same length.")

    mandatory = _valid_index_array(mandatory_indices, len(x_arr))
    if len(x_arr) == 0:
        return mandatory

    left = float(min(x_min, x_max))
    right = float(max(x_min, x_max))
    if not np.isfinite(left) or not np.isfinite(right):
        left, right = _finite_x_bounds(x_arr)
    if not np.isfinite(left) or not np.isfinite(right) or right < left:
        return mandatory

    valid = np.isfinite(x_arr) & np.isfinite(y_arr)
    if cfg.log_x:
        valid &= x_arr > 0
    visible = valid & (x_arr >= left) & (x_arr <= right)
    visible_idx = np.flatnonzero(visible)

    if visible_idx.size == 0:
        return mandatory

    target_points = max(
        int(max(1, pixel_width) * max(0.1, cfg.points_per_pixel)),
        int(cfg.max_points_without_downsample),
    )
    if (not cfg.enabled) or visible_idx.size <= target_points:
        return np.union1d(visible_idx, mandatory)

    xv = x_arr[visible_idx]
    if cfg.log_x:
        positive = xv[xv > 0]
        if positive.size == 0:
            return np.union1d(visible_idx, mandatory)
        xv_for_bin = np.log10(xv)
        left_for_bin = np.log10(max(left, float(np.nanmin(positive))))
        right_for_bin = np.log10(right)
    else:
        xv_for_bin = xv
        left_for_bin = left
        right_for_bin = right

    if not np.isfinite(left_for_bin) or not np.isfinite(right_for_bin) or right_for_bin <= left_for_bin:
        return np.union1d(visible_idx, mandatory)

    bin_count = max(int(max(1, pixel_width)), int(cfg.min_bins))
    edges = np.linspace(left_for_bin, right_for_bin, bin_count + 1)
    bin_id = np.searchsorted(edges, xv_for_bin, side="right") - 1
    bin_id = np.clip(bin_id, 0, bin_count - 1)

    keep: set[int] = set()
    for bucket in np.unique(bin_id):
        local_pos = np.flatnonzero(bin_id == bucket)
        if local_pos.size == 0:
            continue
        original_idx = visible_idx[local_pos]

        if cfg.preserve_first_last:
            keep.add(int(original_idx[0]))
            keep.add(int(original_idx[-1]))

        if cfg.preserve_min_max:
            yy = y_arr[original_idx]
            finite_y = np.isfinite(yy)
            if np.any(finite_y):
                finite_original_idx = original_idx[finite_y]
                finite_yy = yy[finite_y]
                keep.add(int(finite_original_idx[np.nanargmin(finite_yy)]))
                keep.add(int(finite_original_idx[np.nanargmax(finite_yy)]))

    result = np.asarray(sorted(keep), dtype=int)
    result = np.union1d(result, mandatory)
    result = result[(result >= 0) & (result < len(x_arr))]
    return result


def build_display_mandatory_indices(
    x: Iterable[float],
    *,
    x_min: float,
    x_max: float,
    gap_indices: Iterable[int] | None = None,
    extra_indices: Iterable[int] | None = None,
) -> np.ndarray:
    x_arr = np.asarray(list(x), dtype=float)
    keep: set[int] = set()
    if x_arr.size == 0:
        return np.array([], dtype=int)

    keep.add(0)
    keep.add(int(x_arr.size - 1))
    finite = np.isfinite(x_arr)
    left = float(min(x_min, x_max))
    right = float(max(x_min, x_max))
    visible_idx = np.flatnonzero(finite & (x_arr >= left) & (x_arr <= right))
    if visible_idx.size:
        keep.add(int(visible_idx[0]))
        keep.add(int(visible_idx[-1]))

    for indices in (gap_indices, extra_indices):
        if indices is None:
            continue
        for index in indices:
            keep.add(int(index))

    result = np.asarray(sorted(keep), dtype=int)
    return result[(result >= 0) & (result < len(x_arr))]


def make_downsample_cache_key(
    *,
    data_generation: object = "",
    curve_id: str,
    x_column: str,
    y_column: str,
    x_min: float,
    x_max: float,
    pixel_width: int,
    plot_mode: str,
    x_scale: str = "linear",
    y_scale: str = "linear",
    downsample_config: DownsampleConfig | None = None,
    gap_config: object | None = None,
) -> tuple:
    cfg = downsample_config or DownsampleConfig()
    return (
        data_generation,
        curve_id,
        x_column,
        y_column,
        round(float(x_min), 12),
        round(float(x_max), 12),
        int(pixel_width),
        plot_mode,
        x_scale,
        y_scale,
        cfg,
        gap_config,
    )


def _valid_index_array(indices: Iterable[int] | None, length: int) -> np.ndarray:
    if indices is None:
        return np.array([], dtype=int)
    result = np.asarray(list(indices), dtype=int)
    return result[(result >= 0) & (result < length)]


def _finite_x_bounds(x_arr: np.ndarray) -> tuple[float, float]:
    finite = x_arr[np.isfinite(x_arr)]
    if finite.size == 0:
        return float("nan"), float("nan")
    return float(np.nanmin(finite)), float(np.nanmax(finite))
