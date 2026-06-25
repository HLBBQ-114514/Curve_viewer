from __future__ import annotations

from copy import deepcopy
from dataclasses import replace

from PyQt5.QtWidgets import QVBoxLayout, QWidget

from curve_viewer.core.curve_config import PlotDisplayOptions, PlotViewConfig
from curve_viewer.ui.plot_widget import CurvePlotWidget


class PlotTabPage(QWidget):
    """A single plot page. It stores only view state and source references."""

    def __init__(
        self,
        view_id: str,
        title: str,
        display_options: PlotDisplayOptions | None = None,
        view_config: PlotViewConfig | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.view_id = view_id
        self.title = title
        self.display_options = (display_options or PlotDisplayOptions()).normalized()
        self.current_view_config = view_config
        self.current_source_id = ""
        self.x_column = ""
        self.y_columns: list[str] = []
        self.view_range = None
        self.x_range_selection_enabled = False
        self.x_range_selection: tuple[float, float] | None = None
        self.x_range_filter: tuple[float, float] | None = None
        self.x_range_axis_mode = self.display_options.x_axis_mode
        self.dirty = False
        self.last_request_id = ""

        self.plot_widget = CurvePlotWidget()
        self.plot_widget.apply_display_options(self.display_options, refresh=False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.plot_widget)

        if view_config is not None:
            self.set_view_config(view_config)

    def set_display_options(self, options: PlotDisplayOptions) -> None:
        self.display_options = options.normalized()
        self.plot_widget.apply_display_options(self.display_options, refresh=False)
        if self.current_view_config is not None:
            self.current_view_config.display_options = replace(self.display_options)

    def set_view_config(self, view_config: PlotViewConfig | None) -> None:
        self.current_view_config = view_config
        if view_config is None:
            self.current_source_id = ""
            self.x_column = ""
            self.y_columns = []
            self.dirty = False
            self.clear_x_range_selection()
            self.x_range_filter = None
            return

        view_config.view_id = self.view_id
        view_config.display_options = replace(self.display_options)
        self.title = view_config.title or self.title
        if view_config.curves:
            first_curve = view_config.curves[0]
            self.current_source_id = first_curve.source_id
            self.x_column = first_curve.x_column
            self.y_columns = [curve.y_column for curve in view_config.curves]
        self.dirty = True

    def clear_plot_state(self) -> None:
        self.plot_widget.clear_plot()
        self.current_view_config = None
        self.current_source_id = ""
        self.x_column = ""
        self.y_columns = []
        self.view_range = None
        self.x_range_selection_enabled = False
        self.x_range_selection = None
        self.x_range_filter = None
        self.x_range_axis_mode = self.display_options.x_axis_mode
        self.dirty = False
        self.last_request_id = ""

    def capture_view_range(self) -> None:
        self.view_range = self.plot_widget.capture_view_range()

    def clone_view_config(self, new_view_id: str, title: str) -> PlotViewConfig | None:
        if self.current_view_config is None:
            return None
        view_config = deepcopy(self.current_view_config)
        view_config.view_id = new_view_id
        view_config.title = title
        view_config.display_options = replace(self.display_options)
        return view_config

    def set_x_range_selection(self, selection: tuple[float, float] | None) -> None:
        if selection is None:
            self.x_range_selection = None
            return
        left, right = selection
        self.x_range_selection = (float(min(left, right)), float(max(left, right)))
        self.x_range_axis_mode = self.display_options.x_axis_mode

    def clear_x_range_selection(self) -> None:
        self.x_range_selection_enabled = False
        self.x_range_selection = None
        self.plot_widget.clear_x_range_selection()
