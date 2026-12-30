"""Run on a Mac with a window server. Pass a directory to save screenshots."""

import os
import sys
import time
from pathlib import Path

os.environ["QT_API"] = "pyside6"
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from bookstand.window import Studio
from bookstand.project import DEFAULT

app = QApplication([])
app.setStyle("Fusion")
window = Studio()
window.show()


def wait():
    start = time.monotonic()
    while window.job or window.timer.isActive():
        QTest.qWait(50)
        assert time.monotonic() - start < 45
    QTest.qWait(200)
    print(window.metrics.text(), window.status.text(), flush=True)
    assert window.last == window.parameters() and window.exportbutton.isEnabled()


def shot(name):
    QTest.qWait(300)
    if len(sys.argv) > 1:
        target = Path(sys.argv[1]) / (name + ".png")
        window.screen().grabWindow(window.winId()).scaledToWidth(1150).save(str(target))


try:
    wait()
    assert window.last == DEFAULT
    shot("editor")
    plain = len(window.view.actors)
    window.book.click()
    assert len(window.view.actors) == plain + 4
    shot("book")
    window.camera.setCurrentIndex(2)
    shot("book-side")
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
