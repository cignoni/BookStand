"""Window that shows a finished render and saves it."""

from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QLabel,
    QMessageBox,
    QVBoxLayout,
)


class Picture(QDialog):
    def __init__(self, parent, path):
        super().__init__(parent)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle("Render")
        # Kept here, because the next render replaces the file.
        self.data = path.read_bytes()
        self.pixmap = QPixmap()
        self.pixmap.loadFromData(self.data)
        self.label = QLabel(alignment=Qt.AlignCenter)
        self.label.setMinimumSize(320, 240)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Close)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.close)
        layout = QVBoxLayout(self)
        layout.addWidget(self.label, 1)
        layout.addWidget(buttons)
        size = self.pixmap.size().scaled(
            parent.size() * 0.85, Qt.AspectRatioMode.KeepAspectRatio
        )
        self.resize(size.width(), size.height() + 50)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        ratio = self.devicePixelRatioF()
        shown = self.pixmap.scaled(
            self.label.size() * ratio, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        shown.setDevicePixelRatio(ratio)
        self.label.setPixmap(shown)

    def save(self):
        name, _ = QFileDialog.getSaveFileName(
            self, "Save render", "BookStand.png", "Picture (*.png)"
        )
        if name:
            try:
                Path(name).write_bytes(self.data)
            except OSError as error:
                QMessageBox.warning(self, "Save failed", str(error))
