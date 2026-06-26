from __future__ import annotations

from typing import Iterable

from PyQt5.QtWidgets import QComboBox

from curve_viewer.core.plot_enums import (
    BACKGROUND_BLACK,
    BACKGROUND_DEFAULT,
    BACKGROUND_WHITE,
    COLOR_SCHEME_DEFAULT,
    COLOR_SCHEME_HIGH_CONTRAST,
    COLOR_SCHEME_SOFT,
    DOWNSAMPLE_LTTB,
    DOWNSAMPLE_MIN_MAX,
    DOWNSAMPLE_NONE,
    DOWNSAMPLE_STRIDE,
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
    VIEW_MODE_COMPARE_PLACEHOLDER,
    VIEW_MODE_SINGLE_FILE,
    Y_AXIS_LEFT,
    Y_AXIS_RIGHT,
    X_AXIS_MODE_ABSOLUTE_DATETIME,
    X_AXIS_MODE_RAW,
    X_AXIS_MODE_RELATIVE_DAYS,
    X_AXIS_MODE_RELATIVE_HOURS,
    X_AXIS_MODE_RELATIVE_MINUTES,
    X_AXIS_MODE_RELATIVE_SECONDS,
)

DRAW_MODE_LABELS = {
    DRAW_MODE_LINE: "\u7ebf",
    DRAW_MODE_POINTS: "\u70b9",
    DRAW_MODE_LINE_POINTS: "\u7ebf + \u70b9",
}

BACKGROUND_LABELS = {
    BACKGROUND_DEFAULT: "\u9ed8\u8ba4",
    BACKGROUND_WHITE: "\u767d\u8272",
    BACKGROUND_BLACK: "\u9ed1\u8272",
}

CURVE_NAME_FORMAT_LABELS = {
    CURVE_NAME_FILE_Y: "\u6587\u4ef6\u540d / Y\u5217\u540d",
    CURVE_NAME_Y_ONLY: "Y\u5217\u540d",
    CURVE_NAME_FILE_X_Y: "\u6587\u4ef6\u540d / X\u5217\u540d / Y\u5217\u540d",
}

LEGEND_POSITION_LABELS = {
    LEGEND_TOP_RIGHT: "\u53f3\u4e0a",
    LEGEND_TOP_LEFT: "\u5de6\u4e0a",
    LEGEND_BOTTOM_RIGHT: "\u53f3\u4e0b",
    LEGEND_BOTTOM_LEFT: "\u5de6\u4e0b",
}

NAN_POLICY_LABELS = {
    NAN_POLICY_BREAK: "\u7a7a\u503c\u5904\u65ad\u5f00",
    NAN_POLICY_CONNECT: "\u5ffd\u7565\u7a7a\u503c\u8fde\u63a5",
}

COLOR_SCHEME_LABELS = {
    COLOR_SCHEME_DEFAULT: "\u9ed8\u8ba4",
    COLOR_SCHEME_HIGH_CONTRAST: "\u9ad8\u5bf9\u6bd4",
    COLOR_SCHEME_SOFT: "\u67d4\u548c",
}

DOWNSAMPLE_METHOD_LABELS = {
    DOWNSAMPLE_NONE: "无抽稀",
    DOWNSAMPLE_STRIDE: "等间隔抽稀",
    DOWNSAMPLE_MIN_MAX: "Min-Max 包络抽稀",
    DOWNSAMPLE_LTTB: "LTTB 趋势抽稀",
}

VIEW_MODE_LABELS = {
    VIEW_MODE_SINGLE_FILE: "\u5355\u6587\u4ef6\u67e5\u770b",
    VIEW_MODE_COMPARE_PLACEHOLDER: "\u5408\u5e76\u5bf9\u6bd4\u56fe\uff08\u5360\u4f4d\uff09",
}

X_AXIS_MODE_LABELS = {
    X_AXIS_MODE_RAW: "原始值",
    X_AXIS_MODE_ABSOLUTE_DATETIME: "绝对时间",
    X_AXIS_MODE_RELATIVE_SECONDS: "相对时间（秒）",
    X_AXIS_MODE_RELATIVE_MINUTES: "相对时间（分钟）",
    X_AXIS_MODE_RELATIVE_HOURS: "相对时间（小时）",
    X_AXIS_MODE_RELATIVE_DAYS: "相对时间（天）",
}

Y_AXIS_LABELS = {
    Y_AXIS_LEFT: "左轴",
    Y_AXIS_RIGHT: "右轴",
}

