from __future__ import annotations

from typing import Mapping

DRAW_MODE_LINE = "line"
DRAW_MODE_POINTS = "points"
DRAW_MODE_LINE_POINTS = "line_points"
VALID_DRAW_MODES = {
    DRAW_MODE_LINE,
    DRAW_MODE_POINTS,
    DRAW_MODE_LINE_POINTS,
}

BACKGROUND_DEFAULT = "default"
BACKGROUND_WHITE = "white"
BACKGROUND_BLACK = "black"
VALID_BACKGROUND_MODES = {
    BACKGROUND_DEFAULT,
    BACKGROUND_WHITE,
    BACKGROUND_BLACK,
}

CURVE_NAME_FILE_Y = "file_y"
CURVE_NAME_Y_ONLY = "y_only"
CURVE_NAME_FILE_X_Y = "file_x_y"
VALID_CURVE_NAME_FORMATS = {
    CURVE_NAME_FILE_Y,
    CURVE_NAME_Y_ONLY,
    CURVE_NAME_FILE_X_Y,
}

LEGEND_TOP_RIGHT = "top_right"
LEGEND_TOP_LEFT = "top_left"
LEGEND_BOTTOM_RIGHT = "bottom_right"
LEGEND_BOTTOM_LEFT = "bottom_left"
VALID_LEGEND_POSITIONS = {
    LEGEND_TOP_RIGHT,
    LEGEND_TOP_LEFT,
    LEGEND_BOTTOM_RIGHT,
    LEGEND_BOTTOM_LEFT,
}

NAN_POLICY_BREAK = "break"
NAN_POLICY_CONNECT = "connect"
VALID_NAN_POLICIES = {
    NAN_POLICY_BREAK,
    NAN_POLICY_CONNECT,
}

COLOR_SCHEME_DEFAULT = "default"
COLOR_SCHEME_HIGH_CONTRAST = "high_contrast"
COLOR_SCHEME_SOFT = "soft"
VALID_COLOR_SCHEMES = {
    COLOR_SCHEME_DEFAULT,
    COLOR_SCHEME_HIGH_CONTRAST,
    COLOR_SCHEME_SOFT,
}

VIEW_MODE_SINGLE_FILE = "single_file"
VIEW_MODE_COMPARE_PLACEHOLDER = "compare_placeholder"
VALID_VIEW_MODES = {
    VIEW_MODE_SINGLE_FILE,
    VIEW_MODE_COMPARE_PLACEHOLDER,
}

Y_AXIS_LEFT = "left"
Y_AXIS_RIGHT = "right"
VALID_Y_AXES = {
    Y_AXIS_LEFT,
    Y_AXIS_RIGHT,
}

X_AXIS_MODE_RAW = "raw"
X_AXIS_MODE_ABSOLUTE_DATETIME = "absolute_datetime"
X_AXIS_MODE_RELATIVE_SECONDS = "relative_seconds"
X_AXIS_MODE_RELATIVE_MINUTES = "relative_minutes"
X_AXIS_MODE_RELATIVE_HOURS = "relative_hours"
X_AXIS_MODE_RELATIVE_DAYS = "relative_days"
VALID_X_AXIS_MODES = {
    X_AXIS_MODE_RAW,
    X_AXIS_MODE_ABSOLUTE_DATETIME,
    X_AXIS_MODE_RELATIVE_SECONDS,
    X_AXIS_MODE_RELATIVE_MINUTES,
    X_AXIS_MODE_RELATIVE_HOURS,
    X_AXIS_MODE_RELATIVE_DAYS,
}

DOWNSAMPLE_NONE = "none"
DOWNSAMPLE_STRIDE = "stride"
DOWNSAMPLE_MIN_MAX = "min_max"
DOWNSAMPLE_LTTB = "lttb"
VALID_DOWNSAMPLE_METHODS = {
    DOWNSAMPLE_NONE,
    DOWNSAMPLE_STRIDE,
    DOWNSAMPLE_MIN_MAX,
    DOWNSAMPLE_LTTB,
}

DRAW_MODE_ALIASES = {
    "线": DRAW_MODE_LINE,
    "点": DRAW_MODE_POINTS,
    "线 + 点": DRAW_MODE_LINE_POINTS,
    "line": DRAW_MODE_LINE,
    "points": DRAW_MODE_POINTS,
    "line + points": DRAW_MODE_LINE_POINTS,
    "line_points": DRAW_MODE_LINE_POINTS,
}

