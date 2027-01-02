"""Run on a Mac with a window server. Pass a directory to save screenshots."""

import os
import sys
import time
from pathlib import Path

os.environ["QT_API"] = "pyside6"
import numpy as np
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent, QWheelEvent
from PySide6.QtWidgets import QApplication, QToolTip
from PySide6.QtTest import QTest
from bookstand.help import InfoButton
from bookstand.picture import Picture
from bookstand.window import Studio
from bookstand.project import DEFAULT, REFERENCE

app = QApplication([])
app.setStyle("Fusion")
window = Studio()
window.show()


def wait(limit=45):
    start = time.monotonic()
    while window.job or window.timer.isActive():
        QTest.qWait(50)
        assert time.monotonic() - start < limit
    QTest.qWait(200)
    print(window.metrics.text(), window.status.text(), flush=True)
    assert window.last == window.parameters() and window.exportbutton.isEnabled()


def shot(name):
    QTest.qWait(300)
    if len(sys.argv) > 1:
        target = Path(sys.argv[1]) / (name + ".png")
        window.screen().grabWindow(window.winId()).scaledToWidth(1150).save(str(target))


def mouse(kind, point, button=Qt.NoButton, held=Qt.NoButton, key=Qt.NoModifier):
    at = QPointF(*point)
    place = window.view.mapToGlobal(at)
    app.sendEvent(window.view, QMouseEvent(kind, at, place, button, held, key))


def drag(path, button=Qt.LeftButton, key=Qt.NoModifier):
    mouse(QEvent.MouseButtonPress, path[0], button, button, key)
    for point in path[1:]:
        mouse(QEvent.MouseMove, point, held=button, key=key)
    mouse(QEvent.MouseButtonRelease, path[-1], button, key=key)


def navigation():
    """Mouse gestures on the view, which ends as it was."""
    view = window.view
    start, distance = view.look(), view.camera.distance
    x, y = view.width() / 2, view.height() / 2

    def change():
        now = view.look()
        return [not np.allclose(a, b, atol=1e-6) for a, b in zip(now, start)]

    drag([(x, y), (x + 90, y - 40), (x, y)])
    assert change() == [False, False, False]
    drag([(x, y), (x + 90, y - 40)])
    assert change() == [False, True, False]
    assert np.isclose(view.camera.distance, distance)
    shot("rotated")
    view.look_from(start)
    for button, key in [
        (Qt.LeftButton, Qt.ControlModifier),
        (Qt.MiddleButton, Qt.NoModifier),
    ]:
        drag([(x, y), (x + 50, y)], button, key)
        assert change() == [True, False, False]
        view.look_from(start)
    drag([(x, y), (x, y - 50)], key=Qt.ShiftModifier)
    assert change() == [False, False, True] and view.look().height > start.height
    view.look_from(start)
    # A key pressed during a drag changes the gesture without a jump.
    mouse(QEvent.MouseButtonPress, (x, y), Qt.LeftButton, Qt.LeftButton)
    mouse(QEvent.MouseMove, (x + 200, y), held=Qt.LeftButton, key=Qt.ShiftModifier)
    assert change() == [False, False, False]
    mouse(QEvent.MouseButtonRelease, (x + 200, y), Qt.LeftButton)
    mouse(QEvent.MouseMove, (x, y))
    assert change() == [False, False, False]
    for turn in (120, -120):
        at = QPointF(x, y)
        wheel = QWheelEvent(
            at, view.mapToGlobal(at), QPoint(), QPoint(0, turn),
            Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False,
        )  # fmt: skip
        app.sendEvent(view, wheel)
        assert change()[2] == (turn > 0)
    # A double click centers the point of the model under the pointer.
    point = None
    for dx in range(-160, 161, 20):
        if view.pick(*(view.devicePixelRatioF() * np.array([x + dx, y - 60]))):
            point = x + dx, y + 60
            break
    assert point
    mouse(QEvent.MouseButtonDblClick, point, Qt.LeftButton, Qt.LeftButton)
    mouse(QEvent.MouseButtonRelease, point, Qt.LeftButton)
    offset = (view.look().focus - start.focus) @ start.axes[:, :2] / start.height
    aim = np.array([point[0] - x, y - point[1]]) / view.height()
    np.testing.assert_allclose(offset, aim, atol=2 / view.height())
    assert np.isclose(view.look().height, start.height / 1.25)
    shot("centered")
    view.look_from(start)


