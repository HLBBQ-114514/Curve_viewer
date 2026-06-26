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
    QLineEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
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
    DOWNSAMPLE_LTTB,
    DOWNSAMPLE_MIN_MAX,
    DOWNSAMPLE_NONE,
    DOWNSAMPLE_STRIDE,
    DRAW_MODE_LINE,
    DRAW_MODE_LINE_POINTS,
    DRAW_MODE_POINTS,
    LEGEND_BOTTOM_LEFT,
    LEGEND_BOTTOM_RIGHT,
    LEGEND_TOP_LEFT,
    LEGEND_TOP_RIGHT,
    NAN_POLICY_BREAK,
    NAN_POLICY_CONNECT,
    X_AXIS_MODE_ABSOLUTE_DATETIME,
    X_AXIS_MODE_RAW,
    X_AXIS_MODE_RELATIVE_DAYS,
    X_AXIS_MODE_RELATIVE_HOURS,
    X_AXIS_MODE_RELATIVE_MINUTES,
    X_AXIS_MODE_RELATIVE_SECONDS,
)
from curve_viewer.ui.texts import (
    background_label,
    color_scheme_label,
    curve_name_format_label,
    downsample_method_label,
    draw_mode_label,
    legend_position_label,
    nan_policy_label,
    populate_combo,
    set_combo_key,
    x_axis_mode_label,
)


