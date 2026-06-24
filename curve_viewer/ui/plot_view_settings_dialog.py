from __future__ import annotations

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
from curve_viewer.core.plot_enums import (
    BACKGROUND_BLACK,
    BACKGROUND_DEFAULT,
    BACKGROUND_WHITE,
    COLOR_SCHEME_DEFAULT,
    COLOR_SCHEME_HIGH_CONTRAST,
    COLOR_SCHEME_SOFT,
    CURVE_NAME_FILE_X_Y,
    CURVE_NAME_FILE_Y,
    CURVE_NAME_Y_ONLY,
    DRAW_MODE_LINE,
    DRAW_MODE_LINE_POINTS,
    DRAW_MODE_POINTS,
    LEGEND_BOTTOM_LEFT,
    LEGEND_BOTTOM_RIGHT,
    LEGEND_TOP_LEFT,
    LEGEND_TOP_RIGHT,
    NAN_POLICY_BREAK,
    NAN_POLICY_CONNECT,
)
from curve_viewer.ui.texts import (
    background_label,
    color_scheme_label,
    curve_name_format_label,
    draw_mode_label,
    legend_position_label,
    nan_policy_label,
)


class PlotViewSettingsDialog(QDialog):
    options_applied = pyqtSignal(object)

    DRAW_MODES = [DRAW_MODE_LINE, DRAW_MODE_POINTS, DRAW_MODE_LINE_POINTS]
    BACKGROUND_MODES = [BACKGROUND_DEFAULT, BACKGROUND_WHITE, BACKGROUND_BLACK]
    NAME_FORMATS = [CURVE_NAME_FILE_Y, CURVE_NAME_Y_ONLY, CURVE_NAME_FILE_X_Y]
    LEGEND_POSITIONS = [LEGEND_TOP_RIGHT, LEGEND_TOP_LEFT, LEGEND_BOTTOM_RIGHT, LEGEND_BOTTOM_LEFT]
    NAN_POLICIES = [NAN_POLICY_BREAK, NAN_POLICY_CONNECT]
    COLOR_SCHEMES = [COLOR_SCHEME_DEFAULT, COLOR_SCHEME_HIGH_CONTRAST, COLOR_SCHEME_SOFT]

    def __init__(self, display_options: PlotDisplayOptions | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("绘图视图设置")
        self._original_options = (display_options or PlotDisplayOptions()).normalized()

        self.antialias_checkbox = QCheckBox("启用抗锯齿")

        self.default_line_width_spin = QDoubleSpinBox()
        self.default_line_width_spin.setRange(1.0, 6.0)
        self.default_line_width_spin.setSingleStep(0.5)
        self.default_line_width_spin.setDecimals(1)

        self.default_symbol_size_spin = QSpinBox()
        self.default_symbol_size_spin.setRange(1, 12)

        self.draw_mode_combo = QComboBox()
        for key in self.DRAW_MODES:
            self.draw_mode_combo.addItem(draw_mode_label(key), key)

        self.background_mode_combo = QComboBox()
        for key in self.BACKGROUND_MODES:
            self.background_mode_combo.addItem(background_label(key), key)

        self.name_format_combo = QComboBox()
        for key in self.NAME_FORMATS:
            self.name_format_combo.addItem(curve_name_format_label(key), key)

        self.legend_position_combo = QComboBox()
        for key in self.LEGEND_POSITIONS:
            self.legend_position_combo.addItem(legend_position_label(key), key)

        self.nan_policy_combo = QComboBox()
        for key in self.NAN_POLICIES:
            self.nan_policy_combo.addItem(nan_policy_label(key), key)

        self.grid_alpha_slider = QSlider()
        self.grid_alpha_slider.setRange(5, 100)
        self.grid_alpha_slider.setOrientation(Qt.Horizontal)

        self.color_scheme_combo = QComboBox()
        for key in self.COLOR_SCHEMES:
            self.color_scheme_combo.addItem(color_scheme_label(key), key)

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
        form.addRow("绘制方式（占位）", self.draw_mode_combo)
        form.addRow("背景模式（占位）", self.background_mode_combo)
        form.addRow("曲线名称显示格式", self.name_format_combo)
        form.addRow("图例位置（占位）", self.legend_position_combo)
        form.addRow("空值处理（占位）", self.nan_policy_combo)
        form.addRow("网格强度（占位）", self.grid_alpha_slider)
        form.addRow("默认颜色方案（占位）", self.color_scheme_combo)
        return group

    def _build_toolbar_summary_group(self) -> QGroupBox:
        group = QGroupBox("Toolbar 高频开关状态")
        layout = QVBoxLayout(group)
        layout.addWidget(self.toolbar_state_label)
        return group

    def set_display_options(self, options: PlotDisplayOptions) -> None:
        normalized = options.normalized()
        self.antialias_checkbox.setChecked(normalized.antialias)
        self.default_line_width_spin.setValue(normalized.default_line_width)
        self.default_symbol_size_spin.setValue(normalized.default_symbol_size)
        self._set_combo_value(self.draw_mode_combo, normalized.draw_mode)
        self._set_combo_value(self.background_mode_combo, normalized.background_mode)
        self._set_combo_value(self.name_format_combo, normalized.curve_name_format)
        self._set_combo_value(self.legend_position_combo, normalized.legend_position)
        self._set_combo_value(self.nan_policy_combo, normalized.nan_policy)
        self.grid_alpha_slider.setValue(int(normalized.grid_alpha * 100))
        self._set_combo_value(self.color_scheme_combo, normalized.color_scheme)
        self.toolbar_state_label.setText(
            f"显示网格: {'开' if normalized.show_grid else '关'} / "
            f"显示图例: {'开' if normalized.show_legend else '关'} / "
            f"显示点标记: {'开' if normalized.default_show_symbols else '关'}"
        )

    def display_options(self) -> PlotDisplayOptions:
        options = self._original_options.normalized()
        options.antialias = self.antialias_checkbox.isChecked()
        options.default_line_width = float(self.default_line_width_spin.value())
        options.default_symbol_size = int(self.default_symbol_size_spin.value())
        options.draw_mode = self._combo_key(self.draw_mode_combo)
        options.background_mode = self._combo_key(self.background_mode_combo)
        options.curve_name_format = self._combo_key(self.name_format_combo)
        options.legend_position = self._combo_key(self.legend_position_combo)
        options.nan_policy = self._combo_key(self.nan_policy_combo)
        options.grid_alpha = float(self.grid_alpha_slider.value()) / 100.0
        options.color_scheme = self._combo_key(self.color_scheme_combo)
        return options.normalized()

    def apply_options(self) -> None:
        self._original_options = self.display_options()
        self.options_applied.emit(self._original_options.normalized())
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

    def _combo_key(self, combo: QComboBox) -> str:
        value = combo.currentData()
        return str(value) if value is not None else ""

    def _set_combo_value(self, combo: QComboBox, value: str) -> None:
        index = combo.findData(value)
        combo.setCurrentIndex(index if index >= 0 else 0)
