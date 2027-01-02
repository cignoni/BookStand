"""Graph of the wall thickness along the sheet, where points can be dragged."""

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget
from .profile import CURVE, profile, sampled, smooth
from .project import CONTROLS

NAMES, LOW, HIGH, STEP = next(
    (ramp[4], *curve[4:7])
    for ramp in CONTROLS
    for curve in CONTROLS
    if (ramp[1], curve[1]) == ("ramp", "curve")
)
PARTS = ["Lip", "", "Shelf", "", "Front panel", "Crown", "Rear panel"]
# Neighbours up to this distance follow a dragged point, in mm.
REACH = 35
LEFT, TOP, RIGHT, BOTTOM = 34, 46, 12, 22
INK, FAINT, LINE = QColor("#233d53"), QColor("#6b8292"), QColor("#126888")


class Graph(QWidget):
    # After a drag or a key, when the curve has changed.
    edited = Signal()
    # The point under the pointer, or -1.
    pointed = Signal(int)

    def __init__(self):
        super().__init__()
        self.setFixedHeight(200)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName("Thickness curve")
        self.p = self.model = None
        self.values = []  # The last custom curve, also while another profile is used.
        self.at = -1
        self.held = None

    def show_design(self, p):
        self.p, self.model = p, profile(p)
        self.held = None
        self.update()

    def frame(self):
        return QRectF(
            LEFT, TOP, self.width() - LEFT - RIGHT, self.height() - TOP - BOTTOM
        )

    def scales(self):
        """Pixels per mm along the sheet and of thickness."""
        frame, top = self.frame(), HIGH * max(1, self.p["wall"] / 100)
        return frame.width() / self.model.breaks[-1], frame.height() / top

    def place(self, s, t):
        frame, (x, y) = self.frame(), self.scales()
        return [
            QPointF(frame.left() + a * x, frame.bottom() - b * y) for a, b in zip(s, t)
        ]

    def paintEvent(self, event):
        if not self.model:
            return
        model, frame, (sx, sy) = self.model, self.frame(), self.scales()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("white"))
        painter.drawRoundedRect(self.rect(), 6, 6)
        font = painter.font()
        font.setPixelSize(11)
        painter.setFont(font)
        # Bands show the parts of the stand. The bends between them have no name.
        edges = frame.left() + model.breaks * sx
        for i, (name, a, b) in enumerate(zip(PARTS, edges, edges[1:])):
            if i % 2:
                painter.fillRect(
                    QRectF(a, frame.top(), b - a, frame.height()), "#e8eff3"
                )
            painter.setPen(FAINT)
            middle = QRectF((a + b) / 2 - 50, TOP - 17, 100, 14)
            painter.drawText(middle, Qt.AlignCenter, name if b > a else "")
        for t in range(int(frame.height() / sy) + 1):
            y = frame.bottom() - t * sy
            painter.setPen(QPen(QColor("#d5dfe6"), 1))
            painter.drawLine(QPointF(frame.left(), y), QPointF(frame.right(), y))
            painter.setPen(FAINT)
            painter.drawText(QRectF(0, y - 7, LEFT - 7, 14), Qt.AlignRight, str(t))
        for s in range(0, int(model.breaks[-1]) + 1, 50):
            x = frame.left() + s * sx
            painter.drawText(
                QRectF(x - 20, frame.bottom() + 4, 40, 14), Qt.AlignCenter, str(s)
            )
        s = np.union1d(np.linspace(0, model.breaks[-1], 500), model.knots)
        lines = [(self.p["ramp"], model, QPen(LINE, 2))]
        if self.p["ramp"] == "custom":
            usual = "ribbed" if self.p["rib"] else "light"
            pen = QPen(QColor("#8fa3b0"), 1.5, Qt.DashLine)
            lines.insert(0, (usual, profile(dict(self.p, ramp=usual)), pen))
        for _, shown, pen in lines:
            painter.setPen(pen)
            painter.drawPolyline(QPolygonF(self.place(s, shown.t(s))))
        x = frame.left()
        for name, _, pen in reversed(lines):
            painter.setPen(pen)
            painter.drawLine(QPointF(x, 15), QPointF(x + 22, 15))
            painter.setPen(INK)
            painter.drawText(QPointF(x + 28, 19), NAMES[name])
            x += 46 + painter.fontMetrics().horizontalAdvance(NAMES[name])
        painter.setPen(QPen(QColor("white"), 1.5))
        for i, point in enumerate(self.place(model.knots, model.t(model.knots))):
            painter.setBrush(QColor("#f0561d") if i == self.at else LINE)
            size = 6 if i == self.at else 4
            painter.drawEllipse(point, size, size)
        painter.setPen(INK)
        painter.drawText(
            QRectF(x, 8, frame.right() - x, 15),
            Qt.AlignRight | Qt.AlignVCenter,
            self.reading(),
        )

    def reading(self):
        if self.at < 0:
            return "Thickness and distance from the front edge, mm"
        s = self.model.knots[self.at : self.at + 1]
        return (
            f"{self.model.t(s)[0]:.2f} mm thick   ·   {s[0]:.0f} mm from the front edge"
        )

    def point(self, i):
        if i != self.at:
            self.at = i
            self.pointed.emit(i)
            self.update()

    def move(self, start, change, alone):
        """Change the point and its neighbours from a start curve, in mm at 100%."""
        i = self.at
        weight = smooth(1 - abs(CURVE[1:-1] - CURVE[1 + i]) / REACH)
        if alone:
            weight = weight == 1
        start = np.array(start)
        # The point stops at the limit, and its neighbours with it.
        change = np.clip(start[i] + change, LOW, HIGH) - start[i]
        self.values = np.clip(start + weight * change, LOW, HIGH).round(3).tolist()
        self.show_design(dict(self.p, ramp="custom", curve=self.values))

    def nearest(self, event):
        x = (event.position().x() - LEFT) / self.scales()[0]
        return int(abs(self.model.knots - x).argmin())

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.point(self.nearest(event))
            self.held = event.position().y(), self.p, sampled(self.p)

    def mouseMoveEvent(self, event):
        if not self.held:
            self.point(self.nearest(event))
            return
        held = y, p, start = self.held
        s = self.model.knots[self.at : self.at + 1]
        # Panel thickness scales the curve, so the point must follow the pointer.
        scale = profile(p).t(s)[0] / start[self.at] * self.scales()[1]
        change = (y - event.position().y()) / scale
        self.move(start, change, event.modifiers() & Qt.ShiftModifier)
        self.held = held

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.held:
            before, self.held = self.held[1], None
            if self.p != before:
                self.edited.emit()

    def leaveEvent(self, event):
        if not self.held:
            self.point(-1)

    def keyPressEvent(self, event):
        aside = {Qt.Key_Left: -1, Qt.Key_Right: 1}.get(event.key())
        change = {Qt.Key_Up: STEP, Qt.Key_Down: -STEP}.get(event.key())
        if self.held or not (aside or change):
            super().keyPressEvent(event)
        elif aside or self.at < 0:
            self.point(int(np.clip(self.at + (aside or 1), 0, len(CURVE) - 3)))
        else:
            self.move(sampled(self.p), change, event.modifiers() & Qt.ShiftModifier)
            self.edited.emit()
