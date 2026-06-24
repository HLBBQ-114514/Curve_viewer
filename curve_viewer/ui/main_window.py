from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PyQt5.QtCore import QSignalBlocker, QThread, Qt
from PyQt5.QtWidgets import (
    QAction,
    QFileDialog,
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
from curve_viewer.core.import_csv import load_csv
from curve_viewer.core.import_excel import list_excel_sheets, load_excel
from curve_viewer.core.plot_enums import (
    COLOR_SCHEME_HIGH_CONTRAST,
    COLOR_SCHEME_SOFT,
    CURVE_NAME_FILE_X_Y,
    CURVE_NAME_Y_ONLY,
    DRAW_MODE_LINE,
    DRAW_MODE_LINE_POINTS,
    DRAW_MODE_POINTS,
)
from curve_viewer.core.session import CurveViewerSession
from curve_viewer.core.settings_manager import AppSettings, load_app_settings, save_app_settings
from curve_viewer.ui.curve_config_panel import CurveConfigPanel
from curve_viewer.ui.import_worker import ImportRequest, ImportWorker
from curve_viewer.ui.plot_prepare_worker import PlotPrepareRequest, PlotPrepareWorker
from curve_viewer.ui.plot_view_settings_dialog import PlotViewSettingsDialog
from curve_viewer.ui.plot_widget import DEFAULT_COLORS, HIGH_CONTRAST_COLORS, SOFT_COLORS, CurvePlotWidget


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
        self._last_plot_prepare_traceback = ""

        self.source_list = QListWidget()
        self.plot_widget = CurvePlotWidget()
        self.config_panel = CurveConfigPanel()

        self._build_toolbar()
        self._build_layout()
        if self.app_settings.window_maximized:
            self.setWindowState(self.windowState() | Qt.WindowMaximized)
        self.setStatusBar(QStatusBar(self))
        self.statusBar().showMessage("就绪")

        self.source_list.currentItemChanged.connect(self._on_source_changed)
        self.config_panel.curve_visibility_changed.connect(self.on_curve_visibility_changed)
        self.config_panel.curve_name_changed.connect(self.on_curve_name_changed)
        self.config_panel.curve_style_changed.connect(self.on_curve_style_changed)
        self.apply_plot_display_options(self.display_options, refresh_current_plot=False, save_settings=False)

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

        toolbar.addSeparator()

        self.plot_action = QAction("绘图", self)
        self.plot_action.triggered.connect(self.plot_current_source)
        toolbar.addAction(self.plot_action)

        self.full_view_action = QAction("全图", self)
        self.full_view_action.triggered.connect(self.plot_widget.reset_view)
        toolbar.addAction(self.full_view_action)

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
        splitter.addWidget(self.plot_widget)
        splitter.addWidget(self.config_panel)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)

        self.setCentralWidget(splitter)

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

    def start_import_file(self, path: str, file_type: str | None = None) -> None:
        if self._import_thread is not None:
            self.statusBar().showMessage("已有导入任务正在执行")
            return
        if self._plot_prepare_thread is not None:
            self.statusBar().showMessage("当前正在准备绘图数据")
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
        self.plot_action.setEnabled(enabled)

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
        item.setToolTip(data_source.file_path)
        self.source_list.addItem(item)
        self.source_list.setCurrentItem(item)

    def _on_source_changed(self, current: QListWidgetItem | None, previous: QListWidgetItem | None) -> None:
        if current is None:
            self.config_panel.set_data_source(None)
            return

        source_id = str(current.data(Qt.UserRole))
        data_source = self.session.get_data_source(source_id)
        self.config_panel.set_data_source(data_source)
        self.clear_current_plot(update_status=False)
        if data_source is not None:
            rows, columns = data_source.dataframe.shape
            self.statusBar().showMessage(f"当前数据源 {data_source.file_name}: {rows} 行, {columns} 列")

    def current_data_source(self) -> CurveDataSource | None:
        item = self.source_list.currentItem()
        if item is None:
            return None
        source_id = item.data(Qt.UserRole)
        return self.session.get_data_source(str(source_id))

    def plot_current_source(self) -> None:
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
            title=data_source.file_name,
            curves=curves,
            display_options=replace(self.display_options),
        )

        self.session.add_view(view_config)
        self.current_view_config = view_config
        self._current_curve_configs = {curve.curve_id: curve for curve in curves}
        self.config_panel.update_curve_table(curves)
        self.start_plot_prepare(data_source, view_config, preserve_view=False)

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
                    axis="left",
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
    ) -> None:
        if self._plot_prepare_thread is not None:
            self.statusBar().showMessage("当前正在准备绘图数据")
            return
        if self._import_thread is not None:
            self.statusBar().showMessage("已有导入任务正在执行")
            return

        request = PlotPrepareRequest(
            source_id=data_source.source_id,
            file_name=data_source.file_name,
            dataframe=data_source.dataframe,
            x_column=view_config.curves[0].x_column if view_config.curves else "",
            y_columns=[curve.y_column for curve in view_config.curves],
            curve_configs={curve.curve_id: curve for curve in view_config.curves},
            display_options=replace(self.display_options),
        )
        thread = QThread(self)
        worker = PlotPrepareWorker(request)
        worker.moveToThread(thread)

        self._plot_prepare_thread = thread
        self._plot_prepare_worker = worker
        self._plot_prepare_preserve_view = preserve_view
        self._last_plot_prepare_traceback = ""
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
        self.statusBar().showMessage("正在绘制曲线...")
        self.plot_widget.plot_prepared_curves(
            result,
            display_options=self.display_options,
            preserve_view=self._plot_prepare_preserve_view,
        )
        self._current_curve_payloads = list(result.curves)
        if self.current_view_config is not None:
            self._current_curve_configs = {curve.curve_id: curve for curve in self.current_view_config.curves}
            self.config_panel.update_curve_table(self.current_view_config.curves)

        warning = self._x_axis_warning()
        summary = (
            f"绘图完成：{result.curve_count} 条曲线，"
            f"原始 {result.raw_point_count} 点，显示 {result.displayed_point_count} 点，"
            f"用时 {result.elapsed_seconds:.2f} s"
        )
        self.statusBar().showMessage(warning or summary)
        self._set_plot_prepare_actions_enabled(True)

    def _on_plot_prepare_failed(self, summary: str, details: str) -> None:
        self._last_plot_prepare_traceback = details
        print(details)
        self.statusBar().showMessage(f"绘图数据准备失败: {summary}")
        self._set_plot_prepare_actions_enabled(True)
        QMessageBox.warning(self, "绘图失败", f"绘图数据准备失败: {summary}")

    def _on_plot_prepare_cancelled(self) -> None:
        self.statusBar().showMessage("绘图已取消")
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
        self.clear_plot_action.setEnabled(enabled)
        self.clear_current_file_action.setEnabled(enabled)
        self.clear_all_action.setEnabled(enabled)
        self.settings_action.setEnabled(enabled)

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
        return self.display_options.normalized()

    def apply_plot_display_options(
        self,
        options: PlotDisplayOptions,
        refresh_current_plot: bool = True,
        save_settings: bool = True,
    ) -> None:
        previous_options = self.display_options
        self.display_options = options.normalized()
        self.app_settings.plot_display = replace(self.display_options)
        self._sync_current_curve_configs_for_options(previous_options)
        self.plot_widget.apply_display_options(self.display_options, refresh=False)
        self.sync_toolbar_from_display_options(self.display_options)
        if self.current_view_config is not None:
            self.current_view_config.display_options = replace(self.display_options)
        if self.settings_dialog is not None:
            self.settings_dialog.set_display_options(self.display_options)
        if refresh_current_plot:
            if not self.refresh_current_plot(preserve_view=True):
                self.statusBar().showMessage("绘图视图设置已保存，将用于后续绘图")
        if save_settings:
            self._save_app_settings()

    def refresh_current_plot(self, preserve_view: bool = True) -> bool:
        if self.current_view_config is None or not self.current_view_config.curves:
            self.plot_widget.apply_display_options(self.display_options, refresh=False)
            return False
        data_source = self.session.get_data_source(self.current_view_config.curves[0].source_id)
        if data_source is None:
            self.plot_widget.apply_display_options(self.display_options, refresh=False)
            return False
        self.start_plot_prepare(data_source, self.current_view_config, preserve_view=preserve_view)
        return True

    def _x_axis_warning(self) -> str:
        metadata = getattr(self.plot_widget, "last_x_axis_metadata", {}) or {}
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
        curve = self._find_current_curve(curve_id)
        if curve is not None:
            curve.visible = visible
        if curve_id in self._current_curve_configs:
            self._current_curve_configs[curve_id].visible = visible
        self.statusBar().showMessage("曲线显示状态已更新")

    def on_curve_name_changed(self, curve_id: str, name: str) -> None:
        self.plot_widget.update_curve_style(curve_id, {"display_name": name, "name_is_custom": True})
        curve = self._find_current_curve(curve_id)
        if curve is not None:
            curve.display_name = name
            curve.name_is_custom = True
        if curve_id in self._current_curve_configs:
            self._current_curve_configs[curve_id].display_name = name
            self._current_curve_configs[curve_id].name_is_custom = True
        self.statusBar().showMessage("曲线名称已更新")

    def on_curve_style_changed(self, curve_id: str, style: dict) -> None:
        style = dict(style)
        if "line_width" in style:
            style["line_width_is_custom"] = True
        self.plot_widget.update_curve_style(curve_id, style)
        curve = self._find_current_curve(curve_id)
        if curve is not None:
            for key, value in style.items():
                if hasattr(curve, key):
                    setattr(curve, key, value)
        self.statusBar().showMessage("曲线样式已更新")

    def _find_current_curve(self, curve_id: str) -> PlotCurveConfig | None:
        if self.current_view_config is None:
            return None
        for curve in self.current_view_config.curves:
            if curve.curve_id == curve_id:
                return curve
        return None

    def clear_current_plot(self, update_status: bool = True) -> None:
        self.plot_widget.clear_plot()
        self.config_panel.clear_curve_table()
        self.current_view_config = None
        self._current_curve_payloads.clear()
        self._current_curve_configs.clear()
        if self.session.active_view_id:
            self.session.views.pop(self.session.active_view_id, None)
            self.session.active_view_id = None
        if update_status:
            self.statusBar().showMessage("已清空当前图")

    def clear_current_file(self) -> None:
        item = self.source_list.currentItem()
        if item is None:
            self.statusBar().showMessage("没有可清空的当前文件")
            return

        source_id = str(item.data(Qt.UserRole))
        row = self.source_list.row(item)
        self.session.data_sources.pop(source_id, None)
        if self.current_view_config and any(curve.source_id == source_id for curve in self.current_view_config.curves):
            self.clear_current_plot(update_status=False)

        removed = self.source_list.takeItem(row)
        del removed
        if self.source_list.count() > 0:
            self.source_list.setCurrentRow(min(row, self.source_list.count() - 1))
        else:
            self.config_panel.set_data_source(None)
            self.clear_current_plot(update_status=False)
        self.statusBar().showMessage("已清空当前文件")

    def clear_all(self) -> None:
        self.source_list.clear()
        self.config_panel.set_data_source(None)
        self.config_panel.clear_curve_table()
        self.plot_widget.clear_plot()
        self.session.clear()
        self.current_view_config = None
        self._current_curve_payloads.clear()
        self._current_curve_configs.clear()
        self.statusBar().showMessage("已清空全部数据")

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
