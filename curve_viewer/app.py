from __future__ import annotations

import os
import sys

from curve_viewer.qt_bootstrap import configure_qt_plugin_paths

configure_qt_plugin_paths()

from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication

from curve_viewer.ui.main_window import MainWindow


def create_application(argv: list[str] | None = None) -> QApplication:
    app = QApplication.instance()
    if app is not None:
        return app
    return QApplication(argv if argv is not None else sys.argv)


def run(argv: list[str] | None = None) -> int:
    app = create_application(argv)
    window = MainWindow()
    window.show()

    auto_exit_ms = os.environ.get("CURVE_VIEWER_AUTO_EXIT_MS")
    if auto_exit_ms:
        QTimer.singleShot(int(auto_exit_ms), app.quit)

    return int(app.exec_())
