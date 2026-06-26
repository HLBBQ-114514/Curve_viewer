from __future__ import annotations

from PyQt5.QtWidgets import QVBoxLayout, QWidget

from curve_viewer.core.curve_config import PlotDisplayOptions, PlotViewConfig
from curve_viewer.core.plot_enums import normalize_x_axis_mode
from curve_viewer.core.view_state import PlotViewState
from curve_viewer.ui.plot_widget import CurvePlotWidget


class PlotTabPage(QWidget):
    """A single plot page. State lives in PlotViewState; UI lives in PlotWidget."""

    def __init__(
        self,
        view_id: str,
        title: str,
        display_options: PlotDisplayOptions | None = None,
        view_config: PlotViewConfig | None = None,
        state: PlotViewState | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        if state is not None:
            self.state = state
        elif view_config is not None:
            self.state = PlotViewState.from_view_config(
                view_config,
                display_options=display_options or view_config.display_options,
                title=title or view_config.title,
            )
        else:
            self.state = PlotViewState(
                view_id=view_id,
                title=title,
                display_options=(display_options or PlotDisplayOptions()).normalized(),
            )

        self.plot_widget = CurvePlotWidget()
        self.plot_widget.apply_display_options(self.state.display_options, refresh=False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.plot_widget)

    @property
    def view_id(self) -> str:
        return self.state.view_id

    @property
    def title(self) -> str:
        return self.state.title

    @title.setter
    def title(self, value: str) -> None:
        self.state.title = str(value)

    @property
    def display_options(self) -> PlotDisplayOptions:
        return self.state.display_options

    @display_options.setter
    def display_options(self, value: PlotDisplayOptions) -> None:
        self.set_display_options(value)

    @property
    def current_view_config(self) -> PlotViewConfig | None:
        return self.state.to_view_config()

    @current_view_config.setter
    def current_view_config(self, value: PlotViewConfig | None) -> None:
        self.set_view_config(value)

    @property
    def current_source_id(self) -> str:
        return self.state.source_id or ""

    @current_source_id.setter
    def current_source_id(self, value: str) -> None:
        self.state.source_id = value or None

    @property
    def x_column(self) -> str:
        return self.state.x_column

    @x_column.setter
    def x_column(self, value: str) -> None:
        self.state.x_column = value or ""

    @property
    def y_columns(self) -> list[str]:
        return self.state.y_columns

    @y_columns.setter
    def y_columns(self, value: list[str]) -> None:
        self.state.y_columns = list(value or [])

    @property
    def view_range(self):
        return self.state.view_range

    @view_range.setter
    def view_range(self, value) -> None:
        self.state.view_range = value

    @property
    def x_range_selection_enabled(self) -> bool:
        return self.state.x_range_selection_enabled

    @x_range_selection_enabled.setter
    def x_range_selection_enabled(self, value: bool) -> None:
        self.state.x_range_selection_enabled = bool(value)

    @property
    def x_range_selection(self) -> tuple[float, float] | None:
        return self.state.x_range_selection

    @x_range_selection.setter
    def x_range_selection(self, value: tuple[float, float] | None) -> None:
        self.state.x_range_selection = _ordered_range(value) if value is not None else None

    @property
    def x_range_filter(self) -> tuple[float, float] | None:
        return self.state.x_range_filter

    @x_range_filter.setter
    def x_range_filter(self, value: tuple[float, float] | None) -> None:
        self.state.x_range_filter = _ordered_range(value) if value is not None else None

    @property
    def x_range_axis_mode(self) -> str:
        return self.state.x_range_axis_mode

    @x_range_axis_mode.setter
    def x_range_axis_mode(self, value: str) -> None:
        self.state.x_range_axis_mode = normalize_x_axis_mode(value)

    @property
    def dirty(self) -> bool:
        return self.state.dirty

    @dirty.setter
    def dirty(self, value: bool) -> None:
        self.state.dirty = bool(value)

    @property
    def last_request_id(self) -> str:
        return self.state.latest_request_id

    @last_request_id.setter
    def last_request_id(self, value: str) -> None:
        self.state.latest_request_id = value or ""

    def set_display_options(self, options: PlotDisplayOptions) -> None:
        self.state.display_options = options.normalized()
        self.plot_widget.apply_display_options(self.state.display_options, refresh=False)

    def set_view_config(self, view_config: PlotViewConfig | None) -> None:
        self.state.set_view_config(view_config)

    def clear_plot_state(self) -> None:
        self.plot_widget.clear_plot()
        self.state.set_view_config(None)
        self.state.view_range = None
        self.state.x_range_axis_mode = self.state.display_options.x_axis_mode

    def capture_view_range(self) -> None:
        self.state.view_range = self.plot_widget.capture_view_range()

    def clone_view_config(self, new_view_id: str, title: str) -> PlotViewConfig | None:
        cloned_state = self.state.clone_for_new_view(new_view_id, title)
        return cloned_state.to_view_config()

    def set_x_range_selection(self, selection: tuple[float, float] | None) -> None:
        self.state.x_range_selection = _ordered_range(selection) if selection is not None else None
        self.state.x_range_axis_mode = self.state.display_options.x_axis_mode

    def clear_x_range_selection(self) -> None:
        self.state.x_range_selection_enabled = False
        self.state.x_range_selection = None
        self.plot_widget.clear_x_range_selection()


def _ordered_range(values: tuple[float, float]) -> tuple[float, float]:
    left, right = values
    return (float(min(left, right)), float(max(left, right)))
