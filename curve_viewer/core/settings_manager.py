from __future__ import annotations

import configparser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

from curve_viewer.core.curve_config import PlotDisplayOptions

DEFAULT_CSV_ENCODING_ORDER = ("utf-8-sig", "utf-8", "gb18030", "gbk")
SETTINGS_SCHEMA_VERSION = 1


@dataclass
class AppSettings:
    settings_schema_version: int = SETTINGS_SCHEMA_VERSION
    plot_display: PlotDisplayOptions = field(default_factory=PlotDisplayOptions)
    recent_import_dir: str = ""
    recent_export_dir: str = ""
    recent_folder_dir: str = ""
    folder_include_subdirs: bool = False
    folder_auto_read_headers: bool = False
    window_width: int = 1400
    window_height: int = 900
    window_maximized: bool = False
    csv_encoding_order: tuple[str, ...] = DEFAULT_CSV_ENCODING_ORDER
    log_level: str = "INFO"

    def normalized(self) -> "AppSettings":
        return AppSettings(
            settings_schema_version=_parse_int(self.settings_schema_version, SETTINGS_SCHEMA_VERSION, 1, SETTINGS_SCHEMA_VERSION),
            plot_display=self.plot_display.normalized(),
            recent_import_dir=str(self.recent_import_dir or ""),
            recent_export_dir=str(self.recent_export_dir or ""),
            recent_folder_dir=str(self.recent_folder_dir or ""),
            folder_include_subdirs=bool(self.folder_include_subdirs),
            folder_auto_read_headers=bool(self.folder_auto_read_headers),
            window_width=_parse_int(self.window_width, 1400, 640, 10000),
            window_height=_parse_int(self.window_height, 900, 480, 10000),
            window_maximized=bool(self.window_maximized),
            csv_encoding_order=_normalize_encoding_order(self.csv_encoding_order),
            log_level=_normalize_log_level(self.log_level),
        )


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def get_default_settings_path() -> Path:
    return get_project_root() / "curve_viewer" / "resources" / "default_app_settings.ini"


def get_user_settings_path() -> Path:
    return get_project_root() / "app_settings.ini"


def load_app_settings(path: Path | None = None) -> AppSettings:
    config = configparser.ConfigParser(interpolation=None)
    default_path = get_default_settings_path()
    target_path = path or get_user_settings_path()

    try:
        if default_path.exists():
            config.read(default_path, encoding="utf-8")
        if target_path.exists():
            config.read(target_path, encoding="utf-8")
    except Exception:
        return AppSettings()

    try:
        return _settings_from_config(config).normalized()
    except Exception:
        return AppSettings()


def save_app_settings(settings: AppSettings, path: Path | None = None) -> None:
    target_path = path or get_user_settings_path()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    config = _settings_to_config(settings.normalized())
    with target_path.open("w", encoding="utf-8") as handle:
        config.write(handle)


def plot_display_options_to_dict(options: PlotDisplayOptions) -> dict[str, str]:
    normalized = options.normalized()
    return {
        "show_grid": _bool_to_string(normalized.show_grid),
        "show_legend": _bool_to_string(normalized.show_legend),
        "antialias": _bool_to_string(normalized.antialias),
        "default_line_width": str(normalized.default_line_width),
        "default_show_symbols": _bool_to_string(normalized.default_show_symbols),
        "default_symbol_size": str(normalized.default_symbol_size),
        "background_mode": normalized.background_mode,
        "show_title": _bool_to_string(normalized.show_title),
        "plot_title": normalized.plot_title,
        "x_axis_title": normalized.x_axis_title,
        "y_axis_title": normalized.y_axis_title,
        "grid_alpha": str(normalized.grid_alpha),
        "draw_mode": normalized.draw_mode,
        "nan_policy": normalized.nan_policy,
        "max_display_points": str(normalized.max_display_points),
        "downsample_method": normalized.downsample_method,
        "curve_name_format": normalized.curve_name_format,
        "legend_position": normalized.legend_position,
        "legend_font_size": str(normalized.legend_font_size),
        "color_scheme": normalized.color_scheme,
        "x_axis_mode": normalized.x_axis_mode,
        "datetime_display_format": normalized.datetime_display_format,
        "show_time_gaps": _bool_to_string(normalized.show_time_gaps),
        "gap_factor": str(normalized.gap_factor),
        "gap_min_seconds": str(normalized.gap_min_seconds),
        "gap_max_regions": str(normalized.gap_max_regions),
    }