def graph_edits():
    """Draw a curve, leave it for another wall profile and return to it."""
    graph, ramp = window.graph, window.inputs["ramp"]
    window.tabs.setCurrentIndex(2)
    window.camera.setCurrentIndex(0)
    window.graphbutton.click()
    QTest.qWait(200)

    def height(i):
        knot = graph.model.knots[i : i + 1]
        return graph.model.t(knot)[0], graph.place(knot, graph.model.t(knot))[0]

    def pull(i, pixels, key=Qt.NoModifier):
        at = height(i)[1]
        for kind, y, held in [
            (QEvent.MouseMove, 0, Qt.NoButton),
            (QEvent.MouseButtonPress, 0, Qt.LeftButton),
            (QEvent.MouseMove, pixels, Qt.LeftButton),
            (QEvent.MouseButtonRelease, pixels, Qt.NoButton),
        ]:
            point = at - QPointF(0, y)
            button = Qt.NoButton if kind == QEvent.MouseMove else Qt.LeftButton
            place = graph.mapToGlobal(point)
            app.sendEvent(graph, QMouseEvent(kind, point, place, button, held, key))
        assert abs(height(i)[1].y() - (at.y() - pixels)) < 0.1
        assert "mark" in window.view.actors

    window.inputs["wall"].setValue(110)
    before, near = height(14)[0], height(15)[0]
    pull(14, 30)
    assert ramp.currentData() == "custom" and height(15)[0] > near + 0.5
    shot("curve")
    wait()
    assert window.last["curve"] == graph.values and height(14)[0] > before + 1
    near = height(15)[0]
    pull(14, -10, Qt.ShiftModifier)
    assert height(15)[0] == near
    drawn = graph.values
    ramp.setCurrentIndex(ramp.findData("light"))
    assert window.parameters()["curve"] == []
    ramp.setCurrentIndex(ramp.findData("custom"))
    assert window.parameters()["curve"] == drawn
    QTest.keyClick(graph, Qt.Key_Up)
    assert np.isclose(graph.values[14], drawn[14] + 0.05)
    QTest.keyClick(graph, Qt.Key_Right)
    assert graph.at == 15
    wait()
    window.graphbutton.click()
    graph.point(-1)
    assert "mark" not in window.view.actors


