from __future__ import annotations

import numpy as np

from curve_viewer.core.downsample import downsample_min_max


def test_small_data_is_not_downsampled() -> None:
    x = np.arange(10)
    y = np.arange(10) * 2

    x_ds, y_ds = downsample_min_max(x, y, max_points=100)

    np.testing.assert_array_equal(x_ds, x)
    np.testing.assert_array_equal(y_ds, y)


def test_large_data_is_reduced() -> None:
    x = np.arange(10000)
    y = np.sin(x / 100)

    x_ds, y_ds = downsample_min_max(x, y, max_points=1000)

    assert len(x_ds) <= 1000
    assert len(y_ds) == len(x_ds)


def test_min_max_downsample_preserves_spike() -> None:
    x = np.arange(10000)
    y = np.zeros(10000)
    y[4321] = 999.0

    x_ds, y_ds = downsample_min_max(x, y, max_points=1000)

    assert len(x_ds) <= 1000
    assert y_ds.max() == 999.0
    assert x_ds[np.argmax(y_ds)] == 4321
