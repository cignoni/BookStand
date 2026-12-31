"""Windowed end-to-end FEM test. Requires CCX."""

import os
import sys
import time
from pathlib import Path

os.environ["QT_API"] = "pyside6"
import numpy as np
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtTest import QTest
from bookstand.window import Studio

app = QApplication([])
app.setStyle("Fusion")
window = Studio()
window.show()


def wait():
    start = time.monotonic()
    while window.job or window.timer.isActive():
        QTest.qWait(100)
        assert time.monotonic() - start < 300
    QTest.qWait(300)
    print(window.metrics.text(), window.status.text(), flush=True)


def shot(name):
    QTest.qWait(350)
    if len(sys.argv) > 1:
        target = Path(sys.argv[1]) / (name + ".png")
        window.view.screenshot(str(target))


try:
    QMessageBox.warning = lambda *args: print("Warning", args, flush=True)
    wait()
    panel = window.analysis
    window.tabs.setCurrentWidget(panel)
    assert panel.run.isEnabled()
    panel.run.click()
    print(panel.folder, flush=True)
    wait()
    assert len(panel.results) == 2
    viewer = window.view
    iren = viewer.iren.interactor
    width, height = iren.GetSize()
    for x in range(width // 3, width * 2 // 3, 15):
        iren.SetEventPosition(x, height // 2)
        iren.InvokeEvent("RightButtonPressEvent")
        iren.InvokeEvent("RightButtonReleaseEvent")
        if viewer.selected is not None:
            break
    assert viewer.selected is not None
    window.peak()
    print(window.probe.text(), flush=True)
    shot("stress")
    window.scene.setCurrentIndex(window.scene.currentIndex() + 1)
    window.units.setCurrentIndex(1)
    mesh = window.view.reference
    original = mesh.points.copy()
    window.warp.setValue(8)
    np.testing.assert_allclose(window.view.shown.points, original + 8 * mesh["U"])
    np.testing.assert_equal(mesh.points, original)
    window.peak()
    shot("displacement")
    window.warp.setValue(0)
    np.testing.assert_equal(window.view.shown.points, original)
    panel.mass.setValue(2.0)
    assert window.scene.currentIndex() == 0 and not panel.results
    panel.restore(panel.folder)
    assert panel.mass.value() == 1 and len(panel.results) == 2
    # The load of a real book: solve one case, change it, and restore the run.
    panel.books.setCurrentIndex(1)
    panel.support.setCurrentIndex(1)
    panel.run.click()
    wait()
    assert len(panel.results) == 1 and "Ghost" in panel.summary.text()
    book, folder = panel.book(), panel.folder
    window.resize(980, 710)
    shot("book")
    QTest.qWait(300)
    if len(sys.argv) > 1:
        window.grab().save(str(Path(sys.argv[1]) / "book-panel.png"))
    panel.books.setCurrentIndex(0)
    assert not panel.results
    panel.restore(folder)
    assert panel.book() == book and panel.mass.value() == 0.42
    assert panel.reopen.isEnabled()
    panel.support.setCurrentIndex(0)
    panel.mass.setValue(2.0)
    panel.run.click()
    QTest.qWait(250)
    window.cancelbutton.click()
    assert not window.job
finally:
    window.close()