BACKGROUND_MODE_ALIASES = {
    "默认": BACKGROUND_DEFAULT,
    "白色": BACKGROUND_WHITE,
    "黑色": BACKGROUND_BLACK,
    "default": BACKGROUND_DEFAULT,
    "white": BACKGROUND_WHITE,
    "black": BACKGROUND_BLACK,
}

CURVE_NAME_FORMAT_ALIASES = {
    "文件名 / y列名": CURVE_NAME_FILE_Y,
    "文件名 / Y列名": CURVE_NAME_FILE_Y,
    "y列名": CURVE_NAME_Y_ONLY,
    "Y列名": CURVE_NAME_Y_ONLY,
    "y": CURVE_NAME_Y_ONLY,
    "y_only": CURVE_NAME_Y_ONLY,
    "文件名 / x列名 / y列名": CURVE_NAME_FILE_X_Y,
    "文件名 / X列名 / Y列名": CURVE_NAME_FILE_X_Y,
    "file / y": CURVE_NAME_FILE_Y,
    "file_y": CURVE_NAME_FILE_Y,
    "y only": CURVE_NAME_Y_ONLY,
    "file / x / y": CURVE_NAME_FILE_X_Y,
    "file_x_y": CURVE_NAME_FILE_X_Y,
}

LEGEND_POSITION_ALIASES = {
    "右上": LEGEND_TOP_RIGHT,
    "左上": LEGEND_TOP_LEFT,
    "右下": LEGEND_BOTTOM_RIGHT,
    "左下": LEGEND_BOTTOM_LEFT,
    "top right": LEGEND_TOP_RIGHT,
    "top_right": LEGEND_TOP_RIGHT,
    "top left": LEGEND_TOP_LEFT,
    "top_left": LEGEND_TOP_LEFT,
    "bottom right": LEGEND_BOTTOM_RIGHT,
    "bottom_right": LEGEND_BOTTOM_RIGHT,
    "bottom left": LEGEND_BOTTOM_LEFT,
    "bottom_left": LEGEND_BOTTOM_LEFT,
}

NAN_POLICY_ALIASES = {
    "空值处断开": NAN_POLICY_BREAK,
    "忽略空值连接": NAN_POLICY_CONNECT,
    "break": NAN_POLICY_BREAK,
    "connect": NAN_POLICY_CONNECT,
    "break at nan": NAN_POLICY_BREAK,
    "connect across nan": NAN_POLICY_CONNECT,
}

COLOR_SCHEME_ALIASES = {
    "默认": COLOR_SCHEME_DEFAULT,
    "高对比": COLOR_SCHEME_HIGH_CONTRAST,
    "柔和": COLOR_SCHEME_SOFT,
    "分类色": COLOR_SCHEME_DEFAULT,
    "default": COLOR_SCHEME_DEFAULT,
    "high contrast": COLOR_SCHEME_HIGH_CONTRAST,
    "high_contrast": COLOR_SCHEME_HIGH_CONTRAST,
    "soft": COLOR_SCHEME_SOFT,
    "category": COLOR_SCHEME_DEFAULT,
    "contrast": COLOR_SCHEME_HIGH_CONTRAST,
}

X_AXIS_MODE_ALIASES = {
    "原始值": X_AXIS_MODE_RAW,
    "原始": X_AXIS_MODE_RAW,
    "绝对时间": X_AXIS_MODE_ABSOLUTE_DATETIME,
    "相对时间（秒）": X_AXIS_MODE_RELATIVE_SECONDS,
    "相对时间(秒)": X_AXIS_MODE_RELATIVE_SECONDS,
    "相对秒": X_AXIS_MODE_RELATIVE_SECONDS,
    "相对时间（分钟）": X_AXIS_MODE_RELATIVE_MINUTES,
    "相对时间(分钟)": X_AXIS_MODE_RELATIVE_MINUTES,
    "相对分钟": X_AXIS_MODE_RELATIVE_MINUTES,
    "相对时间（小时）": X_AXIS_MODE_RELATIVE_HOURS,
    "相对时间(小时)": X_AXIS_MODE_RELATIVE_HOURS,
    "相对小时": X_AXIS_MODE_RELATIVE_HOURS,
    "相对时间（天）": X_AXIS_MODE_RELATIVE_DAYS,
    "相对时间(天)": X_AXIS_MODE_RELATIVE_DAYS,
    "相对天": X_AXIS_MODE_RELATIVE_DAYS,
    "raw": X_AXIS_MODE_RAW,
    "absolute": X_AXIS_MODE_ABSOLUTE_DATETIME,
    "absolute datetime": X_AXIS_MODE_ABSOLUTE_DATETIME,
    "absolute_datetime": X_AXIS_MODE_ABSOLUTE_DATETIME,
    "relative seconds": X_AXIS_MODE_RELATIVE_SECONDS,
    "relative_seconds": X_AXIS_MODE_RELATIVE_SECONDS,
    "relative minutes": X_AXIS_MODE_RELATIVE_MINUTES,
    "relative_minutes": X_AXIS_MODE_RELATIVE_MINUTES,
    "relative hours": X_AXIS_MODE_RELATIVE_HOURS,
    "relative_hours": X_AXIS_MODE_RELATIVE_HOURS,
    "relative days": X_AXIS_MODE_RELATIVE_DAYS,
    "relative_days": X_AXIS_MODE_RELATIVE_DAYS,
}

