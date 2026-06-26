from __future__ import annotations

from dataclasses import replace

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import QTabWidget

from curve_viewer.core.curve_config import PlotDisplayOptions, PlotViewConfig
from curve_viewer.core.view_state import PlotViewState
from curve_viewer.ui.plot_tab_page import PlotTabPage


class PlotBrowserWidget(QTabWidget):
    current_page_changed = pyqtSignal(object)
    page_closed = pyqtSignal(str)

    def __init__(self, default_display_options: PlotDisplayOptions | None = None, parent=None) -> None:
        super().__init__(parent)
        self._default_display_options = (default_display_options or PlotDisplayOptions()).normalized()
        self._next_index = 1
        self.setTabsClosable(True)
        self.setMovable(False)
        self.tabCloseRequested.connect(self.close_plot_index)
        self.currentChanged.connect(self._emit_current_page_changed)
        self.add_plot_view(make_current=True)

    def add_plot_view(
        self,
        title: str | None = None,
        display_options: PlotDisplayOptions | None = None,
        view_config: PlotViewConfig | None = None,
        state: PlotViewState | None = None,
        make_current: bool = True,
    ) -> PlotTabPage:
        view_id = state.view_id if state is not None else (view_config.view_id if view_config is not None else PlotViewConfig().view_id)
        page_title = title or (state.title if state is not None else f"? {self._next_index}")
        self._next_index += 1
        options = (display_options or self._default_display_options).normalized()
        page = PlotTabPage(
            view_id=view_id,
            title=page_title,
            display_options=replace(options),
            view_config=view_config,
            state=state,
        )
        index = self.addTab(page, page_title)
        if make_current:
            self.setCurrentIndex(index)
        return page

    def current_plot_page(self) -> PlotTabPage | None:
        widget = self.currentWidget()
        return widget if isinstance(widget, PlotTabPage) else None

    def current_view_id(self) -> str | None:
        page = self.current_plot_page()
        return page.view_id if page is not None else None

    def get_plot_page(self, view_id: str) -> PlotTabPage | None:
        for index in range(self.count()):
            page = self.widget(index)
            if isinstance(page, PlotTabPage) and page.view_id == view_id:
                return page
        return None

    def get_view_config(self, view_id: str) -> PlotViewConfig | None:
        page = self.get_plot_page(view_id)
        return page.current_view_config if page is not None else None

    def get_view_state(self, view_id: str) -> PlotViewState | None:
        page = self.get_plot_page(view_id)
        return page.state if page is not None else None

    def duplicate_current_view(self) -> PlotTabPage | None:
        current = self.current_plot_page()
        if current is None:
            return None
        title = f"{current.title} - ??"
        placeholder = PlotViewConfig(title=title)
        state = current.state.clone_for_new_view(placeholder.view_id, title)
        page = self.add_plot_view(title=title, state=state, make_current=True)
        if page.x_range_selection_enabled and page.x_range_selection is not None:
            page.plot_widget.set_x_range_selection(*page.x_range_selection)
        return page

    def add_x_range_view(
        self,
        source_page: PlotTabPage,
        title: str,
        x_range_filter: tuple[float, float],
        axis_mode: str,
        make_current: bool = True,
    ) -> PlotTabPage:
        placeholder = PlotViewConfig(title=title)
        state = source_page.state.clone_with_x_range(placeholder.view_id, title, x_range_filter, axis_mode)
        return self.add_plot_view(title=title, state=state, make_current=make_current)

    def rename_current_view(self, title: str) -> None:
        page = self.current_plot_page()
        if page is None:
            return
        page.title = title
        self.setTabText(self.currentIndex(), title)

    def close_current_view(self) -> None:
        self.close_plot_index(self.currentIndex())

    def close_plot_view(self, view_id: str) -> None:
        for index in range(self.count()):
            page = self.widget(index)
            if isinstance(page, PlotTabPage) and page.view_id == view_id:
                self.close_plot_index(index)
                return

    def close_plot_index(self, index: int) -> None:
        if index < 0 or index >= self.count():
            return
        page = self.widget(index)
        view_id = page.view_id if isinstance(page, PlotTabPage) else ""
        self.removeTab(index)
        if page is not None:
            page.deleteLater()
        self.page_closed.emit(view_id)
        if self.count() == 0:
            self.add_plot_view(make_current=True)
        else:
            self._emit_current_page_changed(self.currentIndex())

    def clear_all_views(self) -> PlotTabPage:
        while self.count() > 0:
            page = self.widget(0)
            self.removeTab(0)
            if page is not None:
                page.deleteLater()
        return self.add_plot_view(make_current=True)

    def _emit_current_page_changed(self, index: int) -> None:
        page = self.widget(index) if 0 <= index < self.count() else None
        self.current_page_changed.emit(page if isinstance(page, PlotTabPage) else None)
