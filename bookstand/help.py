"""Short explanations shown on hover and from the small i buttons."""

from html import escape
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QToolButton, QToolTip, QWidget


def info(title, text):
    # Rich text makes Qt wrap long tooltips.
    return f"<b>{escape(title)}</b><br>{escape(text)}"


class InfoButton(QToolButton):
    def __init__(self, title, text):
        super().__init__()
        self.setObjectName("info")
        self.setText("i")
        self.setCursor(Qt.WhatsThisCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.setAccessibleName("About " + title)
        self.setToolTip(info(title, text))
        self.clicked.connect(self.popup)

    def popup(self):
        below = self.mapToGlobal(QPoint(0, self.height()))
        QToolTip.showText(below, self.toolTip(), self, self.rect(), 20000)


def labelled(title, field, text):
    """Form label with its info button, and the field with the same explanation."""
    field.setToolTip(info(title, text))
    label = QWidget()
    line = QHBoxLayout(label)
    line.setContentsMargins(0, 0, 0, 0)
    name = QLabel(title)
    name.setToolTip(field.toolTip())
    line.addWidget(name)
    line.addWidget(InfoButton(title, text))
    return label, field