ZH_CN_LABELS = {
    **{f"draw_mode.{key}": value for key, value in DRAW_MODE_LABELS.items()},
    **{f"background.{key}": value for key, value in BACKGROUND_LABELS.items()},
    **{f"curve_name_format.{key}": value for key, value in CURVE_NAME_FORMAT_LABELS.items()},
    **{f"legend_position.{key}": value for key, value in LEGEND_POSITION_LABELS.items()},
    **{f"nan_policy.{key}": value for key, value in NAN_POLICY_LABELS.items()},
    **{f"color_scheme.{key}": value for key, value in COLOR_SCHEME_LABELS.items()},
    **{f"downsample_method.{key}": value for key, value in DOWNSAMPLE_METHOD_LABELS.items()},
    **{f"view_mode.{key}": value for key, value in VIEW_MODE_LABELS.items()},
    **{f"x_axis_mode.{key}": value for key, value in X_AXIS_MODE_LABELS.items()},
    **{f"y_axis.{key}": value for key, value in Y_AXIS_LABELS.items()},
}

UI_TEXTS = {
    "app.ready": "\u5c31\u7eea",
    "toolbar.import_csv": "\u5bfc\u5165 CSV",
    "toolbar.import_excel": "\u5bfc\u5165 Excel",
    "toolbar.plot": "\u7ed8\u56fe",
    "toolbar.full_view": "\u5168\u56fe",
    "toolbar.show_grid": "\u663e\u793a\u7f51\u683c",
    "toolbar.show_legend": "\u663e\u793a\u56fe\u4f8b",
    "toolbar.show_symbols": "\u663e\u793a\u70b9\u6807\u8bb0",
    "toolbar.settings": "\u7ed8\u56fe\u89c6\u56fe\u8bbe\u7f6e",
    "toolbar.clear_plot": "\u6e05\u7a7a\u5f53\u524d\u56fe",
    "toolbar.clear_file": "\u6e05\u7a7a\u5f53\u524d\u6587\u4ef6",
    "toolbar.clear_all": "\u6e05\u7a7a\u5168\u90e8",
    "toolbar.export_png": "\u5bfc\u51fa PNG",
    "toolbar.exit": "\u9000\u51fa",
    "dialog.import_failed": "\u5bfc\u5165\u5931\u8d25",
    "dialog.export_failed": "\u5bfc\u51fa\u5931\u8d25",
    "dialog.export_png": "\u5bfc\u51fa PNG",
    "dialog.no_export_curves": "\u5f53\u524d\u6ca1\u6709\u53ef\u5bfc\u51fa\u7684\u66f2\u7ebf",
    "status.imported": "\u5df2\u5bfc\u5165 {file_name}: {rows} \u884c, {columns} \u5217",
    "status.current_source": "\u5f53\u524d\u6570\u636e\u6e90 {file_name}: {rows} \u884c, {columns} \u5217",
    "status.need_source": "\u8bf7\u5148\u5bfc\u5165\u5e76\u9009\u62e9\u6570\u636e\u6e90",
    "status.need_columns": "\u8bf7\u9009\u62e9\u4e00\u4e2a X \u5217\u548c\u81f3\u5c11\u4e00\u4e2a Y \u5217",
    "status.plot_done": "\u7ed8\u56fe\u5b8c\u6210: {count} \u6761\u66f2\u7ebf",
    "status.settings_applied": "\u7ed8\u56fe\u89c6\u56fe\u8bbe\u7f6e\u5df2\u5e94\u7528",
    "status.curve_visible_updated": "\u66f2\u7ebf\u663e\u793a\u72b6\u6001\u5df2\u66f4\u65b0",
    "status.curve_name_updated": "\u66f2\u7ebf\u540d\u79f0\u5df2\u66f4\u65b0",
    "status.curve_style_updated": "\u66f2\u7ebf\u6837\u5f0f\u5df2\u66f4\u65b0",
    "status.clear_plot": "\u5df2\u6e05\u7a7a\u5f53\u524d\u56fe",
    "status.no_current_file": "\u6ca1\u6709\u53ef\u6e05\u7a7a\u7684\u5f53\u524d\u6587\u4ef6",
    "status.clear_file": "\u5df2\u6e05\u7a7a\u5f53\u524d\u6587\u4ef6",
    "status.clear_all": "\u5df2\u6e05\u7a7a\u5168\u90e8\u6570\u636e",
    "status.export_failed": "\u5bfc\u51fa PNG \u5931\u8d25",
    "status.exported_png": "\u5df2\u5bfc\u51fa PNG: {path}",
    "panel.no_source": "\u672a\u9009\u62e9\u6570\u636e\u6e90",
    "panel.source_group": "\u6570\u636e\u6e90",
    "panel.current_file": "\u5f53\u524d\u6587\u4ef6",
    "panel.mode": "\u6a21\u5f0f",
    "panel.column_group": "\u5217\u9009\u62e9",
    "panel.x_column": "X \u5217",
    "panel.y_column": "Y \u5217",
    "panel.curve_group": "\u66f2\u7ebf\u914d\u7f6e",
    "panel.table.visible": "\u663e\u793a",
    "panel.table.name": "\u66f2\u7ebf\u540d",
    "panel.table.file": "\u6587\u4ef6",
    "panel.table.width": "\u7ebf\u5bbd",
    "panel.table.color": "\u989c\u8272",
    "panel.color_dialog": "\u9009\u62e9\u66f2\u7ebf\u989c\u8272",
    "settings.title": "\u7ed8\u56fe\u89c6\u56fe\u8bbe\u7f6e",
    "settings.tab.plot_area": "\u7ed8\u56fe\u533a",
    "settings.tab.data": "\u6570\u636e\u7ed8\u5236",
    "settings.tab.legend": "\u56fe\u4f8b\u4e0e\u6e32\u67d3",
    "settings.background": "\u80cc\u666f\u989c\u8272",
    "settings.x_axis_mode": "X 轴模式",
    "settings.show_title": "\u663e\u793a\u56fe\u6807\u9898",
    "settings.plot_title": "\u56fe\u6807\u9898\u6587\u672c",
    "settings.x_axis_title": "X \u8f74\u6807\u9898",
    "settings.y_axis_title": "Y \u8f74\u6807\u9898",
    "settings.grid_alpha": "\u7f51\u683c\u5f3a\u5ea6",
    "settings.line_width": "\u9ed8\u8ba4\u7ebf\u5bbd",
    "settings.symbol_size": "\u9ed8\u8ba4\u70b9\u5927\u5c0f",
    "settings.draw_mode": "\u7ed8\u5236\u65b9\u5f0f",
    "settings.nan_policy": "\u7a7a\u503c\u5904\u7406",
    "settings.max_points": "\u6700\u5927\u663e\u793a\u70b9\u6570",
    "settings.downsample_method": "抽稀算法",
    "settings.name_format": "\u66f2\u7ebf\u540d\u79f0\u663e\u793a\u683c\u5f0f",
    "settings.antialias": "\u6297\u952f\u9f7f",
    "settings.antialias_checkbox": "\u542f\u7528\u6297\u952f\u9f7f",
    "settings.legend_position": "\u56fe\u4f8b\u4f4d\u7f6e",
    "settings.legend_font_size": "\u56fe\u4f8b\u5b57\u4f53\u5927\u5c0f",
    "settings.color_scheme": "\u66f2\u7ebf\u9ed8\u8ba4\u989c\u8272\u65b9\u6848",
    "settings.toolbar_state": "Toolbar \u9ad8\u9891\u5f00\u5173\u72b6\u6001",
    "settings.toolbar_summary": "\u663e\u793a\u7f51\u683c: {grid} / \u663e\u793a\u56fe\u4f8b: {legend} / \u663e\u793a\u70b9\u6807\u8bb0: {symbols}",
    "settings.on": "\u5f00",
    "settings.off": "\u5173",
    "settings.restore_defaults": "\u6062\u590d\u9ed8\u8ba4",
}