try:
    wait()
    assert window.last == DEFAULT
    shot("editor")
    navigation()
    window.oldbutton.click()
    assert window.heading.text().startswith("18")
    wait()
    assert window.last == REFERENCE
    window.resetbutton.click()
    wait()
    assert window.last == DEFAULT
    plain = len(window.view.actors)
    window.book.click()
    assert len(window.view.actors) == plain + 4
    shot("book")
    panel = window.analysis
    window.tabs.setCurrentWidget(panel)
    assert window.through.isHidden()
    panel.books.setCurrentIndex(1)
    assert panel.book().thickness == 17 and panel.mass.value() == 0.42
    assert len(window.view.actors) == plain + 5 and window.legend.text().count("145")
    shot("cover")
    window.through.click()
    assert len(window.view.actors) == plain + 4
    shot("see-through")
    window.through.click()
    panel.sizes["thickness"].setValue(60)
    assert panel.books.currentText() == "Custom book" and not panel.book().cover
    assert "too thick" in window.legend.text()
    for i in range(1, panel.books.count() - 1):
        panel.books.setCurrentIndex(i)
        assert (panel.book(), panel.mass.value()) == panel.books.itemData(i)
        QTest.qWait(50)
        assert panel.page.width() <= panel.page.parentWidget().width()
    panel.books.setCurrentIndex(3)
    assert "Use no front lip" in window.legend.text()
    window.inputs["front"].click()
    wait()
    assert window.legend.text().startswith("Tips forward")
    window.view.view_vector((-1, 0.35, -0.8), viewup=(0, 1, 0))
    window.view.fit()
    shot("spine")
    window.inputs["front"].click()
    wait()
    panel.books.setCurrentIndex(0)
    assert panel.book() is None and panel.mass.value() == 1
    assert window.through.isHidden() and len(window.view.actors) == plain + 4
    window.camera.setCurrentIndex(2)
    shot("book-side")
    window.camera.setCurrentIndex(0)
    panel.books.setCurrentIndex(1)
    start = window.start
    # A small and noisy render of the current view.
    window.start = lambda view: start(view=dict(view, width=480, samples=8))
    window.renderbutton.click()
    assert window.mode == "render" and not window.tabs.isEnabled()
    window.start = start
    wait(120)
    picture = window.findChild(Picture)
    assert picture.pixmap.width() == 480 and window.renderbutton.isEnabled()
    if len(sys.argv) > 1:
        picture.grab().save(str(Path(sys.argv[1]) / "render.png"))
    picture.close()
    window.renderbutton.click()
    QTest.qWait(250)
    window.cancelbutton.click()
    assert not window.job and window.renderbutton.isEnabled()
    panel.books.setCurrentIndex(0)
    window.camera.setCurrentIndex(2)
    window.tabs.setCurrentIndex(1)
    window.inputs["rows"].setValue(12)
    window.inputs["web"].setValue(2.25)
    wait()
    assert window.last["rows"] == 12
    shot("lattice")
    shot("book-lattice")
    window.book.click()
    assert len(window.view.actors) == plain and window.legend.isHidden()
    window.camera.setCurrentIndex(4)
    shot("logo")
    graph_edits()
    controls = window.inputs
    window.inputs["lloyd"].setValue(6)
    for name, shown in [
        ("random", "points"),
        ("poisson", "distance"),
        ("diamond", "square"),
        ("circles", "largest"),
    ]:
        choice = controls["pattern"]
        choice.setCurrentIndex(choice.findData(name))
        assert controls["lloyd"].value() == 0
        assert controls["seed"].isHidden() == (name == "diamond")
        assert not controls[shown].isHidden() and controls["rows"].isHidden()
        wait()
        assert window.last["pattern"] == name and "openings" in window.count.text()
        shot(name)
    window.camera.setCurrentIndex(0)
    assert not controls["packing"].isHidden() and window.last["packing"] == 10
    shot("circles-upright")
    assert "roofs" not in window.count.text()
    controls["largest"].setValue(40)
    wait()
    shot("ellipses")
    controls["shape"].setCurrentIndex(1)
    wait()
    assert "long roofs" in window.count.text()
    shot("full-circles")
    window.camera.setCurrentIndex(4)
    window.apply(dict(DEFAULT, pattern="random", points=90, lloyd=2))
    assert window.parameters()["points"] == 90 and controls["lloyd"].value() == 2
    assert not controls["points"].isHidden() and controls["distance"].isHidden()
    controls["pattern"].setCurrentIndex(0)
    assert controls["lloyd"].value() == DEFAULT["lloyd"]
    assert controls["points"].isHidden() and not controls["rows"].isHidden()
    window.tabs.setCurrentIndex(0)
    controls["drop"].setValue(91)
    controls["height"].setValue(130)
    assert controls["drop"].value() == 65
    controls["lean"].setValue(30)
    controls["front"].click()
    assert not controls["logo"].isEnabled() and not controls["lip"].isEnabled()
    assert window.camera.currentIndex() == 0
    wait()
    assert len(window.view.parts) == 1
    window.tabs.widget(0).findChildren(InfoButton)[4].click()
    assert "Crown drop" in QToolTip.text()
    shot("options")
    QToolTip.hideText()
    controls["front"].click()
    assert controls["logo"].isEnabled()
    controls["logo"].click()
    wait()
    assert len(window.view.parts) == 1 and not controls["depth"].isEnabled()
    shot("no-logo")
    window.scene.setCurrentIndex(3)
    assert window.view.reference is not None
    assert window.book.isHidden()
    print(window.metrics.text(), flush=True)
    shot("field")
    window.units.setCurrentIndex(1)
    window.scene.setCurrentIndex(0)
    window.wire.click()
    window.resetbutton.click()
    wait()
finally:
    window.close()