Y_AXIS_ALIASES = {
    "left": Y_AXIS_LEFT,
    "right": Y_AXIS_RIGHT,
    "左轴": Y_AXIS_LEFT,
    "右轴": Y_AXIS_RIGHT,
    "左": Y_AXIS_LEFT,
    "右": Y_AXIS_RIGHT,
    "left axis": Y_AXIS_LEFT,
    "right axis": Y_AXIS_RIGHT,
}

DOWNSAMPLE_METHOD_ALIASES = {
    "无抽稀": DOWNSAMPLE_NONE,
    "不抽稀": DOWNSAMPLE_NONE,
    "等间隔抽稀": DOWNSAMPLE_STRIDE,
    "步长抽稀": DOWNSAMPLE_STRIDE,
    "Min-Max 包络抽稀": DOWNSAMPLE_MIN_MAX,
    "min-max 包络抽稀": DOWNSAMPLE_MIN_MAX,
    "包络抽稀": DOWNSAMPLE_MIN_MAX,
    "LTTB 趋势抽稀": DOWNSAMPLE_LTTB,
    "lttb 趋势抽稀": DOWNSAMPLE_LTTB,
    "none": DOWNSAMPLE_NONE,
    "no downsample": DOWNSAMPLE_NONE,
    "stride": DOWNSAMPLE_STRIDE,
    "min_max": DOWNSAMPLE_MIN_MAX,
    "min max": DOWNSAMPLE_MIN_MAX,
    "min-max": DOWNSAMPLE_MIN_MAX,
    "lttb": DOWNSAMPLE_LTTB,
}


def _normalize(value: object, valid_values: set[str], aliases: Mapping[str, str], default: str) -> str:
    if value is None:
        return default

    text = str(value).strip()
    if not text:
        return default
    if text in valid_values:
        return text

    alias = aliases.get(text)
    if alias in valid_values:
        return alias

    alias = aliases.get(text.lower())
    if alias in valid_values:
        return alias

    return default


def normalize_draw_mode(value: object) -> str:
    return _normalize(value, VALID_DRAW_MODES, DRAW_MODE_ALIASES, DRAW_MODE_LINE)


def normalize_background_mode(value: object) -> str:
    return _normalize(value, VALID_BACKGROUND_MODES, BACKGROUND_MODE_ALIASES, BACKGROUND_DEFAULT)


def normalize_curve_name_format(value: object) -> str:
    return _normalize(value, VALID_CURVE_NAME_FORMATS, CURVE_NAME_FORMAT_ALIASES, CURVE_NAME_FILE_Y)


def normalize_legend_position(value: object) -> str:
    return _normalize(value, VALID_LEGEND_POSITIONS, LEGEND_POSITION_ALIASES, LEGEND_TOP_RIGHT)


def normalize_nan_policy(value: object) -> str:
    return _normalize(value, VALID_NAN_POLICIES, NAN_POLICY_ALIASES, NAN_POLICY_BREAK)


def normalize_color_scheme(value: object) -> str:
    return _normalize(value, VALID_COLOR_SCHEMES, COLOR_SCHEME_ALIASES, COLOR_SCHEME_DEFAULT)


def normalize_x_axis_mode(value: object) -> str:
    return _normalize(value, VALID_X_AXIS_MODES, X_AXIS_MODE_ALIASES, X_AXIS_MODE_RAW)


def normalize_y_axis(value: object) -> str:
    return _normalize(value, VALID_Y_AXES, Y_AXIS_ALIASES, Y_AXIS_LEFT)


def normalize_downsample_method(value: object) -> str:
    return _normalize(value, VALID_DOWNSAMPLE_METHODS, DOWNSAMPLE_METHOD_ALIASES, DOWNSAMPLE_MIN_MAX)
