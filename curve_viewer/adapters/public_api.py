from __future__ import annotations

from typing import Optional


def open_curve_viewer(parent=None, files: Optional[list[str]] = None):
    """Create and show Curve Viewer without depending on external project state."""
    import sys

    from curve_viewer.qt_bootstrap import configure_qt_plugin_paths

    configure_qt_plugin_paths()

    from PyQt5.QtWidgets import QApplication

    from curve_viewer.ui.main_window import MainWindow

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv[:1])

    window = MainWindow(parent)
    for file_path in files or []:
        window.load_file(file_path, show_errors=False)
    window.show()
    return window


def open_curve_viewer_with_tables(parent=None, tables: Optional[list[dict]] = None):
    """Reserved for future external DataFrame/table input without project coupling."""
    raise NotImplementedError(
        "open_curve_viewer_with_tables will accept external table payloads in a future version."
    )
