from __future__ import annotations

from curve_viewer.core import plot_enums as enums


def _is_ascii(value: str) -> bool:
    try:
        value.encode("ascii")
    except UnicodeEncodeError:
        return False
    return True


def test_valid_keys_return_unchanged() -> None:
    assert enums.normalize_draw_mode(enums.DRAW_MODE_LINE_POINTS) == enums.DRAW_MODE_LINE_POINTS
    assert enums.normalize_background_mode(enums.BACKGROUND_BLACK) == enums.BACKGROUND_BLACK
    assert enums.normalize_curve_name_format(enums.CURVE_NAME_FILE_X_Y) == enums.CURVE_NAME_FILE_X_Y
    assert enums.normalize_legend_position(enums.LEGEND_BOTTOM_LEFT) == enums.LEGEND_BOTTOM_LEFT
    assert enums.normalize_nan_policy(enums.NAN_POLICY_CONNECT) == enums.NAN_POLICY_CONNECT
    assert enums.normalize_color_scheme(enums.COLOR_SCHEME_HIGH_CONTRAST) == enums.COLOR_SCHEME_HIGH_CONTRAST
    assert enums.normalize_x_axis_mode(enums.X_AXIS_MODE_RELATIVE_HOURS) == enums.X_AXIS_MODE_RELATIVE_HOURS
    assert enums.normalize_y_axis(enums.Y_AXIS_RIGHT) == enums.Y_AXIS_RIGHT
    assert enums.normalize_downsample_method(enums.DOWNSAMPLE_LTTB) == enums.DOWNSAMPLE_LTTB


def test_chinese_aliases_normalize_to_canonical_keys() -> None:
    assert enums.normalize_draw_mode("\u7ebf + \u70b9") == enums.DRAW_MODE_LINE_POINTS
    assert enums.normalize_background_mode("\u9ed1\u8272") == enums.BACKGROUND_BLACK
    assert enums.normalize_curve_name_format("Y\u5217\u540d") == enums.CURVE_NAME_Y_ONLY
    assert enums.normalize_legend_position("\u53f3\u4e0b") == enums.LEGEND_BOTTOM_RIGHT
    assert enums.normalize_nan_policy("\u5ffd\u7565\u7a7a\u503c\u8fde\u63a5") == enums.NAN_POLICY_CONNECT
    assert enums.normalize_color_scheme("\u9ad8\u5bf9\u6bd4") == enums.COLOR_SCHEME_HIGH_CONTRAST
    assert enums.normalize_x_axis_mode("绝对时间") == enums.X_AXIS_MODE_ABSOLUTE_DATETIME
    assert enums.normalize_downsample_method("LTTB 趋势抽稀") == enums.DOWNSAMPLE_LTTB


def test_english_aliases_normalize_to_canonical_keys() -> None:
    assert enums.normalize_draw_mode("Line + points") == enums.DRAW_MODE_LINE_POINTS
    assert enums.normalize_background_mode("White") == enums.BACKGROUND_WHITE
    assert enums.normalize_curve_name_format("file / x / y") == enums.CURVE_NAME_FILE_X_Y
    assert enums.normalize_legend_position("top left") == enums.LEGEND_TOP_LEFT
    assert enums.normalize_nan_policy("connect across nan") == enums.NAN_POLICY_CONNECT
    assert enums.normalize_color_scheme("high contrast") == enums.COLOR_SCHEME_HIGH_CONTRAST
    assert enums.normalize_x_axis_mode("relative hours") == enums.X_AXIS_MODE_RELATIVE_HOURS
    assert enums.normalize_downsample_method("min max") == enums.DOWNSAMPLE_MIN_MAX


def test_invalid_or_empty_values_return_defaults() -> None:
    assert enums.normalize_draw_mode(None) == enums.DRAW_MODE_LINE
    assert enums.normalize_background_mode("") == enums.BACKGROUND_DEFAULT
    assert enums.normalize_curve_name_format("unknown") == enums.CURVE_NAME_FILE_Y
    assert enums.normalize_legend_position(None) == enums.LEGEND_TOP_RIGHT
    assert enums.normalize_nan_policy("bad") == enums.NAN_POLICY_BREAK
    assert enums.normalize_color_scheme("bad") == enums.COLOR_SCHEME_DEFAULT
    assert enums.normalize_x_axis_mode("bad") == enums.X_AXIS_MODE_RAW
    assert enums.normalize_y_axis("bad") == enums.Y_AXIS_LEFT
    assert enums.normalize_downsample_method("bad") == enums.DOWNSAMPLE_MIN_MAX


def test_valid_sets_contain_only_ascii_keys() -> None:
    valid_sets = [
        enums.VALID_DRAW_MODES,
        enums.VALID_BACKGROUND_MODES,
        enums.VALID_CURVE_NAME_FORMATS,
        enums.VALID_LEGEND_POSITIONS,
        enums.VALID_NAN_POLICIES,
        enums.VALID_COLOR_SCHEMES,
        enums.VALID_VIEW_MODES,
        enums.VALID_X_AXIS_MODES,
        enums.VALID_Y_AXES,
        enums.VALID_DOWNSAMPLE_METHODS,
    ]

    for values in valid_sets:
        assert all(_is_ascii(value) for value in values)


def test_normalize_results_are_always_valid_keys() -> None:
    assert enums.normalize_draw_mode("\u7ebf") in enums.VALID_DRAW_MODES
    assert enums.normalize_background_mode("\u767d\u8272") in enums.VALID_BACKGROUND_MODES
    assert enums.normalize_curve_name_format("\u6587\u4ef6\u540d / Y\u5217\u540d") in enums.VALID_CURVE_NAME_FORMATS
    assert enums.normalize_legend_position("\u5de6\u4e0a") in enums.VALID_LEGEND_POSITIONS
    assert enums.normalize_nan_policy("\u7a7a\u503c\u5904\u65ad\u5f00") in enums.VALID_NAN_POLICIES
    assert enums.normalize_color_scheme("\u67d4\u548c") in enums.VALID_COLOR_SCHEMES
    assert enums.normalize_x_axis_mode("相对时间（天）") in enums.VALID_X_AXIS_MODES
    assert enums.normalize_downsample_method("等间隔抽稀") in enums.VALID_DOWNSAMPLE_METHODS

def test_normalize_y_axis_aliases() -> None:
    assert enums.normalize_y_axis("\u5de6\u8f74") == enums.Y_AXIS_LEFT
    assert enums.normalize_y_axis("\u53f3\u8f74") == enums.Y_AXIS_RIGHT
    assert enums.normalize_y_axis("right axis") == enums.Y_AXIS_RIGHT
    assert enums.normalize_y_axis("bad") == enums.Y_AXIS_LEFT
