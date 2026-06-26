# Curve_viewer Settings INI

`app_settings.ini` is the local application settings file for Curve_viewer.
It stores UI and application preferences only. It is not a project file and does not store imported data.

## Location

During development the user settings file is stored at the project root:

```text
app_settings.ini
```

The path is resolved by `curve_viewer.core.settings_manager.get_user_settings_path()`.
The code keeps this path behind a function so it can later move to:

```text
%LOCALAPPDATA%/Curve_viewer/app_settings.ini
```

`app_settings.ini` is ignored by Git. Do not commit local user settings.

## Schema

Current schema:

```ini
[app]
settings_schema_version = 1
```

If `[app]` or `settings_schema_version` is missing, Curve_viewer treats the file as schema version `1`.
Unsupported future versions are clamped to the current supported version by the loader.

## Example

```ini
[app]
settings_schema_version = 1

[plot_display]
show_grid = true
show_legend = true
antialias = true
default_line_width = 2.0
default_show_symbols = false
default_symbol_size = 5
background_mode = default
show_title = false
plot_title =
x_axis_title =
y_axis_title =
grid_alpha = 0.35
draw_mode = line
nan_policy = break
max_display_points = 5000
downsample_method = min_max
curve_name_format = file_y
legend_position = top_right
legend_font_size = 10
color_scheme = default
x_axis_mode = raw
datetime_display_format = %Y-%m-%d %H:%M:%S
show_time_gaps = true
gap_factor = 10.0
gap_min_seconds = 60.0
gap_max_regions = 50

[window]
width = 1400
height = 900
maximized = false

[paths]
recent_import_dir =
recent_export_dir =

[import]
csv_encoding_order = utf-8-sig,utf-8,gb18030,gbk

[folder]
recent_folder_dir =
include_subdirs = false
auto_read_headers = false

[logging]
level = INFO
```

## Sections And Fields

### `[app]`

| Field | Default | Type | Notes |
| --- | --- | --- | --- |
| `settings_schema_version` | `1` | integer | INI schema version. Missing means version `1`. |

### `[plot_display]`

| Field | Default | Type | Notes |
| --- | --- | --- | --- |
| `show_grid` | `true` | boolean | Toolbar grid visibility. |
| `show_legend` | `true` | boolean | Toolbar legend visibility. |
| `antialias` | `true` | boolean | PyQtGraph antialias option. |
| `default_line_width` | `2.0` | float | Clamped to `1.0` to `6.0`. |
| `default_show_symbols` | `false` | boolean | Derived from draw mode when normalized. |
| `default_symbol_size` | `5` | integer | Clamped to `1` to `12`. |
| `background_mode` | `default` | enum key | See valid keys below. |
| `show_title` | `false` | boolean | Whether plot title is shown. |
| `plot_title` | empty | string | User text, kept as entered. |
| `x_axis_title` | empty | string | User text, kept as entered. |
| `y_axis_title` | empty | string | User text, kept as entered. |
| `grid_alpha` | `0.35` | float | Clamped to `0.0` to `1.0`. |
| `draw_mode` | `line` | enum key | See valid keys below. |
| `nan_policy` | `break` | enum key | See valid keys below. |
| `max_display_points` | `5000` | integer | Clamped to `1000` to `200000`. |
| `downsample_method` | `min_max` | enum key | Display downsampling method. See valid keys below. |
| `curve_name_format` | `file_y` | enum key | See valid keys below. |
| `legend_position` | `top_right` | enum key | See valid keys below. |
| `legend_font_size` | `10` | integer | Clamped to `8` to `16`. |
| `color_scheme` | `default` | enum key | See valid keys below. |
| `x_axis_mode` | `raw` | enum key | See valid keys below. |
| `datetime_display_format` | `%Y-%m-%d %H:%M:%S` | string | Python datetime format string. |
| `show_time_gaps` | `true` | boolean | Whether original X gap overlay regions are shown. |
| `gap_factor` | `10.0` | float | Gap must exceed normal interval by this factor. Clamped to `2.0` to `100.0`. |
| `gap_min_seconds` | `60.0` | float | Minimum gap duration for time axis modes. Clamped to `0.0` to `86400.0`. |
| `gap_max_regions` | `50` | integer | Maximum overlay regions to draw. Clamped to `0` to `1000`. |

### `[window]`

| Field | Default | Type | Notes |
| --- | --- | --- | --- |
| `width` | `1400` | integer | Clamped to at least `640`. |
| `height` | `900` | integer | Clamped to at least `480`. |
| `maximized` | `false` | boolean | Restores maximized state on startup. |

### `[paths]`

| Field | Default | Type | Notes |
| --- | --- | --- | --- |
| `recent_import_dir` | empty | string | Last import folder. Does not store file data. |
| `recent_export_dir` | empty | string | Last PNG export folder. |

### `[import]`

| Field | Default | Type | Notes |
| --- | --- | --- | --- |
| `csv_encoding_order` | `utf-8-sig,utf-8,gb18030,gbk` | comma-separated strings | CSV import fallback order. |

### `[folder]`

| Field | Default | Type | Notes |
| --- | --- | --- | --- |
| `recent_folder_dir` | empty | string | Last folder selected in folder browser mode. |
| `include_subdirs` | `false` | boolean | Whether folder scans include subdirectories. Default scans only the selected folder. |
| `auto_read_headers` | `false` | boolean | Reserved switch for automatic metadata pre-read. Default is on-demand metadata loading. |

### `[logging]`

| Field | Default | Type | Notes |
| --- | --- | --- | --- |
| `level` | `INFO` | enum key | Reserved for later logging integration. |

## Valid Enum Keys

All program options are saved as stable English keys. They are not saved as Chinese UI labels or numeric enum values.

### `draw_mode`

```text
line
points
line_points
```

### `background_mode`

```text
default
white
black
```

### `curve_name_format`

```text
file_y
y_only
file_x_y
```

### `legend_position`

```text
top_right
top_left
bottom_right
bottom_left
```

### `nan_policy`

```text
break
connect
```

### `downsample_method`

```text
none
stride
min_max
lttb
```

### `color_scheme`

```text
default
high_contrast
soft
```

### `x_axis_mode`

```text
raw
absolute_datetime
relative_seconds
relative_minutes
relative_hours
relative_days
```

### `logging.level`

```text
DEBUG
INFO
WARNING
ERROR
CRITICAL
```

## Compatibility And Fallbacks

- Missing fields use dataclass defaults.
- Invalid enum values are normalized back to defaults.
- Legacy Chinese labels are accepted on read where compatibility aliases exist, but new saves always write English keys.
- Boolean fields accept values such as `true/false`, `yes/no`, `on/off`, and `1/0`.
- Numeric fields are parsed safely and clamped to supported ranges.

## Not Saved

The INI file never saves:

- DataFrame objects;
- raw data points;
- curve payload arrays;
- imported CSV / Excel file contents;
- PNG export contents;
- project state;
- large file history.
- scanned folder file lists.

Only recent import/export/folder directories are stored.
