from __future__ import annotations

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

ZH_CN_LABELS = {
    f"draw_mode.{DRAW_MODE_LINE}": "线",
    f"draw_mode.{DRAW_MODE_POINTS}": "点",
    f"draw_mode.{DRAW_MODE_LINE_POINTS}": "线 + 点",
    f"background.{BACKGROUND_DEFAULT}": "默认",
    f"background.{BACKGROUND_WHITE}": "白色",
    f"background.{BACKGROUND_BLACK}": "黑色",
    f"curve_name_format.{CURVE_NAME_FILE_Y}": "文件名 / Y列名",
    f"curve_name_format.{CURVE_NAME_Y_ONLY}": "Y列名",
    f"curve_name_format.{CURVE_NAME_FILE_X_Y}": "文件名 / X列名 / Y列名",
    f"legend_position.{LEGEND_TOP_RIGHT}": "右上",
    f"legend_position.{LEGEND_TOP_LEFT}": "左上",
    f"legend_position.{LEGEND_BOTTOM_RIGHT}": "右下",
    f"legend_position.{LEGEND_BOTTOM_LEFT}": "左下",
    f"nan_policy.{NAN_POLICY_BREAK}": "空值处断开",
    f"nan_policy.{NAN_POLICY_CONNECT}": "忽略空值连接",
    f"color_scheme.{COLOR_SCHEME_DEFAULT}": "默认",
    f"color_scheme.{COLOR_SCHEME_HIGH_CONTRAST}": "高对比",
    f"color_scheme.{COLOR_SCHEME_SOFT}": "柔和",
}


def label(key: str, default: str | None = None) -> str:
    return ZH_CN_LABELS.get(key, default if default is not None else key)


def draw_mode_label(key: str) -> str:
    return label(f"draw_mode.{key}", key)


def background_label(key: str) -> str:
    return label(f"background.{key}", key)


def curve_name_format_label(key: str) -> str:
    return label(f"curve_name_format.{key}", key)


def legend_position_label(key: str) -> str:
    return label(f"legend_position.{key}", key)


def nan_policy_label(key: str) -> str:
    return label(f"nan_policy.{key}", key)


def color_scheme_label(key: str) -> str:
    return label(f"color_scheme.{key}", key)
