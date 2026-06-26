from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np


@dataclass(frozen=True)
class TimeGap:
    left_index: int
    right_index: int
    left_x: float
    right_x: float
    dx: float
    threshold: float


@dataclass(frozen=True)
class TimeGapConfig:
    enabled: bool = True
    factor: float = 10.0
    min_abs_gap: float | None = None
    min_gap_seconds: float | None = None
    max_regions: int | None = None
    use_local_median: bool = True
    local_window: int = 21
    require_monotonic_ratio: float = 0.95


def detect_time_gaps(
    x_values: Iterable[float],
    *,
    config: TimeGapConfig | None = None,
) -> list[TimeGap]:
    """Detect original x-axis gaps without modifying source data."""
    cfg = config or TimeGapConfig()
    if not cfg.enabled:
        return []

    x = np.asarray(list(x_values), dtype=float)
    valid_idx = np.flatnonzero(np.isfinite(x))
    if valid_idx.size < 3:
        return []

    xv = x[valid_idx]
    dx_in_original_order = np.diff(xv)
    if dx_in_original_order.size == 0:
        return []

    positive_ratio = float(np.mean(dx_in_original_order > 0))
    if positive_ratio < cfg.require_monotonic_ratio:
        return []

    positive_dt = dx_in_original_order[dx_in_original_order > 0]
    if positive_dt.size == 0:
        return []

    global_median = float(np.nanmedian(positive_dt))
    gaps: list[TimeGap] = []

    for i, dxi in enumerate(dx_in_original_order):
        if not np.isfinite(dxi) or dxi <= 0:
            continue

        if cfg.use_local_median:
            left = max(0, i - cfg.local_window // 2)
            right = min(len(dx_in_original_order), i + cfg.local_window // 2 + 1)
            local = dx_in_original_order[left:right]
            local = local[np.isfinite(local) & (local > 0)]
            base_dx = float(np.nanmedian(local)) if local.size else global_median
        else:
            base_dx = global_median

        threshold = cfg.factor * base_dx
        min_gap = cfg.min_abs_gap if cfg.min_abs_gap is not None else cfg.min_gap_seconds
        if min_gap is not None:
            threshold = max(threshold, float(min_gap))

        if dxi > threshold:
            left_original = int(valid_idx[i])
            right_original = int(valid_idx[i + 1])
            gaps.append(
                TimeGap(
                    left_index=left_original,
                    right_index=right_original,
                    left_x=float(x[left_original]),
                    right_x=float(x[right_original]),
                    dx=float(dxi),
                    threshold=float(threshold),
                )
            )

    if cfg.max_regions is not None:
        max_regions = max(0, int(cfg.max_regions))
        if max_regions == 0:
            return []
        if len(gaps) > max_regions:
            gaps = sorted(gaps, key=lambda gap: gap.dx, reverse=True)[:max_regions]
            gaps = sorted(gaps, key=lambda gap: gap.left_index)

    return gaps


def build_gap_broken_line_arrays(
    x,
    y,
    display_indices,
    gaps,
) -> tuple[np.ndarray, np.ndarray]:
    """Build display-only arrays with NaN breaks at original x-axis gaps."""
    x_arr = np.asarray(x, dtype=float)
    y_arr = np.asarray(y, dtype=float)
    idx = np.asarray(display_indices, dtype=int)

    idx_set = set(int(i) for i in idx)
    gap_left_to_right = {int(gap.left_index): int(gap.right_index) for gap in gaps}

    x_out: list[float] = []
    y_out: list[float] = []
    for pos, index in enumerate(idx):
        i = int(index)
        x_out.append(float(x_arr[i]))
        y_out.append(float(y_arr[i]))

        next_i = int(idx[pos + 1]) if pos + 1 < len(idx) else None
        if i in gap_left_to_right:
            right_i = gap_left_to_right[i]
            if next_i == right_i or right_i in idx_set:
                x_out.append(float("nan"))
                y_out.append(float("nan"))

    return np.asarray(x_out, dtype=float), np.asarray(y_out, dtype=float)
