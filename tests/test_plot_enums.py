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


def test_chinese_aliases_normalize_to_canonical_keys() -> None:
    assert enums.normalize_draw_mode("线 + 点") == enums.DRAW_MODE_LINE_POINTS
    assert enums.normalize_background_mode("黑色") == enums.BACKGROUND_BLACK
    assert enums.normalize_curve_name_format("Y列名") == enums.CURVE_NAME_Y_ONLY
    assert enums.normalize_legend_position("右下") == enums.LEGEND_BOTTOM_RIGHT
    assert enums.normalize_nan_policy("忽略空值连接") == enums.NAN_POLICY_CONNECT
    assert enums.normalize_color_scheme("高对比") == enums.COLOR_SCHEME_HIGH_CONTRAST


def test_english_aliases_normalize_to_canonical_keys() -> None:
    assert enums.normalize_draw_mode("Line + points") == enums.DRAW_MODE_LINE_POINTS
    assert enums.normalize_background_mode("White") == enums.BACKGROUND_WHITE
    assert enums.normalize_curve_name_format("file / x / y") == enums.CURVE_NAME_FILE_X_Y
    assert enums.normalize_legend_position("top left") == enums.LEGEND_TOP_LEFT
    assert enums.normalize_nan_policy("connect across nan") == enums.NAN_POLICY_CONNECT
    assert enums.normalize_color_scheme("high contrast") == enums.COLOR_SCHEME_HIGH_CONTRAST


def test_invalid_or_empty_values_return_defaults() -> None:
    assert enums.normalize_draw_mode(None) == enums.DRAW_MODE_LINE
    assert enums.normalize_background_mode("") == enums.BACKGROUND_DEFAULT
    assert enums.normalize_curve_name_format("unknown") == enums.CURVE_NAME_FILE_Y
    assert enums.normalize_legend_position(None) == enums.LEGEND_TOP_RIGHT
    assert enums.normalize_nan_policy("bad") == enums.NAN_POLICY_BREAK
    assert enums.normalize_color_scheme("bad") == enums.COLOR_SCHEME_DEFAULT


def test_valid_sets_contain_only_ascii_keys() -> None:
    valid_sets = [
        enums.VALID_DRAW_MODES,
        enums.VALID_BACKGROUND_MODES,
        enums.VALID_CURVE_NAME_FORMATS,
        enums.VALID_LEGEND_POSITIONS,
        enums.VALID_NAN_POLICIES,
        enums.VALID_COLOR_SCHEMES,
    ]

    for values in valid_sets:
        assert all(_is_ascii(value) for value in values)
