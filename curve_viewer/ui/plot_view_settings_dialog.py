from __future__ import annotations

from dataclasses import replace

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
)

from curve_viewer.core.curve_config import PlotDisplayOptions


class PlotViewSettingsDialog(QDialog):
    options_applied = pyqtSignal(object)

    NAME_FORMATS = [
        ("文件名 / Y列名", "file_y"),
        ("Y列名", "y"),
        ("文件名 / X列名 / Y列名", "file_x_y"),
    ]
    LEGEND_POSITIONS = [
        ("右上", "top_right"),
        ("左上", "top_left"),
        ("右下", "bottom_right"),
        ("左下", "bottom_left"),
    ]
    COLOR_SCHEMES = [
        ("默认", "default"),
        ("分类色", "category"),
        ("高对比", "contrast"),
    ]

    def __init__(self, display_options: PlotDisplayOptions | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("绘图视图设置")
        self._original_options = replace(display_options or PlotDisplayOptions())

        self.antialias_checkbox = QCheckBox("启用抗锯齿")
        self.default_line_width_spin = QDoubleSpinBox()
        self.default_line_width_spin.setRange(1.0, 6.0)
        self.default_line_width_spin.setSingleStep(0.5)
        self.default_line_width_spin.setDecimals(1)

        self.default_symbol_size_spin = QSpinBox()
        self.default_symbol_size_spin.setRange(1, 12)

        self.name_format_combo = QComboBox()
        for text, value in self.NAME_FORMATS:
            self.name_format_combo.addItem(text, value)

        self.legend_position_combo = QComboBox()
        for text, value in self.LEGEND_POSITIONS:
            self.legend_position_combo.addItem(text, value)

        self.grid_alpha_slider = QSlider()
        self.grid_alpha_slider.setRange(5, 100)
        self.grid_alpha_slider.setOrientation(Qt.Horizontal)

        self.color_scheme_combo = QComboBox()
        for text, value in self.COLOR_SCHEMES:
            self.color_scheme_combo.addItem(text, value)

        self.toolbar_state_label = QLabel()

        self.restore_button = QPushButton("恢复默认")
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel | QDialogButtonBox.Apply)
        self.button_box.addButton(self.restore_button, QDialogButtonBox.ResetRole)

        layout = QVBoxLayout(self)
        layout.addWidget(self._build_settings_group())
        layout.addWidget(self._build_toolbar_summary_group())
        layout.addWidget(self.button_box)

        self.button_box.button(QDialogButtonBox.Apply).clicked.connect(self.apply_options)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.restore_button.clicked.connect(self.restore_defaults)

        self.set_display_options(self._original_options)

    def _build_settings_group(self) -> QGroupBox:
        group = QGroupBox("绘图细节")
        form = QFormLayout(group)
        form.addRow("抗锯齿", self.antialias_checkbox)
        form.addRow("默认线宽", self.default_line_width_spin)
        form.addRow("默认点大小", self.default_symbol_size_spin)
        form.addRow("曲线名称显示格式", self.name_format_combo)
        form.addRow("图例位置（占位）", self.legend_position_combo)
        form.addRow("网格强度（占位）", self.grid_alpha_slider)
        form.addRow("默认颜色方案（占位）", self.color_scheme_combo)
        return group

    def _build_toolbar_summary_group(self) -> QGroupBox:
        group = QGroupBox("Toolbar 高频开关状态")
        layout = QVBoxLayout(group)
        layout.addWidget(self.toolbar_state_label)
        return group

    def set_display_options(self, options: PlotDisplayOptions) -> None:
        self.antialias_checkbox.setChecked(options.antialias)
        self.default_line_width_spin.setValue(options.default_line_width)
        self.default_symbol_size_spin.setValue(options.default_symbol_size)
        self._set_combo_value(self.name_format_combo, options.curve_name_format)
        self._set_combo_value(self.legend_position_combo, options.legend_position)
        self.grid_alpha_slider.setValue(int(options.grid_alpha * 100))
        self._set_combo_value(self.color_scheme_combo, options.color_scheme)
        self.toolbar_state_label.setText(
            f"显示网格: {'开' if options.show_grid else '关'} / "
            f"显示图例: {'开' if options.show_legend else '关'} / "
            f"显示点标记: {'开' if options.default_show_symbols else '关'}"
        )

    def display_options(self) -> PlotDisplayOptions:
        options = replace(self._original_options)
        options.antialias = self.antialias_checkbox.isChecked()
        options.default_line_width = float(self.default_line_width_spin.value())
        options.default_symbol_size = int(self.default_symbol_size_spin.value())
        options.curve_name_format = str(self.name_format_combo.currentData())
        options.legend_position = str(self.legend_position_combo.currentData())
        options.grid_alpha = float(self.grid_alpha_slider.value()) / 100.0
        options.color_scheme = str(self.color_scheme_combo.currentData())
        return options

    def apply_options(self) -> None:
        self._original_options = self.display_options()
        self.options_applied.emit(replace(self._original_options))
        self.set_display_options(self._original_options)

    def accept(self) -> None:
        self.apply_options()
        super().accept()

    def reject(self) -> None:
        self.set_display_options(self._original_options)
        super().reject()

    def restore_defaults(self) -> None:
        current = self.display_options()
        defaults = PlotDisplayOptions(
            show_grid=current.show_grid,
            show_legend=current.show_legend,
            default_show_symbols=current.default_show_symbols,
        )
        self.set_display_options(defaults)

    def _set_combo_value(self, combo: QComboBox, value: str) -> None:
        index = combo.findData(value)
        combo.setCurrentIndex(index if index >= 0 else 0)
