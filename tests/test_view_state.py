from __future__ import annotations

from curve_viewer.core.curve_config import PlotCurveConfig, PlotDisplayOptions, PlotViewConfig
from curve_viewer.core.plot_enums import X_AXIS_MODE_RAW, X_AXIS_MODE_RELATIVE_HOURS, Y_AXIS_RIGHT
from curve_viewer.core.view_state import PlotViewState


def test_plot_view_state_defaults_are_lightweight() -> None:
    state = PlotViewState(view_id="view-1", title="Plot 1")

    assert state.view_id == "view-1"
    assert state.title == "Plot 1"
    assert state.source_id is None
    assert state.x_column == ""
    assert state.y_columns == []
    assert state.display_options.x_axis_mode == X_AXIS_MODE_RAW
    assert state.curve_configs == {}
    assert not hasattr(state, "dataframe")
    assert not hasattr(state, "plot_widget")


def test_plot_view_state_clone_preserves_curve_options_and_axis() -> None:
    curve = PlotCurveConfig(source_id="source-1", x_column="x", y_column="y", axis=Y_AXIS_RIGHT)
    state = PlotViewState(
        view_id="view-1",
        title="Plot 1",
        source_id="source-1",
        x_column="x",
        y_columns=["y"],
        display_options=PlotDisplayOptions(x_axis_mode=X_AXIS_MODE_RELATIVE_HOURS),
        curve_configs={curve.curve_id: curve},
    )

    cloned = state.clone_for_new_view("view-2", "Plot 2")

    assert cloned.view_id == "view-2"
    assert cloned.title == "Plot 2"
    assert cloned.source_id == "source-1"
    assert cloned.x_column == "x"
    assert cloned.y_columns == ["y"]
    assert cloned.display_options.x_axis_mode == X_AXIS_MODE_RELATIVE_HOURS
    assert next(iter(cloned.curve_configs.values())).axis == Y_AXIS_RIGHT
    assert not hasattr(cloned, "dataframe")


def test_plot_view_state_clone_with_x_range_sets_filter_and_mode() -> None:
    state = PlotViewState(view_id="view-1", title="Plot 1", x_range_selection=(5.0, 1.0))

    cloned = state.clone_with_x_range("view-2", "Range", (10.0, 2.0), X_AXIS_MODE_RELATIVE_HOURS)

    assert cloned.view_id == "view-2"
    assert cloned.title == "Range"
    assert cloned.x_range_filter == (2.0, 10.0)
    assert cloned.x_range_axis_mode == X_AXIS_MODE_RELATIVE_HOURS
    assert cloned.x_range_selection is None
    assert cloned.x_range_selection_enabled is False


def test_plot_view_state_from_and_to_view_config_use_english_keys() -> None:
    curve = PlotCurveConfig(source_id="source-1", x_column="x", y_column="y", axis="右轴")
    view_config = PlotViewConfig(view_id="view-1", title="Plot", curves=[curve])

    state = PlotViewState.from_view_config(view_config)
    roundtrip = state.to_view_config()

    assert state.x_range_axis_mode == X_AXIS_MODE_RAW
    assert next(iter(state.curve_configs.values())).axis == Y_AXIS_RIGHT
    assert roundtrip is not None
    assert roundtrip.view_id == "view-1"
    assert roundtrip.curves[0].axis == Y_AXIS_RIGHT