class PlotViewSettingsDialog(QDialog):
    options_applied = pyqtSignal(object)

    DRAW_MODES = [DRAW_MODE_LINE, DRAW_MODE_POINTS, DRAW_MODE_LINE_POINTS]
    BACKGROUND_MODES = [BACKGROUND_DEFAULT, BACKGROUND_WHITE, BACKGROUND_BLACK]
    NAME_FORMATS = [CURVE_NAME_FILE_Y, CURVE_NAME_Y_ONLY, CURVE_NAME_FILE_X_Y]
    LEGEND_POSITIONS = [LEGEND_TOP_RIGHT, LEGEND_TOP_LEFT, LEGEND_BOTTOM_RIGHT, LEGEND_BOTTOM_LEFT]
    NAN_POLICIES = [NAN_POLICY_BREAK, NAN_POLICY_CONNECT]
    COLOR_SCHEMES = [COLOR_SCHEME_DEFAULT, COLOR_SCHEME_HIGH_CONTRAST, COLOR_SCHEME_SOFT]
    DOWNSAMPLE_METHODS = [DOWNSAMPLE_NONE, DOWNSAMPLE_STRIDE, DOWNSAMPLE_MIN_MAX, DOWNSAMPLE_LTTB]
    X_AXIS_MODES = [
        X_AXIS_MODE_RAW,
        X_AXIS_MODE_ABSOLUTE_DATETIME,
        X_AXIS_MODE_RELATIVE_SECONDS,
        X_AXIS_MODE_RELATIVE_MINUTES,
        X_AXIS_MODE_RELATIVE_HOURS,
        X_AXIS_MODE_RELATIVE_DAYS,
    ]

    def __init__(self, display_options: PlotDisplayOptions | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("绘图视图设置")
        self._original_options = (display_options or PlotDisplayOptions()).normalized()

        self.tabs = QTabWidget()

        self.background_mode_combo = QComboBox()
        populate_combo(self.background_mode_combo, [(key, background_label(key)) for key in self.BACKGROUND_MODES])
        self.x_axis_mode_combo = QComboBox()
        populate_combo(self.x_axis_mode_combo, [(key, x_axis_mode_label(key)) for key in self.X_AXIS_MODES])
        self.show_title_checkbox = QCheckBox("显示图标题")
        self.plot_title_edit = QLineEdit()
        self.x_axis_title_edit = QLineEdit()
        self.y_axis_title_edit = QLineEdit()
        self.grid_alpha_slider = QSlider(Qt.Horizontal)
        self.grid_alpha_slider.setRange(0, 100)
        self.show_time_gaps_checkbox = QCheckBox("显示时间缺口标识")
        self.gap_factor_spin = QDoubleSpinBox()
        self.gap_factor_spin.setRange(2.0, 100.0)
        self.gap_factor_spin.setSingleStep(1.0)
        self.gap_factor_spin.setDecimals(1)
        self.gap_min_seconds_spin = QDoubleSpinBox()
        self.gap_min_seconds_spin.setRange(0.0, 86400.0)
        self.gap_min_seconds_spin.setSingleStep(10.0)
        self.gap_min_seconds_spin.setDecimals(1)
        self.gap_max_regions_spin = QSpinBox()
        self.gap_max_regions_spin.setRange(0, 1000)

        self.default_line_width_spin = QDoubleSpinBox()
        self.default_line_width_spin.setRange(1.0, 6.0)
        self.default_line_width_spin.setSingleStep(0.5)
        self.default_line_width_spin.setDecimals(1)
        self.default_symbol_size_spin = QSpinBox()
        self.default_symbol_size_spin.setRange(1, 12)
        self.draw_mode_combo = QComboBox()
        populate_combo(self.draw_mode_combo, [(key, draw_mode_label(key)) for key in self.DRAW_MODES])
        self.nan_policy_combo = QComboBox()
        populate_combo(self.nan_policy_combo, [(key, nan_policy_label(key)) for key in self.NAN_POLICIES])
        self.max_display_points_spin = QSpinBox()
        self.max_display_points_spin.setRange(1000, 200000)
        self.max_display_points_spin.setSingleStep(1000)
        self.downsample_method_combo = QComboBox()
        populate_combo(
            self.downsample_method_combo,
            [(key, downsample_method_label(key)) for key in self.DOWNSAMPLE_METHODS],
        )
        self.name_format_combo = QComboBox()
        populate_combo(self.name_format_combo, [(key, curve_name_format_label(key)) for key in self.NAME_FORMATS])

        self.antialias_checkbox = QCheckBox("启用抗锯齿")
        self.legend_position_combo = QComboBox()
        populate_combo(self.legend_position_combo, [(key, legend_position_label(key)) for key in self.LEGEND_POSITIONS])
        self.legend_font_size_spin = QSpinBox()
        self.legend_font_size_spin.setRange(8, 16)
        self.color_scheme_combo = QComboBox()
        populate_combo(self.color_scheme_combo, [(key, color_scheme_label(key)) for key in self.COLOR_SCHEMES])

        self.toolbar_state_label = QLabel()

        self.restore_button = QPushButton("恢复默认")
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel | QDialogButtonBox.Apply)
        self.button_box.addButton(self.restore_button, QDialogButtonBox.ResetRole)

        layout = QVBoxLayout(self)
        self.tabs.addTab(self._build_plot_area_tab(), "绘图区")
        self.tabs.addTab(self._build_data_tab(), "数据绘制")
        self.tabs.addTab(self._build_gap_tab(), "时间缺口")
        self.tabs.addTab(self._build_legend_tab(), "图例与渲染")
        layout.addWidget(self.tabs)
        layout.addWidget(self._build_toolbar_summary_group())
        layout.addWidget(self.button_box)

        self.button_box.button(QDialogButtonBox.Apply).clicked.connect(self.apply_options)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.restore_button.clicked.connect(self.restore_defaults)

        self.set_display_options(self._original_options)

    def _build_plot_area_tab(self) -> QWidget:
        widget = QWidget()
        form = QFormLayout(widget)
        form.addRow("背景颜色", self.background_mode_combo)
        form.addRow("X 轴模式", self.x_axis_mode_combo)
        form.addRow("", self.show_title_checkbox)
        form.addRow("图标题文本", self.plot_title_edit)
        form.addRow("X 轴标题", self.x_axis_title_edit)
        form.addRow("Y 轴标题", self.y_axis_title_edit)
        form.addRow("网格强度", self.grid_alpha_slider)
        return widget

    def _build_gap_tab(self) -> QWidget:
        widget = QWidget()
        form = QFormLayout(widget)
        form.addRow("", self.show_time_gaps_checkbox)
        form.addRow("最小缺口倍数", self.gap_factor_spin)
        form.addRow("最小缺口时长（秒）", self.gap_min_seconds_spin)
        form.addRow("最大显示缺口数量", self.gap_max_regions_spin)
        form.addRow(
            "",
            QLabel("仅显示明显大于正常采样间隔的时间空段；过多缺口标识会影响绘图性能。"),
        )
        return widget

    def _build_data_tab(self) -> QWidget:
        widget = QWidget()
        form = QFormLayout(widget)
        form.addRow("默认线宽", self.default_line_width_spin)
        form.addRow("默认点大小", self.default_symbol_size_spin)
        form.addRow("绘制方式", self.draw_mode_combo)
        form.addRow("空值处理", self.nan_policy_combo)
        form.addRow("最大显示点数", self.max_display_points_spin)
        form.addRow("抽稀算法", self.downsample_method_combo)
        form.addRow("曲线名称显示格式", self.name_format_combo)
        return widget

    def _build_legend_tab(self) -> QWidget:
        widget = QWidget()
        form = QFormLayout(widget)
        form.addRow("抗锯齿", self.antialias_checkbox)
        form.addRow("图例位置", self.legend_position_combo)
        form.addRow("图例字体大小", self.legend_font_size_spin)
        form.addRow("曲线默认颜色方案", self.color_scheme_combo)
        return widget

    def _build_toolbar_summary_group(self) -> QGroupBox:
        group = QGroupBox("Toolbar 高频开关状态")
        layout = QVBoxLayout(group)
        layout.addWidget(self.toolbar_state_label)
        return group

    def set_display_options(self, options: PlotDisplayOptions) -> None:
        normalized = options.normalized()
        self._set_combo_value(self.background_mode_combo, normalized.background_mode)
        self._set_combo_value(self.x_axis_mode_combo, normalized.x_axis_mode)
        self.show_title_checkbox.setChecked(normalized.show_title)
        self.plot_title_edit.setText(normalized.plot_title)
        self.x_axis_title_edit.setText(normalized.x_axis_title)
        self.y_axis_title_edit.setText(normalized.y_axis_title)
        self.grid_alpha_slider.setValue(int(normalized.grid_alpha * 100))
        self.show_time_gaps_checkbox.setChecked(normalized.show_time_gaps)
        self.gap_factor_spin.setValue(normalized.gap_factor)
        self.gap_min_seconds_spin.setValue(normalized.gap_min_seconds)
        self.gap_max_regions_spin.setValue(normalized.gap_max_regions)

        self.default_line_width_spin.setValue(normalized.default_line_width)
        self.default_symbol_size_spin.setValue(normalized.default_symbol_size)
        self._set_combo_value(self.draw_mode_combo, normalized.draw_mode)
        self._set_combo_value(self.nan_policy_combo, normalized.nan_policy)
        self.max_display_points_spin.setValue(normalized.max_display_points)
        self._set_combo_value(self.downsample_method_combo, normalized.downsample_method)
        self._set_combo_value(self.name_format_combo, normalized.curve_name_format)

        self.antialias_checkbox.setChecked(normalized.antialias)
        self._set_combo_value(self.legend_position_combo, normalized.legend_position)
        self.legend_font_size_spin.setValue(normalized.legend_font_size)
        self._set_combo_value(self.color_scheme_combo, normalized.color_scheme)
        self.toolbar_state_label.setText(
            f"显示网格: {'开' if normalized.show_grid else '关'} / "
            f"显示图例: {'开' if normalized.show_legend else '关'} / "
            f"显示点标记: {'开' if normalized.default_show_symbols else '关'}"
        )

    def display_options(self) -> PlotDisplayOptions:
        options = self._original_options.normalized()
        options.background_mode = self._combo_key(self.background_mode_combo)
        options.x_axis_mode = self._combo_key(self.x_axis_mode_combo)
        options.show_title = self.show_title_checkbox.isChecked()
        options.plot_title = self.plot_title_edit.text()
        options.x_axis_title = self.x_axis_title_edit.text()
        options.y_axis_title = self.y_axis_title_edit.text()
        options.grid_alpha = float(self.grid_alpha_slider.value()) / 100.0
        options.show_time_gaps = self.show_time_gaps_checkbox.isChecked()
        options.gap_factor = float(self.gap_factor_spin.value())
        options.gap_min_seconds = float(self.gap_min_seconds_spin.value())
        options.gap_max_regions = int(self.gap_max_regions_spin.value())

        options.default_line_width = float(self.default_line_width_spin.value())
        options.default_symbol_size = int(self.default_symbol_size_spin.value())
        options.draw_mode = self._combo_key(self.draw_mode_combo)
        options.nan_policy = self._combo_key(self.nan_policy_combo)
        options.max_display_points = int(self.max_display_points_spin.value())
        options.downsample_method = self._combo_key(self.downsample_method_combo)
        options.curve_name_format = self._combo_key(self.name_format_combo)

        options.antialias = self.antialias_checkbox.isChecked()
        options.legend_position = self._combo_key(self.legend_position_combo)
        options.legend_font_size = int(self.legend_font_size_spin.value())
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
        set_combo_key(combo, value)
