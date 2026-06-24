from __future__ import annotations

import importlib.util
import os
from pathlib import Path


def configure_qt_plugin_paths() -> None:
    """Help pip/venv PyQt5 builds locate the Windows platform plugin."""
    spec = importlib.util.find_spec("PyQt5")
    if spec is None or spec.origin is None:
        return

    pyqt_root = Path(spec.origin).resolve().parent
    plugin_roots = [
        pyqt_root / "Qt5" / "plugins",
        pyqt_root / "Qt" / "plugins",
    ]

    for plugin_root in plugin_roots:
        platforms_dir = plugin_root / "platforms"
        if not (platforms_dir / "qwindows.dll").exists():
            continue

        current_platform_path = os.environ.get("QT_QPA_PLATFORM_PLUGIN_PATH", "")
        if not current_platform_path or not Path(current_platform_path).exists():
            os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(platforms_dir)

        current_plugin_path = os.environ.get("QT_PLUGIN_PATH", "")
        if not current_plugin_path or not Path(current_plugin_path).exists():
            os.environ["QT_PLUGIN_PATH"] = str(plugin_root)
        return
