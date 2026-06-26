from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np

from curve_viewer.core.plot_enums import (
    DOWNSAMPLE_LTTB,
    DOWNSAMPLE_MIN_MAX,
    DOWNSAMPLE_NONE,
    DOWNSAMPLE_STRIDE,
    normalize_downsample_method,
)


@dataclass(frozen=True)
class DownsampleConfig:
    enabled: bool = True
    max_points_without_downsample: int = 5000
    points_per_pixel: float = 3.0
    min_bins: int = 300
    preserve_min_max: bool = True
    preserve_first_last: bool = True
    log_x: bool = False


def downsample_indices_for_display(
    x: Iterable[float],
    y: Iterable[float],
    *,
    x_min: float,
    x_max: float,
    pixel_width: int,
    max_points: int,
    method: str,
    mandatory_indices: Iterable[int] | None = None,
    config: DownsampleConfig | None = None,
) -> np.ndarray:
    """Return original row indices for the selected display downsampling method."""
    normalized = normalize_downsample_method(method)
    x_arr = np.asarray(list(x), dtype=float)
    y_arr = np.asarray(list(y), dtype=float)
    if x_arr.shape[0] != y_arr.shape[0]:
        raise ValueError("x and y must have the same length.")

    mandatory = _valid_index_array(mandatory_indices, len(x_arr))
    if x_arr.size == 0:
        return mandatory

    left = float(min(x_min, x_max))
    right = float(max(x_min, x_max))
    finite = np.isfinite(x_arr) & np.isfinite(y_arr) & (x_arr >= left) & (x_arr <= right)
    visible_idx = np.flatnonzero(finite)
    if visible_idx.size == 0:
        return mandatory

    max_points = max(2, int(max_points))
    if normalized == DOWNSAMPLE_NONE or visible_idx.size <= max_points:
        return np.union1d(visible_idx, mandatory)

    if normalized == DOWNSAMPLE_STRIDE:
        return np.union1d(_stride_indices(visible_idx, max_points), mandatory)

    if normalized == DOWNSAMPLE_LTTB:
        return np.union1d(_lttb_indices(x_arr, y_arr, visible_idx, max_points), mandatory)

    cfg = config or DownsampleConfig(max_points_without_downsample=max_points)
    cfg = DownsampleConfig(
        enabled=cfg.enabled,
        max_points_without_downsample=max_points,
        points_per_pixel=cfg.points_per_pixel,
        min_bins=cfg.min_bins,
        preserve_min_max=cfg.preserve_min_max,
        preserve_first_last=cfg.preserve_first_last,
        log_x=cfg.log_x,
    )
    return adaptive_downsample_indices(
        x_arr,
        y_arr,
        x_min=left,
        x_max=right,
        pixel_width=pixel_width,
        config=cfg,
        mandatory_indices=mandatory,
    )


def downsample_for_display(
    x: Iterable[float],
    y: Iterable[float],
    max_points: int,
    method: str,
) -> tuple[np.ndarray, np.ndarray]:
    """Return display-only x/y arrays for a complete series."""
    x_arr = np.asarray(list(x), dtype=float)
    y_arr = np.asarray(list(y), dtype=float)
    if x_arr.shape[0] != y_arr.shape[0]:
        raise ValueError("x and y must have the same length.")
    if x_arr.size == 0:
        return x_arr.copy(), y_arr.copy()
    finite_x = x_arr[np.isfinite(x_arr)]
    if finite_x.size == 0:
        return np.array([], dtype=float), np.array([], dtype=float)
    indices = downsample_indices_for_display(
        x_arr,
        y_arr,
        x_min=float(np.nanmin(finite_x)),
        x_max=float(np.nanmax(finite_x)),
        pixel_width=max(1, int(max_points)),
        max_points=max_points,
        method=method,
    )
    return x_arr[indices].copy(), y_arr[indices].copy()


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


def _stride_indices(visible_idx: np.ndarray, max_points: int) -> np.ndarray:
    if visible_idx.size <= max_points:
        return visible_idx.copy()
    positions = np.linspace(0, visible_idx.size - 1, max_points)
    return np.unique(visible_idx[np.rint(positions).astype(int)])


def _lttb_indices(x_arr: np.ndarray, y_arr: np.ndarray, visible_idx: np.ndarray, max_points: int) -> np.ndarray:
    if visible_idx.size <= max_points:
        return visible_idx.copy()
    if max_points <= 2:
        return np.asarray([visible_idx[0], visible_idx[-1]], dtype=int)

    sampled = [int(visible_idx[0])]
    bucket_count = max_points - 2
    bucket_size = (visible_idx.size - 2) / bucket_count
    a_pos = 0

    for bucket in range(bucket_count):
        start = int(np.floor(bucket * bucket_size)) + 1
        end = int(np.floor((bucket + 1) * bucket_size)) + 1
        end = min(end, visible_idx.size - 1)
        if start >= end:
            continue

        next_start = int(np.floor((bucket + 1) * bucket_size)) + 1
        next_end = int(np.floor((bucket + 2) * bucket_size)) + 1
        next_end = min(next_end, visible_idx.size)
        next_bucket = visible_idx[next_start:next_end]
        if next_bucket.size:
            avg_x = float(np.nanmean(x_arr[next_bucket]))
            avg_y = float(np.nanmean(y_arr[next_bucket]))
        else:
            avg_x = float(x_arr[visible_idx[-1]])
            avg_y = float(y_arr[visible_idx[-1]])

        a_idx = int(visible_idx[a_pos])
        bucket_idx = visible_idx[start:end]
        area = np.abs(
            (x_arr[a_idx] - avg_x) * (y_arr[bucket_idx] - y_arr[a_idx])
            - (x_arr[a_idx] - x_arr[bucket_idx]) * (avg_y - y_arr[a_idx])
        )
        chosen_local = int(np.nanargmax(area)) if area.size else 0
        chosen_pos = start + chosen_local
        chosen_idx = int(visible_idx[chosen_pos])
        sampled.append(chosen_idx)
        a_pos = chosen_pos

    sampled.append(int(visible_idx[-1]))
    return np.asarray(sorted(set(sampled)), dtype=int)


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
