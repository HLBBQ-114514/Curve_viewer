from __future__ import annotations

from PyQt5.QtWidgets import QFileDialog


class ImportDialog(QFileDialog):
    """Small wrapper reserved for future import options."""

    def __init__(self, parent=None, caption: str = "Import Data File") -> None:
        super().__init__(parent, caption)
        self.setFileMode(QFileDialog.ExistingFile)
