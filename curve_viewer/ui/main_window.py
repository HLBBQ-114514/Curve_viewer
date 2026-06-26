from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
from PyQt5.QtCore import QSignalBlocker, QThread, Qt
from PyQt5.QtWidgets import (
    QAction,
    QFileDialog,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QSplitter,
    QStatusBar,
    QToolBar,
)

from curve_viewer.core.column_detect import detect_columns
from curve_viewer.core.curve_config import PlotCurveConfig, PlotDisplayOptions, PlotViewConfig
from curve_viewer.core.data_source import CurveDataSource, build_data_source
from curve_viewer.core.folder_index import (
    FILE_STATE_DATA_LOADING,
    FILE_STATE_FAILED,
    FILE_STATE_INDEXED,
    FILE_STATE_LOADED,
    FILE_STATE_METADATA_LOADED,
    FILE_STATE_METADATA_LOADING,
    FolderFileEntry,
    scan_folder_for_data_files,
)
from curve_viewer.core.import_csv import load_csv
from curve_viewer.core.import_excel import list_excel_sheets, load_excel
from curve_viewer.core.plot_enums import (
    COLOR_SCHEME_HIGH_CONTRAST,
    COLOR_SCHEME_SOFT,
    CURVE_NAME_FILE_X_Y,
    CURVE_NAME_Y_ONLY,
    DOWNSAMPLE_NONE,
    DRAW_MODE_LINE,
    DRAW_MODE_LINE_POINTS,
    DRAW_MODE_POINTS,
    X_AXIS_MODE_ABSOLUTE_DATETIME,
    X_AXIS_MODE_RELATIVE_DAYS,
    X_AXIS_MODE_RELATIVE_HOURS,
    X_AXIS_MODE_RELATIVE_MINUTES,
    X_AXIS_MODE_RELATIVE_SECONDS,
    Y_AXIS_LEFT,
    Y_AXIS_RIGHT,
    normalize_y_axis,
)
from curve_viewer.core.session import CurveViewerSession
from curve_viewer.core.settings_manager import AppSettings, load_app_settings, save_app_settings
from curve_viewer.core.time_convert import convert_x_series_for_plot
from curve_viewer.core.view_state import PlotViewState
from curve_viewer.ui.curve_config_panel import CurveConfigPanel
from curve_viewer.ui.export_worker import ExportRequest, ExportWorker
from curve_viewer.ui.folder_file_worker import DataLoadRequest, DataLoadWorker, MetadataRequest, MetadataWorker
from curve_viewer.ui.import_worker import ImportRequest, ImportWorker
from curve_viewer.ui.plot_browser_widget import PlotBrowserWidget
from curve_viewer.ui.plot_prepare_worker import PlotPrepareRequest, PlotPrepareWorker
from curve_viewer.ui.plot_tab_page import PlotTabPage
from curve_viewer.ui.plot_view_settings_dialog import PlotViewSettingsDialog
from curve_viewer.ui.plot_widget import DEFAULT_COLORS, HIGH_CONTRAST_COLORS, SOFT_COLORS
from curve_viewer.ui.texts import downsample_method_label


