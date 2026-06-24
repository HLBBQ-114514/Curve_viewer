from __future__ import annotations

from PyQt5.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout


class CsvConverterDialog(QDialog):
    """Placeholder for the future Excel-to-CSV conversion workflow."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Excel 转 CSV")

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Excel 转 CSV 工具将在后续版本实现。"))

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