def label(key: str, default: str | None = None) -> str:
    return ZH_CN_LABELS.get(key, default if default is not None else key)


def ui_text(key: str, default: str | None = None, **kwargs: object) -> str:
    text = UI_TEXTS.get(key, default if default is not None else key)
    if kwargs:
        return text.format(**kwargs)
    return text


def populate_combo(combo: QComboBox, items: Iterable[tuple[str, str]], current_key: str | None = None) -> None:
    combo.clear()
    for key, item_label in items:
        combo.addItem(item_label, key)
    if current_key is not None:
        set_combo_key(combo, current_key)


def set_combo_key(combo: QComboBox, key: str) -> None:
    index = combo.findData(key)
    combo.setCurrentIndex(index if index >= 0 else 0)


def draw_mode_label(key: str) -> str:
    return DRAW_MODE_LABELS.get(key, key)


def background_label(key: str) -> str:
    return BACKGROUND_LABELS.get(key, key)


def curve_name_format_label(key: str) -> str:
    return CURVE_NAME_FORMAT_LABELS.get(key, key)


def legend_position_label(key: str) -> str:
    return LEGEND_POSITION_LABELS.get(key, key)


def nan_policy_label(key: str) -> str:
    return NAN_POLICY_LABELS.get(key, key)


def color_scheme_label(key: str) -> str:
    return COLOR_SCHEME_LABELS.get(key, key)


def downsample_method_label(key: str) -> str:
    return DOWNSAMPLE_METHOD_LABELS.get(key, key)


def view_mode_label(key: str) -> str:
    return VIEW_MODE_LABELS.get(key, key)


def x_axis_mode_label(key: str) -> str:
    return X_AXIS_MODE_LABELS.get(key, key)


def y_axis_label(key: str) -> str:
    return Y_AXIS_LABELS.get(key, key)