class MainWindow(QMainWindow):
    def __init__(self, parent=None, settings_path: Path | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Curve Viewer")
        self._settings_path = settings_path
        self.app_settings: AppSettings = load_app_settings(settings_path)
        self.resize(self.app_settings.window_width, self.app_settings.window_height)

        self.session = CurveViewerSession()
        self.display_options = self.app_settings.plot_display.normalized()
        self.settings_dialog: PlotViewSettingsDialog | None = None
        self.current_view_config: PlotViewConfig | None = None
        self._current_curve_payloads: list[dict] = []
        self._current_curve_configs: dict[str, PlotCurveConfig] = {}
        self._import_thread: QThread | None = None
        self._import_worker: ImportWorker | None = None
        self._import_progress_dialog: QProgressDialog | None = None
        self._last_import_traceback = ""
        self._plot_prepare_thread: QThread | None = None
        self._plot_prepare_worker: PlotPrepareWorker | None = None
        self._plot_prepare_preserve_view = False
        self._plot_prepare_disable_actions = True
        self._last_plot_prepare_traceback = ""
        self._export_thread: QThread | None = None
        self._export_worker: ExportWorker | None = None
        self._export_progress_dialog: QProgressDialog | None = None
        self._last_export_traceback = ""
        self._folder_entries: dict[str, FolderFileEntry] = {}
        self._metadata_thread: QThread | None = None
        self._metadata_worker: MetadataWorker | None = None
        self._data_load_thread: QThread | None = None
        self._data_load_worker: DataLoadWorker | None = None
        self._pending_plot_after_load = False
        self._pending_plot_entry_id = ""
        self._range_plot_counter = 1

        self.source_list = QListWidget()
        self.plot_browser = PlotBrowserWidget(self.display_options)
        self.plot_widget = self.current_plot_page().plot_widget
        self._connect_plot_page_signals(self.current_plot_page())
        self.config_panel = CurveConfigPanel()

        self._build_toolbar()
        self._build_layout()
        if self.app_settings.window_maximized:
            self.setWindowState(self.windowState() | Qt.WindowMaximized)
        self.setStatusBar(QStatusBar(self))
        self.statusBar().showMessage("灏辩华")

        self.source_list.currentItemChanged.connect(self._on_source_changed)
        self.plot_browser.current_page_changed.connect(self._on_plot_page_changed)
        self.plot_browser.page_closed.connect(self._on_plot_page_closed)
        self.config_panel.curve_visibility_changed.connect(self.on_curve_visibility_changed)
        self.config_panel.curve_name_changed.connect(self.on_curve_name_changed)
        self.config_panel.curve_style_changed.connect(self.on_curve_style_changed)
        self.config_panel.curve_axis_changed.connect(self.on_curve_axis_changed)
        self.apply_plot_display_options(self.display_options, refresh_current_plot=False, save_settings=False)
        self._on_plot_page_changed(self.current_plot_page())

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Main Toolbar", self)
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        self.import_csv_action = QAction("导入 CSV", self)
        self.import_csv_action.triggered.connect(self.import_csv_file)
        toolbar.addAction(self.import_csv_action)

        self.import_excel_action = QAction("导入 Excel", self)
        self.import_excel_action.triggered.connect(self.import_excel_file)
        toolbar.addAction(self.import_excel_action)

        self.open_folder_action = QAction("选择文件夹", self)
        self.open_folder_action.triggered.connect(self.select_data_folder)
        toolbar.addAction(self.open_folder_action)

        toolbar.addSeparator()

        self.new_plot_action = QAction("新建图", self)
        self.new_plot_action.triggered.connect(self.new_plot_view)
        toolbar.addAction(self.new_plot_action)

        self.duplicate_plot_action = QAction("复制图", self)
        self.duplicate_plot_action.triggered.connect(self.duplicate_current_plot_view)
        toolbar.addAction(self.duplicate_plot_action)

        self.rename_plot_action = QAction("重命名图", self)
        self.rename_plot_action.triggered.connect(self.rename_current_plot_view)
        toolbar.addAction(self.rename_plot_action)

        self.close_plot_tab_action = QAction("关闭图", self)
        self.close_plot_tab_action.triggered.connect(self.close_current_plot_view)
        toolbar.addAction(self.close_plot_tab_action)

        toolbar.addSeparator()

        self.plot_action = QAction("绘图", self)
        self.plot_action.triggered.connect(self.plot_current_source)
        toolbar.addAction(self.plot_action)

        self.full_view_action = QAction("全图", self)
        self.full_view_action.triggered.connect(self.reset_current_view)
        toolbar.addAction(self.full_view_action)

        self.x_range_select_action = QAction("X区间选择", self)
        self.x_range_select_action.setCheckable(True)
        self.x_range_select_action.triggered.connect(self.toggle_x_range_selection)
        toolbar.addAction(self.x_range_select_action)

        self.clear_x_range_action = QAction("清除区间", self)
        self.clear_x_range_action.triggered.connect(self.clear_current_x_range_selection)
        toolbar.addAction(self.clear_x_range_action)

        self.create_range_plot_action = QAction("区间生成新图", self)
        self.create_range_plot_action.triggered.connect(self.create_plot_from_x_range)
        toolbar.addAction(self.create_range_plot_action)

        self.show_grid_action = QAction("显示网格", self)
        self.show_grid_action.setCheckable(True)
        self.show_grid_action.triggered.connect(self.update_display_options_from_toolbar)
        toolbar.addAction(self.show_grid_action)

        self.show_legend_action = QAction("显示图例", self)
        self.show_legend_action.setCheckable(True)
        self.show_legend_action.triggered.connect(self.update_display_options_from_toolbar)
        toolbar.addAction(self.show_legend_action)

        self.show_symbols_action = QAction("显示点标记", self)
        self.show_symbols_action.setCheckable(True)
        self.show_symbols_action.triggered.connect(self.update_display_options_from_toolbar)
        toolbar.addAction(self.show_symbols_action)

        self.settings_action = QAction("绘图视图设置", self)
        self.settings_action.triggered.connect(self.open_plot_view_settings)
        toolbar.addAction(self.settings_action)

        toolbar.addSeparator()

        self.clear_plot_action = QAction("清空当前图", self)
        self.clear_plot_action.triggered.connect(self.clear_current_plot)
        toolbar.addAction(self.clear_plot_action)

        self.clear_current_file_action = QAction("清空当前文件", self)
        self.clear_current_file_action.triggered.connect(self.clear_current_file)
        toolbar.addAction(self.clear_current_file_action)

        self.clear_all_action = QAction("清空全部", self)
        self.clear_all_action.triggered.connect(self.clear_all)
        toolbar.addAction(self.clear_all_action)

        self.export_png_action = QAction("导出 PNG", self)
        self.export_png_action.triggered.connect(self.export_png)
        toolbar.addAction(self.export_png_action)

        self.export_data_action = QAction("导出当前图页数据", self)
        self.export_data_action.triggered.connect(self.export_current_plot_data)
        toolbar.addAction(self.export_data_action)

        toolbar.addSeparator()

        self.exit_action = QAction("退出", self)
        self.exit_action.triggered.connect(self.close)
        toolbar.addAction(self.exit_action)

    def _build_layout(self) -> None:
        splitter = QSplitter(Qt.Horizontal, self)
        self.source_list.setMinimumWidth(180)
        self.source_list.setMaximumWidth(320)
        self.config_panel.setMinimumWidth(380)

        splitter.addWidget(self.source_list)
        splitter.addWidget(self.plot_browser)
        splitter.addWidget(self.config_panel)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)

        self.setCentralWidget(splitter)

    def current_plot_page(self) -> PlotTabPage:
        page = self.plot_browser.current_plot_page()
        if page is None:
            page = self.plot_browser.add_plot_view(make_current=True)
        self._connect_plot_page_signals(page)
        return page

    def current_view_state(self) -> PlotViewState | None:
        page = self.plot_browser.current_plot_page()
        return page.state if page is not None else None

    def update_current_view_state(self, **patch) -> None:
        page = self.current_plot_page()
        for key, value in patch.items():
            if hasattr(page.state, key):
                setattr(page.state, key, value)
        page.state.display_options = page.state.display_options.normalized()
        self.display_options = page.state.display_options
        self.current_view_config = page.current_view_config

    def mark_current_view_dirty(self) -> None:
        state = self.current_view_state()
        if state is not None:
            state.dirty = True

    def request_render_current_view(self, reason: str = "") -> bool:
        return self.refresh_current_plot(preserve_view=True)

    def apply_curve_config_update(self, curve_id: str, **patch) -> PlotCurveConfig | None:
        state = self.current_view_state()
        if state is None:
            return None
        curve = state.curve_configs.get(curve_id)
        if curve is None:
            return None
        for key, value in patch.items():
            if hasattr(curve, key):
                setattr(curve, key, value)
        state.dirty = True
        self._current_curve_configs = dict(state.curve_configs)
        return curve

    def apply_display_options_update(self, options: PlotDisplayOptions) -> None:
        page = self.current_plot_page()
        page.set_display_options(options.normalized())
        self.display_options = page.display_options.normalized()
        self.current_view_config = page.current_view_config

    def reset_current_view(self) -> None:
        self.current_plot_page().plot_widget.reset_view()

    def toggle_x_range_selection(self) -> None:
        page = self.current_plot_page()
        enabled = self.x_range_select_action.isChecked()
        if enabled and not page.plot_widget.has_visible_curves():
            self._set_x_range_action_checked(False)
            self.statusBar().showMessage("当前图页没有可选择的曲线")
            return
        page.x_range_selection_enabled = enabled
        page.plot_widget.enable_x_range_selection(enabled)
        if not enabled:
            page.set_x_range_selection(None)
            self.statusBar().showMessage("已关闭 X 区间选择")

    def clear_current_x_range_selection(self) -> None:
        page = self.current_plot_page()
        page.clear_x_range_selection()
        self._set_x_range_action_checked(False)
        self.statusBar().showMessage("已清除 X 区间")

    def create_plot_from_x_range(self) -> None:
        source_page = self.current_plot_page()
        selection = source_page.x_range_selection or source_page.plot_widget.get_x_range_selection()
        if source_page.current_view_config is None or not source_page.current_view_config.curves:
            self.statusBar().showMessage("当前图页没有可生成新区间图的曲线")
            return
        if selection is None:
            self.statusBar().showMessage("请先选择 X 区间")
            return

        row_count = self._estimate_x_range_rows(source_page, selection)
        if row_count <= 0:
            self.statusBar().showMessage("所选 X 区间内没有数据行")
            return

        title = f"{source_page.title} / 区间 {self._range_plot_counter}"
        self._range_plot_counter += 1
        if source_page.current_view_config is None:
            self.statusBar().showMessage("当前图页没有可复制的曲线配置")
            return

        page = self.plot_browser.add_x_range_view(
            source_page,
            title=title,
            x_range_filter=selection,
            axis_mode=source_page.display_options.x_axis_mode,
            make_current=True,
        )
        self._connect_plot_page_signals(page)
        view_config = page.current_view_config
        if view_config is None:
            self.statusBar().showMessage("当前图页没有可复制的曲线配置")
            return
        self.session.add_view(view_config, make_active=True)
        self._on_plot_page_changed(page)

        data_source = self.session.get_data_source(page.current_source_id)
        if data_source is None:
            self.statusBar().showMessage("区间图生成失败：数据源不存在")
            return
        self.start_plot_prepare(data_source, view_config, preserve_view=False, page=page)

    def new_plot_view(self) -> None:
        page = self.plot_browser.add_plot_view(display_options=replace(self.display_options), make_current=True)
        self._connect_plot_page_signals(page)
        page.set_display_options(self.display_options)
        self.statusBar().showMessage(f"已新建图页: {page.title}")

    def duplicate_current_plot_view(self) -> None:
        page = self.plot_browser.duplicate_current_view()
        if page is None:
            return
        self._connect_plot_page_signals(page)
        self.session.add_view(page.current_view_config, make_active=True) if page.current_view_config else None
        self._on_plot_page_changed(page)
        if page.current_view_config and page.current_source_id:
            data_source = self.session.get_data_source(page.current_source_id)
            if data_source is not None:
                self.start_plot_prepare(data_source, page.current_view_config, preserve_view=False, page=page)
        self.statusBar().showMessage(f"已复制图页: {page.title}")

    def rename_current_plot_view(self) -> None:
        page = self.current_plot_page()
        title, ok = QInputDialog.getText(self, "重命名图页", "图页名称", text=page.title)
        if ok and title.strip():
            self.plot_browser.rename_current_view(title.strip())
            self.statusBar().showMessage(f"已重命名图页: {title.strip()}")

    def close_current_plot_view(self) -> None:
        page = self.current_plot_page()
        if self._plot_prepare_worker is not None and page.last_request_id:
            self._cancel_plot_prepare()
            page.last_request_id = ""
        self.plot_browser.close_current_view()
        self.statusBar().showMessage("已关闭图页")

    def _on_plot_page_closed(self, view_id: str) -> None:
        if view_id:
            self.session.views.pop(view_id, None)
            if self.session.active_view_id == view_id:
                self.session.active_view_id = None

    def _on_plot_page_changed(self, page: PlotTabPage | None) -> None:
        if page is None:
            return
        self._connect_plot_page_signals(page)
        self.plot_widget = page.plot_widget
        self.display_options = page.display_options.normalized()
        self.current_view_config = page.current_view_config
        self._current_curve_payloads = []
        self._current_curve_configs = (
            {curve.curve_id: curve for curve in page.current_view_config.curves}
            if page.current_view_config is not None
            else {}
        )
        self.session.active_view_id = page.view_id if page.current_view_config is not None else None
        self._sync_source_and_config_panel_from_page(page)
        self.sync_toolbar_from_display_options(self.display_options)
        self._set_x_range_action_checked(page.x_range_selection_enabled)
        if self.settings_dialog is not None:
            self.settings_dialog.set_display_options(self.display_options)
        self.statusBar().showMessage(f"当前图页: {page.title}")

    def _sync_source_and_config_panel_from_page(self, page: PlotTabPage) -> None:
        if page.current_source_id:
            self._select_source_item(page.current_source_id)
            data_source = self.session.get_data_source(page.current_source_id)
        else:
            data_source = self.current_data_source()
        self.config_panel.set_data_source(data_source)
        if data_source is not None and page.x_column:
            self._set_column_selection(page.x_column, page.y_columns)
        if page.current_view_config is not None:
            self.config_panel.update_curve_table(page.current_view_config.curves)
        else:
            self.config_panel.clear_curve_table()

    def _select_source_item(self, source_id: str) -> None:
        blocker = QSignalBlocker(self.source_list)
        try:
            for row in range(self.source_list.count()):
                item = self.source_list.item(row)
                if str(item.data(Qt.UserRole)) == source_id:
                    self.source_list.setCurrentItem(item)
                    return
        finally:
            del blocker

    def _set_column_selection(self, x_column: str, y_columns: list[str]) -> None:
        x_index = self.config_panel.x_combo.findText(x_column)
        if x_index >= 0:
            self.config_panel.x_combo.setCurrentIndex(x_index)
        selected_y = set(y_columns)
        for row in range(self.config_panel.y_list.count()):
            item = self.config_panel.y_list.item(row)
            item.setSelected(str(item.data(Qt.UserRole)) in selected_y)

    def _connect_plot_page_signals(self, page: PlotTabPage) -> None:
        if not getattr(page, "_x_range_signal_connected", False):
            page.plot_widget.x_range_selection_changed.connect(self._on_x_range_selection_changed)
            page._x_range_signal_connected = True

    def _on_x_range_selection_changed(self, selection) -> None:
        page = self._page_for_plot_widget(self.sender())
        if page is None:
            return
        page.set_x_range_selection(selection)
        page.x_range_selection_enabled = selection is not None
        if page is not self.current_plot_page():
            return
        self._set_x_range_action_checked(page.x_range_selection_enabled)
        if selection is None:
            self.statusBar().showMessage("已清除 X 区间")
            return
        row_count = self._estimate_x_range_rows(page, selection)
        left, right = selection
        self.statusBar().showMessage(
            f"已选择 X 区间：{self._format_x_range_value(page, left)} ~ "
            f"{self._format_x_range_value(page, right)}，预计 {row_count} 行"
        )

    def _page_for_plot_widget(self, plot_widget) -> PlotTabPage | None:
        for index in range(self.plot_browser.count()):
            page = self.plot_browser.widget(index)
            if isinstance(page, PlotTabPage) and page.plot_widget is plot_widget:
                return page
        return None

    def _on_x_view_range_changed(self, view_range) -> None:
        page = self._page_for_plot_widget(self.sender()) or self.current_plot_page()
        if page is not None:
            page.capture_view_range()

    def _should_refresh_for_view_range(self, page: PlotTabPage, data_source: CurveDataSource, view_range) -> bool:
        try:
            x_min, x_max = float(view_range[0]), float(view_range[1])
        except Exception:
            return False
        if not np.isfinite(x_min) or not np.isfinite(x_max) or x_max <= x_min:
            return False

        new_range = (x_min, x_max)
        old_range = getattr(page, "_last_downsample_visible_range", None)
        if old_range is not None:
            old_min, old_max = old_range
            old_width = max(abs(float(old_max) - float(old_min)), 1e-12)
            new_width = abs(x_max - x_min)
            width_change = abs(new_width - old_width) / old_width
            center_shift = abs(((x_min + x_max) * 0.5) - ((old_min + old_max) * 0.5)) / old_width
            if width_change < 0.15 and center_shift < 0.30:
                return False

        key = self._downsample_view_key(page, data_source, new_range)
        if key == getattr(page, "_last_downsample_view_key", None):
            return False
        page._last_downsample_view_key = key
        page._last_downsample_visible_range = new_range
        return True

    def _downsample_view_key(
        self,
        page: PlotTabPage,
        data_source: CurveDataSource,
        view_range: tuple[float, float],
    ) -> tuple:
        x_min, x_max = view_range
        width = max(abs(x_max - x_min), 1e-12)
        bucket = max(width / 100.0, 1e-12)
        try:
            pixel_width = max(1, int(page.plot_widget.plot_item.vb.width()))
        except Exception:
            pixel_width = max(1, int(page.plot_widget.width()))
        return (
            page.view_id,
            data_source.source_id,
            page.x_column,
            tuple(page.y_columns),
            page.display_options.x_axis_mode,
            round(width, 9),
            round(x_min / bucket),
            round(x_max / bucket),
            pixel_width // 80,
            page.display_options.max_display_points,
            page.x_range_filter,
        )

    def _set_x_range_action_checked(self, checked: bool) -> None:
        blocker = QSignalBlocker(self.x_range_select_action)
        try:
            self.x_range_select_action.setChecked(checked)
        finally:
            del blocker

    def _estimate_x_range_rows(self, page: PlotTabPage, selection: tuple[float, float]) -> int:
        data_source = self.session.get_data_source(page.current_source_id)
        if data_source is None or not page.x_column or page.x_column not in data_source.dataframe:
            return 0
        x_values, _ = convert_x_series_for_plot(data_source.dataframe[page.x_column], page.display_options.x_axis_mode)
        left, right = selection
        x_min = float(min(left, right))
        x_max = float(max(left, right))
        values = np.asarray(x_values, dtype=float)
        mask = np.isfinite(values) & (values >= x_min) & (values <= x_max)
        return int(mask.sum())

    def _format_x_range_value(self, page: PlotTabPage, value: float) -> str:
        metadata = page.plot_widget.last_x_axis_metadata or {}
        display_mode = str(metadata.get("axis_display_mode") or metadata.get("x_axis_mode") or page.display_options.x_axis_mode)
        if display_mode == X_AXIS_MODE_ABSOLUTE_DATETIME:
            try:
                return pd.Timestamp(float(value), unit="s").strftime(page.display_options.datetime_display_format)
            except Exception:
                return f"{float(value):.6g}"
        unit = {
            X_AXIS_MODE_RELATIVE_SECONDS: "s",
            X_AXIS_MODE_RELATIVE_MINUTES: "min",
            X_AXIS_MODE_RELATIVE_HOURS: "h",
            X_AXIS_MODE_RELATIVE_DAYS: "day",
        }.get(page.display_options.x_axis_mode, "")
        suffix = f" {unit}" if unit else ""
        return f"{float(value):.6g}{suffix}"

    def import_csv_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "导入 CSV",
            self._existing_dir_or_empty(self.app_settings.recent_import_dir),
            "CSV Files (*.csv);;All Files (*.*)",
        )
        if path:
            self.start_import_file(path, "csv")

    def import_excel_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "导入 Excel",
            self._existing_dir_or_empty(self.app_settings.recent_import_dir),
            "Excel Files (*.xlsx *.xlsm *.xls);;All Files (*.*)",
        )
        if path:
            self.start_import_file(path, "excel")

    def select_data_folder(self) -> None:
        start_dir = self._existing_dir_or_empty(self.app_settings.recent_folder_dir) or self._existing_dir_or_empty(
            self.app_settings.recent_import_dir
        )
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹", start_dir)
        if not folder:
            return
        self.load_folder_entries(folder)

    def load_folder_entries(self, folder: str) -> list[FolderFileEntry]:
        entries = scan_folder_for_data_files(folder, include_subdirs=self.app_settings.folder_include_subdirs)
        self._folder_entries = {entry.file_id: entry for entry in entries}
        self.source_list.clear()
        self.config_panel.set_data_source(None)
        for entry in entries:
            self._add_folder_entry_item(entry)
        self.app_settings.recent_folder_dir = str(Path(folder).resolve())
        self._save_app_settings()
        self.statusBar().showMessage(f"已索引文件夹：{len(entries)} 个可绘图文件")
        if entries and self.app_settings.folder_auto_read_headers:
            self.source_list.setCurrentRow(0)
            self._start_metadata_load(entries[0])
        return entries

    def _add_folder_entry_item(self, entry: FolderFileEntry) -> None:
        item = QListWidgetItem(self._folder_entry_text(entry))
        item.setData(Qt.UserRole, entry.file_id)
        item.setData(Qt.UserRole + 1, "folder_entry")
        item.setToolTip(entry.file_path)
        self.source_list.addItem(item)

    def _update_folder_entry_item(self, entry: FolderFileEntry) -> None:
        for row in range(self.source_list.count()):
            item = self.source_list.item(row)
            if item.data(Qt.UserRole + 1) == "folder_entry" and item.data(Qt.UserRole) == entry.file_id:
                item.setText(self._folder_entry_text(entry))
                item.setToolTip(entry.error_message or entry.file_path)
                return

    def _folder_entry_text(self, entry: FolderFileEntry) -> str:
        return (
            f"{entry.file_name} | {entry.file_type} | "
            f"{self._format_file_size(entry.file_size)} | {self._file_state_label(entry.state)}"
        )

    def _file_state_label(self, state: str) -> str:
        return {
            FILE_STATE_INDEXED: "未加载",
            FILE_STATE_METADATA_LOADING: "读取表头中",
            FILE_STATE_METADATA_LOADED: "已读取表头",
            FILE_STATE_DATA_LOADING: "加载数据中",
            FILE_STATE_LOADED: "已加载",
            FILE_STATE_FAILED: "失败",
        }.get(state, state)

    def _format_file_size(self, size: int) -> str:
        value = float(size)
        for unit in ("B", "KB", "MB", "GB"):
            if value < 1024.0 or unit == "GB":
                return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
            value /= 1024.0
        return f"{int(size)} B"

    def start_import_file(self, path: str, file_type: str | None = None) -> None:
        if self._import_thread is not None:
            self.statusBar().showMessage("已有导入任务正在执行")
            return
        if self._plot_prepare_thread is not None:
            self.statusBar().showMessage("当前正在准备绘图数据")
            return

        if self._metadata_thread is not None or self._data_load_thread is not None:
            self.statusBar().showMessage("当前文件夹文件正在读取，请稍候")
            return

        resolved_type = file_type or self._guess_file_type(path)
        request = ImportRequest(
            file_path=path,
            file_type=resolved_type,
            csv_encoding_order=self.app_settings.csv_encoding_order,
        )
        thread = QThread(self)
        worker = ImportWorker(request)
        worker.moveToThread(thread)

        self._import_thread = thread
        self._import_worker = worker
        self._last_import_traceback = ""
        self._set_import_actions_enabled(False)
        self._show_import_progress(path)

        thread.started.connect(worker.run)
        worker.started.connect(self._on_import_started)
        worker.progress.connect(self._on_import_progress)
        worker.finished.connect(self._on_import_finished)
        worker.failed.connect(self._on_import_failed)
        worker.cancelled.connect(self._on_import_cancelled)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.cancelled.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(worker.deleteLater)
        worker.cancelled.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._on_import_thread_finished)
        thread.start()

    def _guess_file_type(self, path: str) -> str:
        suffix = Path(path).suffix.lower()
        if suffix == ".csv":
            return "csv"
        if suffix in {".xlsx", ".xlsm", ".xls"}:
            return "excel"
        raise ValueError(f"Unsupported file type: {suffix or path}")

    def load_file(self, path: str, show_errors: bool = True) -> CurveDataSource | None:
        try:
            data_source = self._load_data_source(path)
        except Exception as exc:
            message = f"导入失败: {exc}"
            self.statusBar().showMessage(message)
            if show_errors:
                QMessageBox.warning(self, "导入失败", message)
            return None

        self.session.add_data_source(data_source)
        self._add_data_source_item(data_source)
        self.app_settings.recent_import_dir = str(Path(path).resolve().parent)
        self._save_app_settings()
        rows, columns = data_source.dataframe.shape
        self.statusBar().showMessage(f"已导入 {data_source.file_name}: {rows} 行, {columns} 列")
        return data_source

    def _on_import_started(self, path: str) -> None:
        self.statusBar().showMessage(f"开始导入 {Path(path).name}")

    def _on_import_progress(self, message: str) -> None:
        self.statusBar().showMessage(message)
        if self._import_progress_dialog is not None:
            self._import_progress_dialog.setLabelText(message)

    def _on_import_finished(self, data_source: CurveDataSource) -> None:
        self.session.add_data_source(data_source)
        self._add_data_source_item(data_source)
        self.app_settings.recent_import_dir = str(Path(data_source.file_path).resolve().parent)
        self._save_app_settings()
        rows, columns = data_source.dataframe.shape
        self.statusBar().showMessage(f"已导入 {data_source.file_name}: {rows} 行, {columns} 列")
        self._close_import_progress()
        self._set_import_actions_enabled(True)

    def _on_import_failed(self, summary: str, details: str) -> None:
        self._last_import_traceback = details
        print(details)
        self.statusBar().showMessage(f"导入失败: {summary}")
        self._close_import_progress()
        self._set_import_actions_enabled(True)
        QMessageBox.warning(self, "导入失败", f"导入失败: {summary}")

    def _on_import_cancelled(self) -> None:
        self.statusBar().showMessage("已取消导入")
        self._close_import_progress()
        self._set_import_actions_enabled(True)

    def _on_import_thread_finished(self) -> None:
        self._import_thread = None
        self._import_worker = None

    def _show_import_progress(self, path: str) -> None:
        dialog = QProgressDialog("正在导入，请稍候...", "取消", 0, 0, self)
        dialog.setWindowTitle("导入数据")
        dialog.setWindowModality(Qt.WindowModal)
        dialog.setAutoClose(False)
        dialog.setAutoReset(False)
        dialog.setMinimumDuration(0)
        dialog.canceled.connect(self._cancel_import)
        dialog.setLabelText(f"正在导入 {Path(path).name}...")
        dialog.show()
        self._import_progress_dialog = dialog

    def _close_import_progress(self) -> None:
        if self._import_progress_dialog is not None:
            try:
                self._import_progress_dialog.canceled.disconnect(self._cancel_import)
            except TypeError:
                pass
            self._import_progress_dialog.close()
            self._import_progress_dialog.deleteLater()
            self._import_progress_dialog = None

    def _cancel_import(self) -> None:
        if self._import_worker is not None:
            # pandas.read_excel/read_csv cannot be interrupted immediately.
            # The worker checks this flag between import phases.
            self._import_worker.cancel()
        if self._import_progress_dialog is not None:
            self._import_progress_dialog.setLabelText("正在取消导入...")
        self.statusBar().showMessage("正在取消导入...")

    def _set_import_actions_enabled(self, enabled: bool) -> None:
        self.import_csv_action.setEnabled(enabled)
        self.import_excel_action.setEnabled(enabled)
        self.open_folder_action.setEnabled(enabled)
        self.plot_action.setEnabled(enabled)
        self.export_data_action.setEnabled(enabled)

    def _load_data_source(self, path: str) -> CurveDataSource:
        file_path = Path(path)
        suffix = file_path.suffix.lower()

        if suffix == ".csv":
            dataframe = load_csv(str(file_path), encodings=self.app_settings.csv_encoding_order)
            file_type = "csv"
            sheet_name = None
        elif suffix in {".xlsx", ".xlsm", ".xls"}:
            sheet_names = list_excel_sheets(str(file_path))
            sheet_name = sheet_names[0] if sheet_names else None
            dataframe = load_excel(str(file_path), sheet_name=sheet_name)
            file_type = "excel"
        else:
            raise ValueError(f"Unsupported file type: {suffix or file_path.name}")

        columns = detect_columns(dataframe)
        return build_data_source(
            file_path=str(file_path),
            file_type=file_type,
            dataframe=dataframe,
            columns=columns,
            sheet_name=sheet_name,
        )

    def _add_data_source_item(self, data_source: CurveDataSource) -> None:
        item = QListWidgetItem(data_source.file_name)
        item.setData(Qt.UserRole, data_source.source_id)
        item.setData(Qt.UserRole + 1, "data_source")
        item.setToolTip(data_source.file_path)
        self.source_list.addItem(item)
        self.source_list.setCurrentItem(item)

    def _on_folder_entry_selected(self, entry: FolderFileEntry | None) -> None:
        if entry is None:
            self.config_panel.set_data_source(None)
            return
        if entry.state == FILE_STATE_LOADED and entry.source_id:
            data_source = self.session.get_data_source(entry.source_id)
            self.config_panel.set_data_source(data_source)
            if data_source is not None:
                rows, columns = data_source.dataframe.shape
                self.statusBar().showMessage(f"当前文件已加载：{entry.file_name}: {rows} 行, {columns} 列")
            return
        if entry.columns:
            self.config_panel.set_data_source(self._preview_data_source_for_entry(entry))
            self.statusBar().showMessage(f"当前文件已读取表头：{entry.file_name}")
            return
        if entry.state == FILE_STATE_INDEXED:
            self._start_metadata_load(entry)
        elif entry.state == FILE_STATE_FAILED:
            self.config_panel.set_data_source(None)
            self.statusBar().showMessage(f"文件读取失败：{entry.error_message}")
        else:
            self.config_panel.set_data_source(None)
            self.statusBar().showMessage(f"{entry.file_name}: {self._file_state_label(entry.state)}")

    def _preview_data_source_for_entry(self, entry: FolderFileEntry) -> CurveDataSource:
        dataframe = pd.DataFrame(columns=[column.name for column in entry.columns])
        sheet_name = entry.sheets[0] if entry.sheets else None
        return build_data_source(
            file_path=entry.file_path,
            file_type=entry.file_type,
            dataframe=dataframe,
            columns=entry.columns,
            sheet_name=sheet_name,
            source_id=entry.source_id,
        )

    def _ensure_folder_entry_ready_for_plot(self, file_id: str) -> bool:
        entry = self._folder_entries.get(file_id)
        if entry is None:
            return False
        if entry.state == FILE_STATE_LOADED and entry.source_id:
            return True
        if entry.state == FILE_STATE_FAILED:
            self.statusBar().showMessage(f"文件读取失败：{entry.error_message}")
            return False
        if entry.state in {FILE_STATE_METADATA_LOADING, FILE_STATE_DATA_LOADING}:
            self.statusBar().showMessage("文件正在加载，请稍候")
            return False
        if entry.state == FILE_STATE_INDEXED:
            self._start_metadata_load(entry)
            self.statusBar().showMessage("正在读取表头，请读取完成后选择 X/Y 列再绘图")
            return False
        if entry.state == FILE_STATE_METADATA_LOADED:
            self._pending_plot_after_load = True
            self._pending_plot_entry_id = entry.file_id
            self._start_data_load(entry)
            return False
        return False

    def _start_metadata_load(self, entry: FolderFileEntry) -> None:
        if self._metadata_thread is not None:
            self.statusBar().showMessage("已有表头读取任务正在执行")
            return
        entry.state = FILE_STATE_METADATA_LOADING
        entry.error_message = ""
        self._update_folder_entry_item(entry)
        request = MetadataRequest(entry, csv_encoding_order=self.app_settings.csv_encoding_order)
        thread = QThread(self)
        worker = MetadataWorker(request)
        worker.moveToThread(thread)
        self._metadata_thread = thread
        self._metadata_worker = worker
        thread.started.connect(worker.run)
        worker.started.connect(lambda file_id: self.statusBar().showMessage("正在读取表头..."))
        worker.progress.connect(self.statusBar().showMessage)
        worker.finished.connect(self._on_metadata_finished)
        worker.failed.connect(self._on_metadata_failed)
        worker.cancelled.connect(self._on_metadata_cancelled)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.cancelled.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(worker.deleteLater)
        worker.cancelled.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._on_metadata_thread_finished)
        thread.start()

    def _on_metadata_finished(self, result) -> None:
        entry = self._folder_entries.get(result.file_id)
        if entry is None:
            return
        entry.sheets = list(result.sheets)
        entry.columns = list(result.columns)
        entry.state = FILE_STATE_METADATA_LOADED
        entry.error_message = ""
        self._update_folder_entry_item(entry)
        current = self.source_list.currentItem()
        if current is not None and current.data(Qt.UserRole) == entry.file_id:
            self.config_panel.set_data_source(self._preview_data_source_for_entry(entry))
        self.statusBar().showMessage(f"已读取表头：{entry.file_name}")

    def _on_metadata_failed(self, file_id: str, summary: str, details: str) -> None:
        print(details)
        entry = self._folder_entries.get(file_id)
        if entry is not None:
            entry.state = FILE_STATE_FAILED
            entry.error_message = summary
            self._update_folder_entry_item(entry)
        self.statusBar().showMessage(f"读取表头失败：{summary}")

    def _on_metadata_cancelled(self, file_id: str) -> None:
        entry = self._folder_entries.get(file_id)
        if entry is not None and entry.state == FILE_STATE_METADATA_LOADING:
            entry.state = FILE_STATE_INDEXED
            self._update_folder_entry_item(entry)
        self.statusBar().showMessage("已取消读取表头")

    def _on_metadata_thread_finished(self) -> None:
        self._metadata_thread = None
        self._metadata_worker = None

    def _cancel_metadata_load(self) -> None:
        if self._metadata_worker is not None:
            self._metadata_worker.cancel()
        self.statusBar().showMessage("正在取消表头读取...")

    def _start_data_load(self, entry: FolderFileEntry) -> None:
        if self._data_load_thread is not None:
            self.statusBar().showMessage("已有数据加载任务正在执行")
            return
        entry.state = FILE_STATE_DATA_LOADING
        entry.error_message = ""
        self._update_folder_entry_item(entry)
        request = DataLoadRequest(entry, csv_encoding_order=self.app_settings.csv_encoding_order)
        thread = QThread(self)
        worker = DataLoadWorker(request)
        worker.moveToThread(thread)
        self._data_load_thread = thread
        self._data_load_worker = worker
        thread.started.connect(worker.run)
        worker.started.connect(lambda file_id: self.statusBar().showMessage("正在加载数据..."))
        worker.progress.connect(self.statusBar().showMessage)
        worker.finished.connect(self._on_data_load_finished)
        worker.failed.connect(self._on_data_load_failed)
        worker.cancelled.connect(self._on_data_load_cancelled)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.cancelled.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(worker.deleteLater)
        worker.cancelled.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._on_data_load_thread_finished)
        thread.start()

    def _on_data_load_finished(self, result) -> None:
        entry = self._folder_entries.get(result.file_id)
        if entry is None:
            return
        selected_x = self.config_panel.selected_x_column()
        selected_y = self.config_panel.selected_y_columns()
        data_source = result.data_source
        self.session.add_data_source(data_source)
        entry.source_id = data_source.source_id
        entry.columns = list(data_source.columns)
        entry.state = FILE_STATE_LOADED
        entry.error_message = ""
        self._update_folder_entry_item(entry)
        self.config_panel.set_data_source(data_source)
        self._restore_column_selection(selected_x, selected_y)
        self.app_settings.recent_import_dir = str(Path(data_source.file_path).resolve().parent)
        self._save_app_settings()
        self.statusBar().showMessage(f"已加载数据：{entry.file_name}")
        if self._pending_plot_after_load and self._pending_plot_entry_id == entry.file_id:
            self._pending_plot_after_load = False
            self._pending_plot_entry_id = ""
            self.plot_current_source()

    def _on_data_load_failed(self, file_id: str, summary: str, details: str) -> None:
        print(details)
        entry = self._folder_entries.get(file_id)
        if entry is not None:
            entry.state = FILE_STATE_FAILED
            entry.error_message = summary
            self._update_folder_entry_item(entry)
        self._pending_plot_after_load = False
        self._pending_plot_entry_id = ""
        self.statusBar().showMessage(f"加载数据失败：{summary}")
        QMessageBox.warning(self, "加载数据失败", summary)

    def _on_data_load_cancelled(self, file_id: str) -> None:
        entry = self._folder_entries.get(file_id)
        if entry is not None and entry.state == FILE_STATE_DATA_LOADING:
            entry.state = FILE_STATE_METADATA_LOADED if entry.columns else FILE_STATE_INDEXED
            self._update_folder_entry_item(entry)
        self._pending_plot_after_load = False
        self._pending_plot_entry_id = ""
        self.statusBar().showMessage("已取消加载数据")

    def _on_data_load_thread_finished(self) -> None:
        self._data_load_thread = None
        self._data_load_worker = None

    def _cancel_data_load(self) -> None:
        if self._data_load_worker is not None:
            self._data_load_worker.cancel()
        self.statusBar().showMessage("正在取消数据加载...")

    def _restore_column_selection(self, x_column: str | None, y_columns: list[str]) -> None:
        if x_column:
            index = self.config_panel.x_combo.findText(x_column)
            if index >= 0:
                self.config_panel.x_combo.setCurrentIndex(index)
        selected_y = set(y_columns)
        if selected_y:
            for row in range(self.config_panel.y_list.count()):
                item = self.config_panel.y_list.item(row)
                item.setSelected(str(item.data(Qt.UserRole)) in selected_y)

    def _on_source_changed(self, current: QListWidgetItem | None, previous: QListWidgetItem | None) -> None:
        if current is None:
            self.config_panel.set_data_source(None)
            return

        if current.data(Qt.UserRole + 1) == "folder_entry":
            entry = self._folder_entries.get(str(current.data(Qt.UserRole)))
            self._on_folder_entry_selected(entry)
            return

        source_id = str(current.data(Qt.UserRole))
        data_source = self.session.get_data_source(source_id)
        self.config_panel.set_data_source(data_source)
        if data_source is not None:
            rows, columns = data_source.dataframe.shape
            self.statusBar().showMessage(f"当前数据源 {data_source.file_name}: {rows} 行, {columns} 列")

    def current_data_source(self) -> CurveDataSource | None:
        item = self.source_list.currentItem()
        if item is None:
            return None
        if item.data(Qt.UserRole + 1) == "folder_entry":
            entry = self._folder_entries.get(str(item.data(Qt.UserRole)))
            if entry is None or not entry.source_id:
                return None
            return self.session.get_data_source(entry.source_id)
        source_id = item.data(Qt.UserRole)
        return self.session.get_data_source(str(source_id))

    def plot_current_source(self) -> None:
        page = self.current_plot_page()
        current_item = self.source_list.currentItem()
        if current_item is not None and current_item.data(Qt.UserRole + 1) == "folder_entry":
            if not self._ensure_folder_entry_ready_for_plot(str(current_item.data(Qt.UserRole))):
                return
        data_source = self.current_data_source()
        if data_source is None:
            self.statusBar().showMessage("请先导入并选择数据源")
            return

        x_column = self.config_panel.selected_x_column()
        y_columns = [column for column in self.config_panel.selected_y_columns() if column != x_column]
        if not x_column or not y_columns:
            self.statusBar().showMessage("请选择一个 X 列和至少一个 Y 列")
            return

        curves = self._build_curve_configs(data_source, x_column, y_columns)
        view_config = PlotViewConfig(
            view_id=page.view_id,
            title=data_source.file_name,
            curves=curves,
            display_options=replace(page.display_options),
        )

        self.session.add_view(view_config)
        page.title = view_config.title
        page.set_view_config(view_config)
        self.update_current_view_state(source_id=data_source.source_id, x_column=x_column, y_columns=list(y_columns))
        self.plot_browser.setTabText(self.plot_browser.currentIndex(), page.title)
        self.current_view_config = view_config
        self.display_options = page.display_options.normalized()
        self._current_curve_configs = {curve.curve_id: curve for curve in curves}
        self.config_panel.update_curve_table(curves)
        self.start_plot_prepare(data_source, view_config, preserve_view=False, page=page)

    def _build_curve_configs(self, data_source: CurveDataSource, x_column: str, y_columns: list[str]) -> list[PlotCurveConfig]:
        names: dict[str, int] = {}
        curves: list[PlotCurveConfig] = []
        for index, y_column in enumerate(y_columns):
            base_name = self._format_curve_name(data_source.file_name, x_column, y_column)
            names[base_name] = names.get(base_name, 0) + 1
            display_name = base_name if names[base_name] == 1 else f"{base_name} ({names[base_name]})"
            curves.append(
                PlotCurveConfig(
                    source_id=data_source.source_id,
                    source_name=data_source.file_name,
                    x_column=x_column,
                    y_column=y_column,
                    display_name=display_name,
                    axis=Y_AXIS_LEFT,
                    visible=True,
                    color=self._color_for_index(index),
                    line_width=self.display_options.default_line_width,
                    show_symbols=self.display_options.draw_mode in {DRAW_MODE_POINTS, DRAW_MODE_LINE_POINTS},
                    symbol_size=self.display_options.default_symbol_size,
                )
            )
        return curves

    def start_plot_prepare(
        self,
        data_source: CurveDataSource,
        view_config: PlotViewConfig,
        preserve_view: bool = False,
        page: PlotTabPage | None = None,
        render_reason: str = "initial_plot",
        use_visible_x_range: bool = False,
        disable_actions: bool = True,
    ) -> None:
        if self._plot_prepare_thread is not None:
            self.statusBar().showMessage("当前正在准备绘图数据")
            return
        if self._import_thread is not None:
            self.statusBar().showMessage("已有导入任务正在执行")
            return

        target_page = page or self.current_plot_page()
        request_id = uuid4().hex
        target_page.set_view_config(view_config)
        target_page.last_request_id = request_id
        target_page.display_options = target_page.display_options.normalized()
        request = self.build_plot_prepare_request_from_state(
            target_page.state,
            data_source,
            request_id,
            render_reason=render_reason,
            use_visible_x_range=use_visible_x_range,
        )
        thread = QThread(self)
        worker = PlotPrepareWorker(request)
        worker.moveToThread(thread)

        self._plot_prepare_thread = thread
        self._plot_prepare_worker = worker
        self._plot_prepare_preserve_view = preserve_view
        self._plot_prepare_disable_actions = disable_actions
        self._last_plot_prepare_traceback = ""
        if disable_actions:
            self._set_plot_prepare_actions_enabled(False)
        self.statusBar().showMessage("正在准备绘图数据...")

        thread.started.connect(worker.run)
        worker.started.connect(self._on_plot_prepare_started)
        worker.progress.connect(self._on_plot_prepare_progress)
        worker.finished.connect(self._on_plot_prepare_finished)
        worker.failed.connect(self._on_plot_prepare_failed)
        worker.cancelled.connect(self._on_plot_prepare_cancelled)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.cancelled.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(worker.deleteLater)
        worker.cancelled.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._on_plot_prepare_thread_finished)
        thread.start()

    def _on_plot_prepare_started(self) -> None:
        self.statusBar().showMessage("正在准备绘图数据...")

    def _on_plot_prepare_progress(self, message: str) -> None:
        self.statusBar().showMessage(message)

    def _on_plot_prepare_finished(self, result) -> None:
        page = self.plot_browser.get_plot_page(result.view_id)
        if page is None:
            self.statusBar().showMessage("绘图结果已丢弃：图页已关闭")
            if self._plot_prepare_disable_actions:
                self._set_plot_prepare_actions_enabled(True)
            return
        if result.request_id and page.last_request_id != result.request_id:
            self.statusBar().showMessage("绘图结果已丢弃：请求已过期")
            if self._plot_prepare_disable_actions:
                self._set_plot_prepare_actions_enabled(True)
            return

        self.statusBar().showMessage("正在绘制曲线...")
        visible_range_empty = bool((result.x_axis_metadata or {}).get("visible_range_empty"))
        page.plot_widget.plot_prepared_curves(
            result,
            display_options=page.display_options,
            preserve_view=self._plot_prepare_preserve_view and not visible_range_empty,
        )
        page.capture_view_range()
        data_source = self.session.get_data_source(page.current_source_id)
        if data_source is not None:
            try:
                x_range = tuple(float(value) for value in page.plot_widget.capture_view_range()[0])
                page._last_downsample_visible_range = x_range
                page._last_downsample_view_key = self._downsample_view_key(page, data_source, x_range)
            except Exception:
                pass
        page.dirty = False
        self._current_curve_payloads = list(result.curves) if page is self.current_plot_page() else []
        if page is self.current_plot_page():
            self.plot_widget = page.plot_widget
            self.display_options = page.display_options.normalized()
            self.current_view_config = page.current_view_config
            if page.current_view_config is not None:
                self._current_curve_configs = {curve.curve_id: curve for curve in page.current_view_config.curves}
                self.config_panel.update_curve_table(page.current_view_config.curves)

        warning = self._x_axis_warning(page)
        method_label = downsample_method_label(page.display_options.downsample_method)
        summary = (
            f"绘图完成：{result.curve_count} 条曲线，"
            f"原始 {result.raw_point_count} 点，显示 {result.displayed_point_count} 点，"
            f"抽稀算法 {method_label}，用时 {result.elapsed_seconds:.2f} s"
        )
        if page.display_options.downsample_method == DOWNSAMPLE_NONE and result.displayed_point_count > 200000:
            summary += "；当前为无抽稀模式，点数较大，可能影响交互性能"
        gap_count = int(getattr(result, "gap_count", 0) or 0)
        if gap_count:
            summary += f"，原始 X 缺口 {gap_count} 处"
        if visible_range_empty:
            summary = "当前可见范围内无数据，已恢复到完整数据范围"
        self.statusBar().showMessage(warning or summary)
        if self._plot_prepare_disable_actions:
            self._set_plot_prepare_actions_enabled(True)

    def _on_plot_prepare_failed(self, summary: str, details: str) -> None:
        self._last_plot_prepare_traceback = details
        print(details)
        self.statusBar().showMessage(f"绘图数据准备失败: {summary}")
        if self._plot_prepare_disable_actions:
            self._set_plot_prepare_actions_enabled(True)
        QMessageBox.warning(self, "绘图失败", f"绘图数据准备失败: {summary}")

    def _on_plot_prepare_cancelled(self) -> None:
        self.statusBar().showMessage("绘图已取消")
        if self._plot_prepare_disable_actions:
            self._set_plot_prepare_actions_enabled(True)

    def _on_plot_prepare_thread_finished(self) -> None:
        self._plot_prepare_thread = None
        self._plot_prepare_worker = None

    def _cancel_plot_prepare(self) -> None:
        if self._plot_prepare_worker is not None:
            self._plot_prepare_worker.cancel()
        self.statusBar().showMessage("正在取消绘图...")

    def _set_plot_prepare_actions_enabled(self, enabled: bool) -> None:
        self.plot_action.setEnabled(enabled)
        self.import_csv_action.setEnabled(enabled)
        self.import_excel_action.setEnabled(enabled)
        self.open_folder_action.setEnabled(enabled)
        self.clear_plot_action.setEnabled(enabled)
        self.clear_current_file_action.setEnabled(enabled)
        self.clear_all_action.setEnabled(enabled)
        self.settings_action.setEnabled(enabled)
        self.new_plot_action.setEnabled(enabled)
        self.duplicate_plot_action.setEnabled(enabled)
        self.rename_plot_action.setEnabled(enabled)
        self.close_plot_tab_action.setEnabled(enabled)
        self.x_range_select_action.setEnabled(enabled)
        self.clear_x_range_action.setEnabled(enabled)
        self.create_range_plot_action.setEnabled(enabled)
        self.export_data_action.setEnabled(enabled)

    def _format_curve_name(self, file_name: str, x_column: str, y_column: str) -> str:
        if self.display_options.curve_name_format == CURVE_NAME_Y_ONLY:
            return y_column
        if self.display_options.curve_name_format == CURVE_NAME_FILE_X_Y:
            return f"{file_name} / {x_column} / {y_column}"
        return f"{file_name} / {y_column}"

    def _color_for_index(self, index: int) -> str:
        if self.display_options.color_scheme == COLOR_SCHEME_HIGH_CONTRAST:
            colors = HIGH_CONTRAST_COLORS
        elif self.display_options.color_scheme == COLOR_SCHEME_SOFT:
            colors = SOFT_COLORS
        else:
            colors = DEFAULT_COLORS
        return colors[index % len(colors)]

    def open_plot_view_settings(self) -> None:
        if self.settings_dialog is None:
            self.settings_dialog = PlotViewSettingsDialog(self.get_current_plot_display_options(), self)
            self.settings_dialog.options_applied.connect(self.apply_plot_display_options)
            self.settings_dialog.finished.connect(self._on_settings_dialog_finished)
        else:
            self.settings_dialog.set_display_options(self.get_current_plot_display_options())
        self.settings_dialog.show()
        self.settings_dialog.raise_()
        self.settings_dialog.activateWindow()

    def _on_settings_dialog_finished(self) -> None:
        self.settings_dialog = None

    def get_current_plot_display_options(self) -> PlotDisplayOptions:
        return self.current_plot_page().display_options.normalized()

    def apply_plot_display_options(
        self,
        options: PlotDisplayOptions,
        refresh_current_plot: bool = True,
        save_settings: bool = True,
    ) -> None:
        page = self.current_plot_page()
        previous_options = page.display_options
        self.apply_display_options_update(options.normalized())
        self.app_settings.plot_display = replace(self.display_options)
        self.current_view_config = page.current_view_config
        self._sync_current_curve_configs_for_options(previous_options)
        self.sync_toolbar_from_display_options(self.display_options)
        if self.settings_dialog is not None:
            self.settings_dialog.set_display_options(self.display_options)
        if refresh_current_plot:
            if not self.refresh_current_plot(preserve_view=True):
                self.statusBar().showMessage("设置已保存，将用于后续绘图")
        if save_settings:
            self._save_app_settings()

    def refresh_current_plot(self, preserve_view: bool = True) -> bool:
        page = self.current_plot_page()
        if page.current_view_config is None or not page.current_view_config.curves:
            page.plot_widget.apply_display_options(page.display_options, refresh=False)
            return False
        data_source = self.session.get_data_source(page.current_view_config.curves[0].source_id)
        if data_source is None:
            page.plot_widget.apply_display_options(page.display_options, refresh=False)
            return False
        self.start_plot_prepare(data_source, page.current_view_config, preserve_view=preserve_view, page=page)
        return True

    def _x_axis_warning(self, page: PlotTabPage | None = None) -> str:
        plot_widget = page.plot_widget if page is not None else self.plot_widget
        metadata = getattr(plot_widget, "last_x_axis_metadata", {}) or {}
        warning = metadata.get("warning")
        return str(warning) if warning else ""

    def _sync_current_curve_configs_for_options(self, previous_options: PlotDisplayOptions) -> None:
        if self.current_view_config is None:
            return
        if previous_options.curve_name_format != self.display_options.curve_name_format:
            self._update_auto_curve_names()
        for curve in self.current_view_config.curves:
            if not curve.line_width_is_custom:
                curve.line_width = self.display_options.default_line_width
            curve.show_symbols = self.display_options.draw_mode in {DRAW_MODE_POINTS, DRAW_MODE_LINE_POINTS}
            curve.symbol_size = self.display_options.default_symbol_size
        self._current_curve_configs = {curve.curve_id: curve for curve in self.current_view_config.curves}

    def _update_auto_curve_names(self) -> None:
        if self.current_view_config is None:
            return
        names: dict[str, int] = {}
        for curve in self.current_view_config.curves:
            if curve.name_is_custom:
                names[curve.display_name] = names.get(curve.display_name, 0) + 1
                continue
            base_name = self._format_curve_name(curve.source_name or curve.source_id, curve.x_column, curve.y_column)
            names[base_name] = names.get(base_name, 0) + 1
            curve.display_name = base_name if names[base_name] == 1 else f"{base_name} ({names[base_name]})"

    def sync_toolbar_from_display_options(self, options: PlotDisplayOptions) -> None:
        blockers = [
            QSignalBlocker(self.show_grid_action),
            QSignalBlocker(self.show_legend_action),
            QSignalBlocker(self.show_symbols_action),
        ]
        try:
            self.show_grid_action.setChecked(options.show_grid)
            self.show_legend_action.setChecked(options.show_legend)
            self.show_symbols_action.setChecked(options.draw_mode in {DRAW_MODE_POINTS, DRAW_MODE_LINE_POINTS})
        finally:
            del blockers

    def update_display_options_from_toolbar(self) -> None:
        options = replace(self.display_options)
        options.show_grid = self.show_grid_action.isChecked()
        options.show_legend = self.show_legend_action.isChecked()
        show_symbols = self.show_symbols_action.isChecked()
        options.default_show_symbols = show_symbols
        if show_symbols:
            if options.draw_mode == DRAW_MODE_LINE:
                options.draw_mode = DRAW_MODE_LINE_POINTS
        else:
            options.draw_mode = DRAW_MODE_LINE
        self.apply_plot_display_options(options, refresh_current_plot=True)

    def on_curve_visibility_changed(self, curve_id: str, visible: bool) -> None:
        self.plot_widget.set_curve_visible(curve_id, visible)
        self.apply_curve_config_update(curve_id, visible=visible)
        self.statusBar().showMessage("?????????")

    def on_curve_name_changed(self, curve_id: str, name: str) -> None:
        self.plot_widget.update_curve_style(curve_id, {"display_name": name, "name_is_custom": True})
        self.apply_curve_config_update(curve_id, display_name=name, name_is_custom=True)
        self.statusBar().showMessage("???????")

    def on_curve_style_changed(self, curve_id: str, style: dict) -> None:
        style = dict(style)
        if "line_width" in style:
            style["line_width_is_custom"] = True
        self.plot_widget.update_curve_style(curve_id, style)
        self.apply_curve_config_update(curve_id, **style)
        self.statusBar().showMessage("???????")

    def on_curve_axis_changed(self, curve_id: str, axis: str) -> None:
        axis_key = normalize_y_axis(axis)
        if self.apply_curve_config_update(curve_id, axis=axis_key) is None:
            return
        self.plot_widget.set_curve_axis(curve_id, axis_key)
        self.refresh_current_plot(preserve_view=True)
        axis_label = "??" if axis_key == Y_AXIS_RIGHT else "??"
        self.statusBar().showMessage(f"?? Y ????? {axis_label}")

    def _find_current_curve(self, curve_id: str) -> PlotCurveConfig | None:
        if self.current_view_config is None:
            return None
        for curve in self.current_view_config.curves:
            if curve.curve_id == curve_id:
                return curve
        return None

    def clear_current_plot(self, update_status: bool = True) -> None:
        page = self.current_plot_page()
        page.clear_plot_state()
        self.plot_widget = page.plot_widget
        self.config_panel.clear_curve_table()
        self.current_view_config = None
        self._current_curve_payloads.clear()
        self._current_curve_configs.clear()
        self.session.views.pop(page.view_id, None)
        if self.session.active_view_id == page.view_id:
            self.session.active_view_id = None
        if update_status:
            self.statusBar().showMessage("已清空当前图")

    def clear_current_file(self) -> None:
        item = self.source_list.currentItem()
        if item is None:
            self.statusBar().showMessage("没有可清空的当前文件")
            return

        item_kind = item.data(Qt.UserRole + 1)
        item_id = str(item.data(Qt.UserRole))
        if item_kind == "folder_entry":
            entry = self._folder_entries.pop(item_id, None)
            source_id = entry.source_id if entry is not None and entry.source_id else ""
        else:
            source_id = item_id
        row = self.source_list.row(item)
        if source_id:
            self.session.data_sources.pop(source_id, None)
        for index in range(self.plot_browser.count()):
            page = self.plot_browser.widget(index)
            if not isinstance(page, PlotTabPage) or page.current_view_config is None:
                continue
            if source_id and any(curve.source_id == source_id for curve in page.current_view_config.curves):
                page.clear_plot_state()
                self.session.views.pop(page.view_id, None)

        removed = self.source_list.takeItem(row)
        del removed
        if self.source_list.count() > 0:
            self.source_list.setCurrentRow(min(row, self.source_list.count() - 1))
        else:
            self.config_panel.set_data_source(None)
        self._on_plot_page_changed(self.current_plot_page())
        self.statusBar().showMessage("已清空当前文件")

    def clear_all(self) -> None:
        self.source_list.clear()
        self.config_panel.set_data_source(None)
        self.config_panel.clear_curve_table()
        page = self.plot_browser.clear_all_views()
        self._connect_plot_page_signals(page)
        page.set_display_options(self.app_settings.plot_display.normalized())
        self.session.clear()
        self.plot_widget = page.plot_widget
        self.display_options = page.display_options.normalized()
        self.current_view_config = None
        self._current_curve_payloads.clear()
        self._current_curve_configs.clear()
        self.sync_toolbar_from_display_options(self.display_options)
        self.statusBar().showMessage("已清空全部数据")

    def export_current_plot_data(self) -> None:
        page = self.current_plot_page()
        if self._export_thread is not None:
            self.statusBar().showMessage("Data export is already running.")
            return
        if self._import_thread is not None or self._plot_prepare_thread is not None:
            self.statusBar().showMessage("Please wait for the current task to finish before exporting.")
            return

        data_source = self.session.get_data_source(page.current_source_id)
        if data_source is None or page.current_view_config is None or not page.x_column:
            QMessageBox.information(self, "导出当前图页数据", "当前图页没有可导出的数据")
            return

        y_columns = self._visible_y_columns_for_page(page)
        if not y_columns:
            QMessageBox.information(self, "导出当前图页数据", "当前图页没有可见曲线")
            return

        if page.x_range_filter is None:
            answer = QMessageBox.question(
                self,
                "导出当前图页数据",
                "当前图页没有 X 区间筛选，将导出当前图页全部数据，是否继续？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return

        default_dir = self._existing_dir_or_empty(self.app_settings.recent_export_dir)
        default_name = f"{self._safe_export_stem(page.title)}.csv"
        default_path = str(Path(default_dir) / default_name) if default_dir else default_name
        path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "导出当前图页数据",
            default_path,
            "CSV Files (*.csv);;Excel Files (*.xlsx)",
        )
        if not path:
            return

        suffix = Path(path).suffix.lower()
        if suffix == ".xlsx" or "Excel" in selected_filter:
            file_type = "xlsx"
            if suffix != ".xlsx":
                path = f"{path}.xlsx"
        else:
            file_type = "csv"
            if suffix != ".csv":
                path = f"{path}.csv"

        request = ExportRequest(
            file_path=path,
            file_type=file_type,
            source_id=data_source.source_id,
            file_name=data_source.file_name,
            dataframe=data_source.dataframe,
            x_column=page.x_column,
            y_columns=y_columns,
            x_axis_mode=page.display_options.x_axis_mode,
            x_range_filter=page.x_range_filter,
        )
        self.start_export_data(request)

    def start_export_data(self, request: ExportRequest) -> None:
        thread = QThread(self)
        worker = ExportWorker(request)
        worker.moveToThread(thread)

        self._export_thread = thread
        self._export_worker = worker
        self._last_export_traceback = ""
        self._set_export_actions_enabled(False)
        self._show_export_progress(request.file_path)

        thread.started.connect(worker.run)
        worker.started.connect(self._on_export_started)
        worker.progress.connect(self._on_export_progress)
        worker.finished.connect(self._on_export_finished)
        worker.failed.connect(self._on_export_failed)
        worker.cancelled.connect(self._on_export_cancelled)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.cancelled.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(worker.deleteLater)
        worker.cancelled.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._on_export_thread_finished)
        thread.start()

    def build_plot_prepare_request_from_state(
        self,
        state: PlotViewState,
        data_source: CurveDataSource,
        request_id: str | None = None,
        render_reason: str = "initial_plot",
        use_visible_x_range: bool = False,
    ) -> PlotPrepareRequest:
        page = self.plot_browser.get_plot_page(state.view_id)
        visible_x_range = None
        pixel_width = 300
        if page is not None:
            try:
                view_range = page.plot_widget.capture_view_range()
                visible_x_range = (float(view_range[0][0]), float(view_range[0][1]))
            except Exception:
                visible_x_range = None
            try:
                pixel_width = max(1, int(page.plot_widget.plot_item.vb.width()))
            except Exception:
                pixel_width = max(1, int(page.plot_widget.width()))
        return PlotPrepareRequest(
            source_id=data_source.source_id,
            file_name=data_source.file_name,
            dataframe=data_source.dataframe,
            x_column=state.x_column,
            y_columns=list(state.y_columns),
            curve_configs=dict(state.curve_configs),
            display_options=replace(state.display_options.normalized()),
            view_id=state.view_id,
            request_id=request_id or state.latest_request_id,
            x_range_filter=state.x_range_filter,
            visible_x_range=visible_x_range if use_visible_x_range else None,
            use_visible_x_range=use_visible_x_range,
            render_reason=render_reason,
            pixel_width=pixel_width,
        )

    def _visible_y_columns_for_page(self, page: PlotTabPage) -> list[str]:
        if page.current_view_config is None:
            return []
        result: list[str] = []
        seen: set[str] = set()
        for curve in page.current_view_config.curves:
            if not curve.visible or curve.y_column in seen:
                continue
            result.append(curve.y_column)
            seen.add(curve.y_column)
        return result

    def _show_export_progress(self, path: str) -> None:
        dialog = QProgressDialog("正在导出数据，请稍候...", "取消", 0, 0, self)
        dialog.setWindowTitle("导出当前图页数据")
        dialog.setWindowModality(Qt.WindowModal)
        dialog.setAutoClose(False)
        dialog.setAutoReset(False)
        dialog.setMinimumDuration(0)
        dialog.canceled.connect(self._cancel_export)
        dialog.setLabelText(f"正在导出 {Path(path).name}...")
        dialog.show()
        self._export_progress_dialog = dialog

    def _close_export_progress(self) -> None:
        if self._export_progress_dialog is not None:
            try:
                self._export_progress_dialog.canceled.disconnect(self._cancel_export)
            except TypeError:
                pass
            self._export_progress_dialog.close()
            self._export_progress_dialog.deleteLater()
            self._export_progress_dialog = None

    def _on_export_started(self, path: str) -> None:
        self.statusBar().showMessage(f"开始导出 {Path(path).name}")

    def _on_export_progress(self, message: str) -> None:
        self.statusBar().showMessage(message)
        if self._export_progress_dialog is not None:
            self._export_progress_dialog.setLabelText(message)

    def _on_export_finished(self, path: str, row_count: int, column_count: int) -> None:
        self._close_export_progress()
        self._set_export_actions_enabled(True)
        self.app_settings.recent_export_dir = str(Path(path).resolve().parent)
        self._save_app_settings()
        self.statusBar().showMessage(f"已导出数据 {path} ({row_count} 行, {column_count} 列)")

    def _on_export_failed(self, summary: str, details: str) -> None:
        self._last_export_traceback = details
        print(details)
        self._close_export_progress()
        self._set_export_actions_enabled(True)
        self.statusBar().showMessage(f"导出数据失败: {summary}")
        QMessageBox.warning(self, "导出当前图页数据", f"导出数据失败: {summary}")

    def _on_export_cancelled(self) -> None:
        self._close_export_progress()
        self._set_export_actions_enabled(True)
        self.statusBar().showMessage("数据导出已取消")

    def _on_export_thread_finished(self) -> None:
        self._export_thread = None
        self._export_worker = None

    def _cancel_export(self) -> None:
        if self._export_worker is not None:
            self._export_worker.cancel()
        if self._export_progress_dialog is not None:
            self._export_progress_dialog.setLabelText("正在取消导出...")
        self.statusBar().showMessage("正在取消导出...")

    def _set_export_actions_enabled(self, enabled: bool) -> None:
        self.export_data_action.setEnabled(enabled)
        self.export_png_action.setEnabled(enabled)
        self.import_csv_action.setEnabled(enabled)
        self.import_excel_action.setEnabled(enabled)
        self.open_folder_action.setEnabled(enabled)
        self.plot_action.setEnabled(enabled)
        self.clear_plot_action.setEnabled(enabled)
        self.clear_current_file_action.setEnabled(enabled)
        self.clear_all_action.setEnabled(enabled)
        self.settings_action.setEnabled(enabled)
        self.new_plot_action.setEnabled(enabled)
        self.duplicate_plot_action.setEnabled(enabled)
        self.rename_plot_action.setEnabled(enabled)
        self.close_plot_tab_action.setEnabled(enabled)
        self.x_range_select_action.setEnabled(enabled)
        self.clear_x_range_action.setEnabled(enabled)
        self.create_range_plot_action.setEnabled(enabled)

    def _safe_export_stem(self, value: str) -> str:
        invalid = '<>:"/\\|?*'
        cleaned = "".join("_" if character in invalid else character for character in str(value).strip())
        return cleaned or "curve_view_data"

    def export_png(self) -> None:
        if not self.plot_widget.has_visible_curves():
            QMessageBox.information(self, "导出 PNG", "当前没有可导出的曲线")
            return

        data_source = self.current_data_source()
        default_name = f"{Path(data_source.file_name).stem}.png" if data_source else "curve_view.png"
        default_dir = self._existing_dir_or_empty(self.app_settings.recent_export_dir)
        default_path = str(Path(default_dir) / default_name) if default_dir else default_name
        path, _ = QFileDialog.getSaveFileName(self, "导出 PNG", default_path, "PNG Files (*.png)")
        if not path:
            return
        if not path.lower().endswith(".png"):
            path = f"{path}.png"

        try:
            self.plot_widget.export_png(path)
        except Exception as exc:
            QMessageBox.warning(self, "导出失败", f"导出 PNG 失败: {exc}")
            self.statusBar().showMessage("导出 PNG 失败")
            return

        self.app_settings.recent_export_dir = str(Path(path).resolve().parent)
        self._save_app_settings()
        self.statusBar().showMessage(f"已导出 PNG: {path}")

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt API
        if self._import_thread is not None:
            self._cancel_import()
            QMessageBox.information(self, "正在导入", "导入任务仍在执行，已请求取消。请等待导入结束后再关闭窗口。")
            event.ignore()
            return
        if self._plot_prepare_thread is not None:
            self._cancel_plot_prepare()
            QMessageBox.information(self, "正在绘图", "绘图数据仍在准备，已请求取消。请等待绘图准备结束后再关闭窗口。")
            event.ignore()
            return
        if self._export_thread is not None:
            self._cancel_export()
            QMessageBox.information(self, "正在导出", "导出任务仍在执行，已请求取消。请等待导出结束后再关闭窗口。")
            event.ignore()
            return
        if self._metadata_thread is not None:
            self._cancel_metadata_load()
            QMessageBox.information(self, "正在读取表头", "表头读取任务仍在执行，已请求取消。请等待任务结束后再关闭窗口。")
            event.ignore()
            return
        if self._data_load_thread is not None:
            self._cancel_data_load()
            QMessageBox.information(self, "正在加载数据", "数据加载任务仍在执行，已请求取消。请等待任务结束后再关闭窗口。")
            event.ignore()
            return
        size = self.size()
        self.app_settings.window_width = int(size.width())
        self.app_settings.window_height = int(size.height())
        self.app_settings.window_maximized = bool(self.isMaximized())
        self.app_settings.plot_display = replace(self.display_options)
        self._save_app_settings()
        super().closeEvent(event)

    def _save_app_settings(self) -> None:
        try:
            save_app_settings(self.app_settings, self._settings_path)
        except Exception:
            pass

    def _existing_dir_or_empty(self, path: str) -> str:
        if not path:
            return ""
        directory = Path(path)
        return str(directory) if directory.exists() and directory.is_dir() else ""
