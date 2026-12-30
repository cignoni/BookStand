"""Desktop editor. UI and VTK live on the main thread, geometry in a QProcess."""

import json
import sys
import shutil
import tempfile
from pathlib import Path
import numpy as np
import pyvista as pv
from PySide6.QtCore import Qt, QProcess, QTimer
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QSlider,
    QDoubleSpinBox,
    QSpinBox,
    QComboBox,
    QHBoxLayout,
    QVBoxLayout,
    QTabWidget,
    QMessageBox,
    QFileDialog,
    QFrame,
    QProgressBar,
)
from . import project
from .analysis import Analysis
from .book import caption
from .profile import profile
from .viewer import Viewer, field


def button(text, action):
    b = QPushButton(text)
    b.clicked.connect(action)
    return b


def row(parent, *widgets):
    line = QHBoxLayout()
    for w in widgets:
        if w is None:
            line.addStretch()
        else:
            line.addWidget(w)
    parent.addLayout(line)


class Studio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BookStand Studio")
        self.resize(1220, 820)
        self.setMinimumSize(980, 710)
        self.setStyleSheet((Path(__file__).with_name("studio.qss")).read_text())
        self.temp = tempfile.TemporaryDirectory(prefix="bookstand-")
        self.folder = Path(self.temp.name)
        self.job = None
        self.target = None
        self.last = None
        self.info = {}
        self.timer = QTimer(self, singleShot=True, interval=280)
        self.timer.timeout.connect(self.start)
        shell = QWidget()
        self.setCentralWidget(shell)
        layout = QVBoxLayout(shell)
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(12)
        title = QLabel("BookStand  /  Studio")
        title.setObjectName("brand")
        self.openbutton = button("Open…", self.open_project)
        self.savebutton = button("Save as…", self.save_project)
        self.exportbutton = button("Export print…", self.export)
        self.exportbutton.setObjectName("primary")
        self.exportbutton.setEnabled(False)
        row(layout, title, None, self.openbutton, self.savebutton, self.exportbutton)
        body = QHBoxLayout()
        layout.addLayout(body, 1)
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setFixedWidth(318)
        body.addWidget(panel)
        left = QVBoxLayout(panel)
        left.setContentsMargins(15, 15, 15, 15)
        self.heading = QLabel("18   /   Equal spacing")
        self.heading.setObjectName("heading")
        left.addWidget(self.heading)
        self.count = QLabel()
        left.addWidget(self.count)
        self.tabs = QTabWidget()
        left.addWidget(self.tabs, 1)
        self.inputs = {}
        groups = {}
        for group, key, name, d, lo, hi, step, unit in project.CONTROLS:
            if group not in groups:
                page = QWidget()
                self.tabs.addTab(page, group)
                groups[group] = QVBoxLayout(page)
                groups[group].setContentsMargins(2, 9, 2, 3)
                groups[group].setSpacing(3)
            box = groups[group]
            spin = QSpinBox() if isinstance(d, int) else QDoubleSpinBox()
            spin.setRange(lo, hi)
            spin.setSingleStep(step)
            spin.setKeyboardTracking(False)
            spin.setSuffix(" " + unit if unit else "")
            spin.setFixedWidth(108)
            spin.setValue(d)
            spin.setObjectName(key)
            slider = QSlider(Qt.Horizontal)
            slider.setRange(0, round((hi - lo) / step))
            slider.setValue(round((d - lo) / step))
            slider.valueChanged.connect(
                lambda i, s=spin, lower=lo, t=step: s.setValue(lower + i * t)
            )
            spin.valueChanged.connect(
                lambda x, s=slider, lower=lo, t=step: self.adjust(
                    s, round((x - lower) / t)
                )
            )
            self.inputs[key] = spin
            row(box, QLabel(name), None, spin)
            box.addWidget(slider)
        for group in groups.values():
            group.addStretch()
        self.analysis = Analysis(self)
        self.tabs.addTab(self.analysis, "FEM")
        self.resetbutton = button(
            "Restore experiment 18", lambda: self.apply(project.DEFAULT)
        )
        left.addWidget(self.resetbutton)
        right = QVBoxLayout()
        body.addLayout(right, 1)
        self.scene = QComboBox()
        self.scene.addItem("Design preview", None)
        for label, file in [
            ("13 · Grip", "baseline13_grip"),
            ("13 · Slide", "baseline13_slide"),
            ("14 · Grip", "graded_grip"),
            ("14 · Slide", "graded_slide"),
        ]:
            path = project.ROOT / "Experiments/14-graded/meshes" / (file + ".ply")
            if path.exists():
                self.scene.addItem("FEM reference   /   " + label, path)
        self.units = QComboBox()
        self.units.addItems(["Stress", "Displacement"])
        self.units.hide()
        self.camera = QComboBox()
        self.camera.addItems(["Upright", "Front", "Side", "Print", "Logo"])
        self.wire = button("Edges", self.draw)
        self.wire.setCheckable(True)
        self.book = button("Book", self.show_book)
        self.book.setCheckable(True)
        self.book.setToolTip("Show a book and the areas loaded in the FEM")
        row(
            right,
            self.scene,
            self.units,
            button("PLY…", self.open_field),
            None,
            self.camera,
            self.book,
            self.wire,
            button("Fit", self.orient),
        )
        self.view = Viewer(shell)
        right.addWidget(self.view.interactor, 1)
        self.inspect = QWidget()
        strip = QHBoxLayout(self.inspect)
        strip.setContentsMargins(0, 0, 0, 0)
        self.probe = QLabel()
        strip.addWidget(self.probe, 1)
        strip.addWidget(button("Peak", self.peak))
        self.warp = QSpinBox()
        self.warp.setRange(0, 50)
        self.warp.setPrefix("Deform  ")
        self.warp.setSuffix("×")
        self.warp.valueChanged.connect(self.view.deform)
        strip.addWidget(self.warp)
        self.view.probed.connect(self.probe.setText)
        right.addWidget(self.inspect)
        self.inspect.hide()
        self.legend = QLabel()
        right.addWidget(self.legend)
        self.legend.hide()
        self.metrics = QLabel("Building the first preview…")
        self.metrics.setObjectName("metrics")
        right.addWidget(self.metrics)
        self.scene.currentIndexChanged.connect(self.change_scene)
        self.units.currentIndexChanged.connect(self.draw)
        self.camera.currentIndexChanged.connect(self.orient)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedSize(84, 5)
        self.status = QLabel()
        self.cancelbutton = button("Cancel", self.cancel)
        row(layout, self.progress, self.status, None, self.cancelbutton)
        self.applying = False
        self.changed()

    def parameters(self):
        return {key: spin.value() for key, spin in self.inputs.items()}

    def apply(self, p):
        self.applying = True
        for key, x in p.items():
            self.inputs[key].setValue(x)
        self.applying = False
        self.changed()

    def adjust(self, slider, value):
        slider.blockSignals(True)
        slider.setValue(value)
        slider.blockSignals(False)
        if not self.applying:
            self.changed()

    def changed(self):
        self.analysis.invalidate()
        if self.job:
            self.stop()
        p = self.parameters()
        self.heading.setText(
            "18   /   Equal spacing"
            if p == project.DEFAULT
            else "18   /   Custom variation"
        )
        self.count.setText(
            f"{2 * p['rows'] * p['columns']} openings    ·    2 materials"
        )
        self.scene.setCurrentIndex(0)
        self.analysis.reopen.setEnabled(False)
        self.analysis.run.setEnabled(False)
        self.exportbutton.setEnabled(False)
        self.status.setText("Updating preview…")
        self.metrics.setText("Preview pending   ·   Previous geometry remains visible")
        self.timer.start()

    def start(self, target=None, analysis=False):
        self.timer.stop()
        self.target = target
        self.mode = target.suffix[1:].lower() if target else "preview"
        if analysis:
            self.mode = "fem"
        folder = self.analysis.folder if analysis else self.folder
        self.submitted = self.parameters()
        project.save(folder / "design.json", self.submitted)
        process = QProcess(self)
        self.job = process
        process.setWorkingDirectory(str(project.ROOT))
        process.readyReadStandardOutput.connect(lambda: self.message(process))
        process.finished.connect(lambda code, status: self.finished(process, code))
        process.errorOccurred.connect(lambda error: self.failed(process, error))
        self.busy(True)
        self.status.setText(
            "Starting FEM…"
            if analysis
            else "Preparing full resolution…"
            if target
            else "Generating preview…"
        )
        process.start(
            sys.executable,
            ["-u", "-m", "bookstand.fem", str(folder)]
            if analysis
            else ["-u", "-m", "bookstand.worker", str(folder), self.mode],
        )

    def busy(self, flag):
        self.progress.setVisible(flag)
        self.cancelbutton.setVisible(flag)
        self.analysis.run.setEnabled(not flag and self.last == self.parameters())
        self.analysis.reopen.setEnabled(self.analysis.run.isEnabled())
        for w in [self.tabs, self.resetbutton, self.openbutton]:
            w.setEnabled(not (flag and self.mode != "preview"))
        self.exportbutton.setEnabled(
            not flag
            and self.last == self.parameters()
            and self.scene.currentIndex() == 0
        )

    def message(self, process):
        if process == self.job:
            lines = (
                bytes(process.readAllStandardOutput())
                .decode(errors="replace")
                .strip()
                .splitlines()
            )
            if lines:
                self.status.setText(lines[-1][:95] + "…")

    def failed(self, process, error):
        if process == self.job and error == QProcess.FailedToStart:
            self.finished(process, -1)

    def stop(self):
        self.timer.stop()
        job, self.job = self.job, None
        if job:
            job.terminate()
            if not job.waitForFinished(2000):
                job.kill()
                job.waitForFinished()
            job.deleteLater()
        self.busy(False)

    def cancel(self):
        self.stop()
        self.status.setText("Cancelled")
        if self.last != self.parameters():
            self.metrics.setText("Preview out of date   ·   Edit a value to rebuild")

    def finished(self, process, code):
        if process != self.job:
            return
        self.job = None
        process.deleteLater()
        try:
            if code:
                raise RuntimeError(
                    bytes(process.readAllStandardError()).decode(errors="replace")[
                        -1800:
                    ]
                    or process.errorString()
                )
            if self.mode == "fem":
                self.analysis.completed()
                self.status.setText(
                    "FEM complete    ·    Select a support case above the viewport"
                )
                return
            info = json.loads((self.folder / "info.json").read_text())
            if self.target:
                src = self.folder / ("model." + self.mode)
                with tempfile.NamedTemporaryFile(
                    dir=self.target.parent, delete=False
                ) as tmp:
                    with src.open("rb") as stream:
                        shutil.copyfileobj(stream, tmp)
                Path(tmp.name).replace(self.target)
                a, b = info["spans"]
                self.status.setText(
                    f"Exported {self.target.name}    ·    {info['grams']:.2f} g    ·    Roofs {a:.2f} / {b:.2f} mm"
                )
                if max(a, b) > 8:
                    QMessageBox.warning(
                        self,
                        "Check bridges",
                        "Saved, but the model exceeds the 8 mm roof limit. Check slicing before printing.",
                    )
            else:
                with np.load(self.folder / "mesh.npz") as data:
                    self.view.parts = [
                        pv.PolyData.from_regular_faces(data[v], data[f])
                        for v, f in [("v", "f"), ("a", "t")]
                    ]
                self.view.model = profile(self.submitted)
                first = self.last is None
                self.last = self.submitted
                self.info = info
                if self.scene.currentIndex() == 0:
                    self.draw(reset=first)
                self.status.setText(
                    "Ready    ·    Drag to orbit   /   Shift + drag to pan   /   Scroll to zoom"
                )
        except Exception as error:
            self.status.setText(
                "Export failed"
                if self.target
                else "Update failed   ·   Try a different parameter combination"
            )
            self.status.setToolTip(str(error))
            print(error, file=sys.stderr)
            if self.mode == "fem":
                self.status.setText("FEM failed   ·   Open the run folder for logs")
                QMessageBox.warning(self, "FEM failed", str(error))
            elif self.target:
                QMessageBox.warning(self, "Export failed", str(error))
        finally:
            self.busy(False)

    def peak(self):
        key = "mm" if self.units.currentIndex() else "MPa"
        self.view.select_point(int(self.view.reference[key].argmax()))

    def orient(self, *_):
        self.view.orient(self.camera.currentText())

    def show_book(self):
        self.view.book = self.book.isChecked()
        if self.view.parts:
            self.draw()
            self.view.fit()

    def draw(self, *_, reset=False):
        self.view.edges = self.wire.isChecked()
        mesh = self.view.reference
        unit = "mm" if self.units.currentIndex() else "MPa"
        self.legend.setVisible(mesh is None and self.view.book)
        if mesh is None:
            if not self.view.parts:
                return
            self.legend.setText(caption(self.view.model))
            if self.last == self.parameters():
                size = " × ".join(f"{x:.1f}" for x in self.info["size"])
                self.metrics.setText(
                    f"Preview    /    {self.info['grams']:.1f} g PLA     ·     {size} mm     ·     {self.info['faces']:,} faces"
                )
            else:
                self.metrics.setText("Preview out of date")
        else:
            self.metrics.setText(
                f"{'Current FEM' if self.scene.currentData() in self.analysis.results else 'Reference'}    /    Peak {mesh[unit].max():.3f} {unit}     ·     {mesh.n_cells:,} faces"
            )
        self.probe.setText("Right-click a point to inspect")
        self.view.draw(reset, unit, self.warp.value())

    def change_scene(self):
        path = self.scene.currentData()
        try:
            self.view.reference = field(path) if path else None
        except Exception as error:
            self.scene.setCurrentIndex(0)
            QMessageBox.warning(self, "Cannot read field", str(error))
            return
        self.inspect.setVisible(bool(path))
        self.book.setVisible(not path)
        self.warp.blockSignals(True)
        self.warp.setValue(0)
        self.warp.setVisible(bool(path) and "U" in self.view.reference.array_names)
        self.warp.blockSignals(False)
        self.units.blockSignals(True)
        if not path or "mm" not in self.view.reference.array_names:
            self.units.setCurrentIndex(0)
        self.units.setVisible(bool(path))
        self.units.setEnabled(bool(path) and "mm" in self.view.reference.array_names)
        self.units.blockSignals(False)
        self.exportbutton.setEnabled(
            not path and self.last == self.parameters() and not self.job
        )
        if path and self.camera.currentText() == "Logo":
            self.camera.setCurrentIndex(0)
        self.draw(reset=True)

    def open_field(self):
        name, _ = QFileDialog.getOpenFileName(
            self, "Open FEM boundary", "", "Stress mesh (*.ply)"
        )
        if name:
            self.scene.addItem(Path(name).name, Path(name))
            self.scene.setCurrentIndex(self.scene.count() - 1)

    def open_project(self):
        name, _ = QFileDialog.getOpenFileName(
            self, "Open design", "", "BookStand (*.json)"
        )
        if name:
            try:
                self.apply(project.load(name))
            except Exception as error:
                QMessageBox.warning(self, "Invalid project", str(error))

    def save_project(self):
        name, _ = QFileDialog.getSaveFileName(
            self, "Save design", "Design.json", "BookStand (*.json)"
        )
        if name:
            try:
                project.save(name, self.parameters())
            except OSError as error:
                QMessageBox.warning(self, "Save failed", str(error))

    def export(self):
        name, fmt = QFileDialog.getSaveFileName(
            self,
            "Export full resolution",
            "Falesiana",
            "Two materials (*.3mf);;Single solid (*.stl)",
        )
        if name:
            path = Path(name)
            if path.suffix.lower() not in (".stl", ".3mf"):
                path = Path(name + (".3mf" if "3mf" in fmt else ".stl"))
                if (
                    path.exists()
                    and QMessageBox.question(self, "Overwrite?", str(path))
                    != QMessageBox.Yes
                ):
                    return
            self.start(path)

    def closeEvent(self, event):
        self.stop()
        self.view.close()
        self.temp.cleanup()
        super().closeEvent(event)