def plot_display_options_from_mapping(mapping: Mapping[str, str]) -> PlotDisplayOptions:
    defaults = PlotDisplayOptions()
    return PlotDisplayOptions(
        show_grid=_parse_bool(mapping.get("show_grid"), defaults.show_grid),
        show_legend=_parse_bool(mapping.get("show_legend"), defaults.show_legend),
        antialias=_parse_bool(mapping.get("antialias"), defaults.antialias),
        default_line_width=_parse_float(mapping.get("default_line_width"), defaults.default_line_width),
        default_show_symbols=_parse_bool(mapping.get("default_show_symbols"), defaults.default_show_symbols),
        default_symbol_size=_parse_int(mapping.get("default_symbol_size"), defaults.default_symbol_size),
        background_mode=mapping.get("background_mode", defaults.background_mode),
        show_title=_parse_bool(mapping.get("show_title"), defaults.show_title),
        plot_title=mapping.get("plot_title", defaults.plot_title),
        x_axis_title=mapping.get("x_axis_title", defaults.x_axis_title),
        y_axis_title=mapping.get("y_axis_title", defaults.y_axis_title),
        grid_alpha=_parse_float(mapping.get("grid_alpha"), defaults.grid_alpha),
        draw_mode=mapping.get("draw_mode", defaults.draw_mode),
        nan_policy=mapping.get("nan_policy", defaults.nan_policy),
        max_display_points=_parse_int(mapping.get("max_display_points"), defaults.max_display_points),
        downsample_method=mapping.get("downsample_method", defaults.downsample_method),
        curve_name_format=mapping.get("curve_name_format", defaults.curve_name_format),
        legend_position=mapping.get("legend_position", defaults.legend_position),
        legend_font_size=_parse_int(mapping.get("legend_font_size"), defaults.legend_font_size),
        color_scheme=mapping.get("color_scheme", defaults.color_scheme),
        x_axis_mode=mapping.get("x_axis_mode", defaults.x_axis_mode),
        datetime_display_format=mapping.get("datetime_display_format", defaults.datetime_display_format),
        show_time_gaps=_parse_bool(mapping.get("show_time_gaps"), defaults.show_time_gaps),
        gap_factor=_parse_float(mapping.get("gap_factor"), defaults.gap_factor),
        gap_min_seconds=_parse_float(mapping.get("gap_min_seconds"), defaults.gap_min_seconds),
        gap_max_regions=_parse_int(mapping.get("gap_max_regions"), defaults.gap_max_regions),
    )


def _settings_from_config(config: configparser.ConfigParser) -> AppSettings:
    defaults = AppSettings()
    app = config["app"] if config.has_section("app") else {}
    plot_display = plot_display_options_from_mapping(config["plot_display"] if config.has_section("plot_display") else {})
    window = config["window"] if config.has_section("window") else {}
    paths = config["paths"] if config.has_section("paths") else {}
    import_settings = config["import"] if config.has_section("import") else {}
    folder_settings = config["folder"] if config.has_section("folder") else {}
    logging_settings = config["logging"] if config.has_section("logging") else {}
    return AppSettings(
        settings_schema_version=_parse_int(
            app.get("settings_schema_version"),
            defaults.settings_schema_version,
            1,
            SETTINGS_SCHEMA_VERSION,
        ),
        plot_display=plot_display,
        recent_import_dir=paths.get("recent_import_dir", defaults.recent_import_dir),
        recent_export_dir=paths.get("recent_export_dir", defaults.recent_export_dir),
        recent_folder_dir=folder_settings.get("recent_folder_dir", defaults.recent_folder_dir),
        folder_include_subdirs=_parse_bool(folder_settings.get("include_subdirs"), defaults.folder_include_subdirs),
        folder_auto_read_headers=_parse_bool(folder_settings.get("auto_read_headers"), defaults.folder_auto_read_headers),
        window_width=_parse_int(window.get("width"), defaults.window_width, 640, 10000),
        window_height=_parse_int(window.get("height"), defaults.window_height, 480, 10000),
        window_maximized=_parse_bool(window.get("maximized"), defaults.window_maximized),
        csv_encoding_order=_parse_encoding_order(import_settings.get("csv_encoding_order"), defaults.csv_encoding_order),
        log_level=_normalize_log_level(logging_settings.get("level", defaults.log_level)),
    )


def _settings_to_config(settings: AppSettings) -> configparser.ConfigParser:
    normalized = settings.normalized()
    config = configparser.ConfigParser(interpolation=None)
    config["app"] = {
        "settings_schema_version": str(normalized.settings_schema_version),
    }
    config["plot_display"] = plot_display_options_to_dict(normalized.plot_display)
    config["window"] = {
        "width": str(normalized.window_width),
        "height": str(normalized.window_height),
        "maximized": _bool_to_string(normalized.window_maximized),
    }
    config["paths"] = {
        "recent_import_dir": normalized.recent_import_dir,
        "recent_export_dir": normalized.recent_export_dir,
    }
    config["import"] = {
        "csv_encoding_order": ",".join(normalized.csv_encoding_order),
    }
    config["folder"] = {
        "recent_folder_dir": normalized.recent_folder_dir,
        "include_subdirs": _bool_to_string(normalized.folder_include_subdirs),
        "auto_read_headers": _bool_to_string(normalized.folder_auto_read_headers),
    }
    config["logging"] = {
        "level": normalized.log_level,
    }
    return config


def _parse_bool(value: object, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    return default


def _parse_float(value: object, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _parse_int(value: object, default: int, minimum: int | None = None, maximum: int | None = None) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = default
    if minimum is not None:
        number = max(minimum, number)
    if maximum is not None:
        number = min(maximum, number)
    return number


def _parse_encoding_order(value: object, default: tuple[str, ...]) -> tuple[str, ...]:
    if value is None:
        return default
    if isinstance(value, str):
        parts = [part.strip() for part in value.split(",")]
    else:
        parts = [str(part).strip() for part in value]
    return _normalize_encoding_order(tuple(part for part in parts if part))


def _normalize_encoding_order(value: tuple[str, ...]) -> tuple[str, ...]:
    encodings = tuple(str(item).strip() for item in value if str(item).strip())
    return encodings or DEFAULT_CSV_ENCODING_ORDER


def _normalize_log_level(value: object) -> str:
    text = str(value or "INFO").strip().upper()
    return text if text in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"} else "INFO"


def _bool_to_string(value: bool) -> str:
    return "true" if value else "false"
