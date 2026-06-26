from __future__ import annotations

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QColorDialog,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from curve_viewer.core.curve_config import PlotCurveConfig
from curve_viewer.core.data_source import CurveDataSource, TableColumnInfo
from curve_viewer.core.plot_enums import VIEW_MODE_COMPARE_PLACEHOLDER, VIEW_MODE_SINGLE_FILE, Y_AXIS_LEFT, Y_AXIS_RIGHT, normalize_y_axis
from curve_viewer.ui.texts import populate_combo, view_mode_label, y_axis_label


class CurveConfigPanel(QWidget):
    curve_visibility_changed = pyqtSignal(str, bool)
    curve_name_changed = pyqtSignal(str, str)
    curve_style_changed = pyqtSignal(str, dict)
    curve_axis_changed = pyqtSignal(str, str)

    COL_VISIBLE = 0
    COL_NAME = 1
    COL_X = 2
    COL_Y = 3
    COL_AXIS = 4
    COL_WIDTH = 5
    COL_COLOR = 6
    COL_SOURCE = 7

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._data_source: CurveDataSource | None = None
        self._curves: dict[str, PlotCurveConfig] = {}
        self._updating_table = False

        self.source_label = QLabel("未选择数据源")
        self.view_mode_combo = QComboBox()
        populate_combo(
            self.view_mode_combo,
            [
                (VIEW_MODE_SINGLE_FILE, view_mode_label(VIEW_MODE_SINGLE_FILE)),
                (VIEW_MODE_COMPARE_PLACEHOLDER, view_mode_label(VIEW_MODE_COMPARE_PLACEHOLDER)),
            ],
            VIEW_MODE_SINGLE_FILE,
        )
        self.view_mode_combo.setItemData(1, 0, Qt.UserRole - 1)

        self.x_combo = QComboBox()
        self.y_list = QListWidget()
        self.y_list.setSelectionMode(QAbstractItemView.MultiSelection)

        self.curve_table = QTableWidget(0, 8)
        self.curve_table.setHorizontalHeaderLabels(["显示", "曲线名", "文件", "X 列", "Y 列", "线宽", "颜色"])
        self.curve_table.verticalHeader().setVisible(False)
        self.curve_table.setHorizontalHeaderLabels(["显示", "曲线名", "X列", "Y列", "Y轴", "线宽", "颜色", "文件"])
        self.curve_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.curve_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.curve_table.itemChanged.connect(self._on_item_changed)
        self.curve_table.customContextMenuRequested.connect(self._show_curve_context_menu)

        layout = QVBoxLayout(self)
        layout.addWidget(self._build_source_group())
        layout.addWidget(self._build_column_group(), 1)
        layout.addWidget(self._build_curve_group(), 2)

    def _build_source_group(self) -> QGroupBox:
        group = QGroupBox("数据源")
        form = QFormLayout(group)
        form.addRow("当前文件", self.source_label)
        form.addRow("模式", self.view_mode_combo)
        return group

    def _build_column_group(self) -> QGroupBox:
        group = QGroupBox("列选择")
        form = QFormLayout(group)
        form.addRow("X 列", self.x_combo)
        form.addRow("Y 列", self.y_list)
        return group

    def _build_curve_group(self) -> QGroupBox:
        group = QGroupBox("曲线配置")
        layout = QVBoxLayout(group)
        layout.addWidget(self.curve_table)
        return group

    def set_data_source(self, data_source: CurveDataSource | None) -> None:
        self._data_source = data_source
        if data_source is None:
            self.source_label.setText("未选择数据源")
            self.set_columns([])
            return

        sheet_suffix = f" / {data_source.sheet_name}" if data_source.sheet_name else ""
        self.source_label.setText(f"{data_source.file_name}{sheet_suffix}")
        self.set_columns(data_source.columns)

    def set_columns(self, columns: list[TableColumnInfo]) -> None:
        self.x_combo.clear()
        self.y_list.clear()
        if not columns:
            return

        for column in columns:
            self.x_combo.addItem(column.name)
            item = QListWidgetItem(f"{column.name} ({column.inferred_kind})")
            item.setData(Qt.UserRole, column.name)
            self.y_list.addItem(item)

        default_x = self._default_x_column(columns)
        if default_x is not None:
            index = self.x_combo.findText(default_x)
            if index >= 0:
                self.x_combo.setCurrentIndex(index)

        self._select_default_y_columns(columns, default_x)

    def _default_x_column(self, columns: list[TableColumnInfo]) -> str | None:
        for kind in ("datetime", "numeric"):
            for column in columns:
                if column.inferred_kind == kind:
                    return column.name
        return columns[0].name if columns else None

    def _select_default_y_columns(self, columns: list[TableColumnInfo], default_x: str | None) -> None:
        selected = 0
        for row, column in enumerate(columns):
            if column.name == default_x:
                continue
            if column.inferred_kind == "numeric" and selected < 3:
                self.y_list.item(row).setSelected(True)
                selected += 1

        if selected == 0 and self.y_list.count() > 0:
            for row in range(self.y_list.count()):
                item = self.y_list.item(row)
                if item.data(Qt.UserRole) != default_x:
                    item.setSelected(True)
                    break

    def selected_x_column(self) -> str | None:
        text = self.x_combo.currentText()
        return text or None

    def selected_y_columns(self) -> list[str]:
        columns: list[str] = []
        for item in self.y_list.selectedItems():
            column_name = item.data(Qt.UserRole)
            if column_name:
                columns.append(str(column_name))
        return columns

    def update_curve_table(self, curves: list[PlotCurveConfig]) -> None:
        self._updating_table = True
        self._curves = {curve.curve_id: curve for curve in curves}
        self.curve_table.setRowCount(len(curves))
        for row, curve in enumerate(curves):
            self._set_curve_row(row, curve)
        self.curve_table.resizeColumnsToContents()
        self.curve_table.setColumnWidth(self.COL_SOURCE, 120)
        self._updating_table = False

    def clear_curve_table(self) -> None:
        self._updating_table = True
        self._curves.clear()
        self.curve_table.setRowCount(0)
        self._updating_table = False

    def _set_curve_row(self, row: int, curve: PlotCurveConfig) -> None:
        visible_item = QTableWidgetItem()
        visible_item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        visible_item.setCheckState(Qt.Checked if curve.visible else Qt.Unchecked)
        visible_item.setData(Qt.UserRole, curve.curve_id)
        self.curve_table.setItem(row, self.COL_VISIBLE, visible_item)

        name_item = QTableWidgetItem(curve.display_name)
        name_item.setFlags(name_item.flags() | Qt.ItemIsEditable)
        name_item.setData(Qt.UserRole, curve.curve_id)
        self.curve_table.setItem(row, self.COL_NAME, name_item)

        for column, value in (
            (self.COL_SOURCE, curve.source_name or curve.source_id),
            (self.COL_X, curve.x_column),
            (self.COL_Y, curve.y_column),
        ):
            item = QTableWidgetItem(str(value))
            item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            item.setData(Qt.UserRole, curve.curve_id)
            if column == self.COL_SOURCE:
                item.setToolTip(str(value))
            self.curve_table.setItem(row, column, item)

        axis_key = normalize_y_axis(curve.axis)
        axis_item = QTableWidgetItem(y_axis_label(axis_key))
        axis_item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        axis_item.setData(Qt.UserRole, curve.curve_id)
        axis_item.setData(Qt.UserRole + 1, axis_key)
        self.curve_table.setItem(row, self.COL_AXIS, axis_item)

        width_spin = QDoubleSpinBox()
        width_spin.setRange(1.0, 6.0)
        width_spin.setSingleStep(0.5)
        width_spin.setDecimals(1)
        width_spin.setValue(float(curve.line_width))
        width_spin.setProperty("curve_id", curve.curve_id)
        width_spin.valueChanged.connect(self._on_line_width_changed)
        self.curve_table.setCellWidget(row, self.COL_WIDTH, width_spin)

        color_button = QPushButton()
        color_button.setProperty("curve_id", curve.curve_id)
        self._apply_color_button_style(color_button, curve.color)
        color_button.clicked.connect(self._on_color_clicked)
        self.curve_table.setCellWidget(row, self.COL_COLOR, color_button)
        self.curve_table.setColumnWidth(self.COL_SOURCE, 120)

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if self._updating_table:
            return

        curve_id = item.data(Qt.UserRole)
        if not curve_id:
            return

        curve_id = str(curve_id)
        if item.column() == self.COL_VISIBLE:
            visible = item.checkState() == Qt.Checked
            if curve_id in self._curves:
                self._curves[curve_id].visible = visible
            self.curve_visibility_changed.emit(curve_id, visible)
        elif item.column() == self.COL_NAME:
            name = item.text().strip()
            if curve_id in self._curves:
                self._curves[curve_id].display_name = name
            self.curve_name_changed.emit(curve_id, name)

    def _show_curve_context_menu(self, position) -> None:
        item = self.curve_table.itemAt(position)
        if item is None or item.column() not in {self.COL_Y, self.COL_AXIS}:
            return
        curve_id = item.data(Qt.UserRole)
        if not curve_id:
            return
        curve_id = str(curve_id)
        menu = QMenu(self.curve_table)
        left_action = menu.addAction("使用左轴")
        left_action.setData(Y_AXIS_LEFT)
        right_action = menu.addAction("使用右轴")
        right_action.setData(Y_AXIS_RIGHT)
        selected = menu.exec_(self.curve_table.viewport().mapToGlobal(position))
        if selected is None:
            return
        self._set_curve_axis(curve_id, str(selected.data()))

    def _set_curve_axis(self, curve_id: str, axis: str) -> None:
        axis_key = normalize_y_axis(axis)
        curve = self._curves.get(curve_id)
        if curve is not None:
            curve.axis = axis_key
        for row in range(self.curve_table.rowCount()):
            visible_item = self.curve_table.item(row, self.COL_VISIBLE)
            if visible_item is None or visible_item.data(Qt.UserRole) != curve_id:
                continue
            axis_item = self.curve_table.item(row, self.COL_AXIS)
            if axis_item is not None:
                axis_item.setText(y_axis_label(axis_key))
                axis_item.setData(Qt.UserRole + 1, axis_key)
            break
        self.curve_axis_changed.emit(curve_id, axis_key)

    def _on_line_width_changed(self, value: float) -> None:
        widget = self.sender()
        curve_id = widget.property("curve_id") if widget is not None else None
        if curve_id:
            curve_id = str(curve_id)
            if curve_id in self._curves:
                self._curves[curve_id].line_width = float(value)
            self.curve_style_changed.emit(curve_id, {"line_width": float(value)})

    def _on_color_clicked(self) -> None:
        button = self.sender()
        curve_id = button.property("curve_id") if button is not None else None
        if not curve_id:
            return

        curve = self._curves.get(str(curve_id))
        initial = QColor(curve.color or "#1f77b4") if curve else QColor("#1f77b4")
        color = QColorDialog.getColor(initial, self, "选择曲线颜色")
        if not color.isValid():
            return

        color_name = color.name()
        if curve:
            curve.color = color_name
        self._apply_color_button_style(button, color_name)
        self.curve_style_changed.emit(str(curve_id), {"color": color_name})

    def _apply_color_button_style(self, button: QPushButton, color: str | None) -> None:
        color_value = color or "#1f77b4"
        button.setText("")
        button.setToolTip(color_value)
        button.setStyleSheet(f"QPushButton {{ background-color: {color_value}; min-width: 32px; }}")
