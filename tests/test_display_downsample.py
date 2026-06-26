from __future__ import annotations

import numpy as np
import pandas as pd

from curve_viewer.core.display_downsample import (
    DownsampleConfig,
    adaptive_downsample_indices,
    build_display_mandatory_indices,
    downsample_for_display,
    downsample_indices_for_display,
    make_downsample_cache_key,
)
from curve_viewer.core.plot_enums import DOWNSAMPLE_LTTB, DOWNSAMPLE_MIN_MAX, DOWNSAMPLE_NONE, DOWNSAMPLE_STRIDE
from curve_viewer.core.time_gap_detection import TimeGapConfig, build_gap_broken_line_arrays, detect_time_gaps


def test_detect_time_gaps_keeps_original_indices() -> None:
    x = [0, 1, 2, 3, 100, 101, 102]

    gaps = detect_time_gaps(x)

    assert len(gaps) == 1
    assert gaps[0].left_index == 3
    assert gaps[0].right_index == 4
    assert gaps[0].left_x == 3
    assert gaps[0].right_x == 100


def test_detect_time_gaps_ignores_small_irregular_sampling() -> None:
    x = [0.0, 1.0, 2.2, 3.1, 4.4, 5.2, 6.5, 7.4]

    gaps = detect_time_gaps(x)

    assert gaps == []


def test_detect_time_gaps_respects_min_gap_seconds() -> None:
    x = [0.0, 1.0, 2.0, 30.0, 31.0]

    gaps = detect_time_gaps(x, config=TimeGapConfig(factor=10.0, min_gap_seconds=60.0))

    assert gaps == []


def test_detect_time_gaps_limits_to_largest_regions() -> None:
    x = [0.0, 1.0, 30.0, 31.0, 100.0, 101.0, 300.0]

    gaps = detect_time_gaps(x, config=TimeGapConfig(factor=2.0, max_regions=1, use_local_median=False))

    assert len(gaps) == 1
    assert gaps[0].left_x == 101.0
    assert gaps[0].right_x == 300.0


def test_adaptive_downsample_does_not_drop_sparse_region_completely() -> None:
    dense_x = np.linspace(0.0, 10.0, 5000)
    sparse_x = np.array([100.0, 200.0, 300.0])
    x = np.concatenate([dense_x, sparse_x])
    y = np.sin(x)

    indices = adaptive_downsample_indices(
        x,
        y,
        x_min=0.0,
        x_max=300.0,
        pixel_width=120,
        config=DownsampleConfig(max_points_without_downsample=200),
    )

    assert any(index >= len(dense_x) for index in indices)


def test_adaptive_downsample_preserves_local_spike() -> None:
    x = np.linspace(0.0, 100.0, 10000)
    y = np.zeros_like(x)
    spike_index = 4321
    y[spike_index] = 999.0

    indices = adaptive_downsample_indices(
        x,
        y,
        x_min=0.0,
        x_max=100.0,
        pixel_width=300,
        config=DownsampleConfig(max_points_without_downsample=500),
    )

    assert spike_index in set(indices.tolist())


def test_downsample_none_keeps_all_points() -> None:
    x = np.arange(100, dtype=float)
    y = np.sin(x)

    x_ds, y_ds = downsample_for_display(x, y, max_points=10, method=DOWNSAMPLE_NONE)

    assert x_ds.size == 100
    np.testing.assert_array_equal(x_ds, x)
    np.testing.assert_array_equal(y_ds, y)


def test_downsample_stride_limits_points() -> None:
    x = np.arange(1000, dtype=float)
    y = np.sin(x)

    indices = downsample_indices_for_display(
        x,
        y,
        x_min=0.0,
        x_max=999.0,
        pixel_width=100,
        max_points=50,
        method=DOWNSAMPLE_STRIDE,
    )

    assert indices.size <= 50
    assert indices[0] == 0
    assert indices[-1] == 999


def test_downsample_min_max_preserves_extreme_point() -> None:
    x = np.linspace(0.0, 100.0, 10000)
    y = np.zeros_like(x)
    spike_index = 6789
    y[spike_index] = -999.0

    indices = downsample_indices_for_display(
        x,
        y,
        x_min=0.0,
        x_max=100.0,
        pixel_width=200,
        max_points=500,
        method=DOWNSAMPLE_MIN_MAX,
    )

    assert spike_index in set(indices.tolist())


def test_downsample_lttb_limits_points_and_keeps_first_last() -> None:
    x = np.arange(1000, dtype=float)
    y = np.sin(x / 20.0)

    indices = downsample_indices_for_display(
        x,
        y,
        x_min=0.0,
        x_max=999.0,
        pixel_width=100,
        max_points=80,
        method=DOWNSAMPLE_LTTB,
    )

    assert indices.size <= 80
    assert indices[0] == 0
    assert indices[-1] == 999


def test_gap_boundary_indices_are_mandatory_for_display() -> None:
    x = np.array([0, 1, 2, 50, 51, 52], dtype=float)
    y = np.arange(len(x), dtype=float)
    gaps = detect_time_gaps(x)
    mandatory = build_display_mandatory_indices(
        x,
        x_min=0.0,
        x_max=52.0,
        gap_indices=[i for gap in gaps for i in (gap.left_index, gap.right_index)],
    )
    indices = adaptive_downsample_indices(
        x,
        y,
        x_min=0.0,
        x_max=52.0,
        pixel_width=3,
        config=DownsampleConfig(max_points_without_downsample=2),
        mandatory_indices=mandatory,
    )

    assert gaps[0].left_index in indices
    assert gaps[0].right_index in indices


def test_build_gap_broken_line_arrays_inserts_nan_without_mutating_source() -> None:
    x = np.array([0, 1, 2, 50, 51], dtype=float)
    y = np.array([10, 11, 12, 13, 14], dtype=float)
    x_original = x.copy()
    y_original = y.copy()
    gaps = detect_time_gaps(x)

    x_display, y_display = build_gap_broken_line_arrays(x, y, np.arange(len(x)), gaps)

    assert np.isnan(x_display).any()
    assert np.isnan(y_display).any()
    np.testing.assert_array_equal(x, x_original)
    np.testing.assert_array_equal(y, y_original)


def test_downsample_cache_key_changes_with_visible_x_range() -> None:
    key_full = make_downsample_cache_key(
        curve_id="c1",
        x_column="x",
        y_column="y",
        x_min=0.0,
        x_max=100.0,
        pixel_width=800,
        plot_mode="auto",
    )
    key_zoom = make_downsample_cache_key(
        curve_id="c1",
        x_column="x",
        y_column="y",
        x_min=10.0,
        x_max=20.0,
        pixel_width=800,
        plot_mode="auto",
    )

    assert key_full != key_zoom


def test_prepare_style_display_arrays_do_not_pollute_dataframe_like_data() -> None:
    dataframe = pd.DataFrame({"x": [0.0, 1.0, 2.0, 50.0], "y": [1.0, 2.0, 3.0, 4.0]})
    original = dataframe.copy(deep=True)
    gaps = detect_time_gaps(dataframe["x"])
    _x_display, _y_display = build_gap_broken_line_arrays(
        dataframe["x"],
        dataframe["y"],
        np.arange(len(dataframe)),
        gaps,
    )

    pd.testing.assert_frame_equal(dataframe, original)
