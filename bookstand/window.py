"""Desktop editor. UI and VTK live on the main thread, geometry in a QProcess."""

from dataclasses import asdict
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
    QCheckBox,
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
from .book import caption, illustration
from .contact import rest, tips
from .graph import Graph
from .help import InfoButton, info
from .picture import Picture
from .profile import profile, sampled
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
        self.renderbutton = button("Render", self.render_view)
        self.renderbutton.setToolTip(
            info(
                "Render",
                "Makes a photorealistic picture of the current view, with the book if it is shown. "
                "It can take from seconds to several minutes, depending on the computer.",
            )
        )
        self.renderbutton.setEnabled(False)
        self.exportbutton = button("Export print…", self.export)
        self.exportbutton.setObjectName("primary")
        self.exportbutton.setEnabled(False)
        row(
            layout,
            title,
            None,
            self.openbutton,
            self.savebutton,
            self.renderbutton,
            self.exportbutton,
        )
        body = QHBoxLayout()
        layout.addLayout(body, 1)
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setFixedWidth(318)
        body.addWidget(panel)
        left = QVBoxLayout(panel)
        left.setContentsMargins(15, 15, 15, 15)
        self.heading = QLabel("Light stand")
        self.heading.setObjectName("heading")
        left.addWidget(self.heading)
        self.count = QLabel()
        left.addWidget(self.count)
        self.tabs = QTabWidget()
        left.addWidget(self.tabs, 1)
        self.inputs = {}
        groups = {}
        self.labels = {}
        self.about = {}
        self.ranges = {}
        for group, key, name, d, lo, hi, step, unit, text in project.CONTROLS:
            if group not in groups:
                page = QWidget()
                self.tabs.addTab(page, group)
                groups[group] = QVBoxLayout(page)
                groups[group].setContentsMargins(2, 9, 2, 3)
                groups[group].setSpacing(3)
            box = groups[group]
            label = QLabel(name)
            label.setToolTip(info(name, text))
            if type(d) is list:
                self.graph = Graph()
                self.graph.edited.connect(self.redraw_curve)
                self.graphbutton = QPushButton(name, checkable=True)
                self.graphbutton.toggled.connect(self.graph.setVisible)
                self.graphbutton.setToolTip(info(name, text))
                row(box, self.graphbutton, InfoButton(name, text), None)
                continue
            if type(d) is bool:
                check = QCheckBox()
                check.setObjectName(key)
                check.setAccessibleName(name)
                check.setToolTip(info(name, text))
                check.setChecked(d)
                check.toggled.connect(self.switched)
                self.inputs[key] = check
                self.labels[key] = [label]
                row(box, label, InfoButton(name, text), None, check)
                continue
            if type(d) is str:
                choice = QComboBox()
                for value, title in lo.items():
                    choice.addItem(title, value)
                choice.setObjectName(key)
                choice.setAccessibleName(name)
                choice.setToolTip(info(name, text))
                choice.setCurrentIndex(choice.findData(d))
                choice.currentIndexChanged.connect(self.repattern)
                self.inputs[key] = choice
                self.labels[key] = [label]
                self.about[key] = InfoButton(name, text)
                row(box, label, self.about[key], None, choice)
                continue
            hi = project.maximum(project.DEFAULT, hi)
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
            for w in (spin, slider):
                w.setToolTip(info(name, text))
            self.labels[key] = [label, slider]
            self.about[key] = InfoButton(name, text)
            self.ranges[key] = slider
            row(box, label, self.about[key], None, spin)
            box.addWidget(slider)
        for group in groups.values():
            group.addStretch()
        self.analysis = Analysis(self)
        self.tabs.addTab(self.analysis, "FEM")
        self.resetbutton = button("Light stand", lambda: self.apply(project.DEFAULT))
        self.resetbutton.setToolTip("Restore the default design")
        self.oldbutton = button("Experiment 18", lambda: self.apply(project.REFERENCE))
        self.oldbutton.setToolTip("Restore the earlier, taller and heavier design")
        row(left, self.resetbutton, self.oldbutton)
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
        self.through = button("See-through", self.show_book)
        self.through.setCheckable(True)
        self.through.setToolTip("Look through the book at the areas it loads")
        self.through.hide()
        row(
            right,
            self.scene,
            self.units,
            button("PLY…", self.open_field),
            None,
            self.camera,
            self.book,
            self.through,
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
        self.graph.pointed.connect(self.view.mark)
        right.addWidget(self.graph)
        self.graph.hide()
        self.legend = QLabel()
        self.legend.setWordWrap(True)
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
        self.pattern = project.DEFAULT["pattern"]
        self.passes = project.DEFAULT["lloyd"]
        self.repattern()
        self.switched()

    def parameters(self):
        p = {}
        for key, w in self.inputs.items():
            if isinstance(w, QCheckBox):
                p[key] = w.isChecked()
            elif isinstance(w, QComboBox):
                p[key] = w.currentData()
            else:
                p[key] = w.value()
        p["curve"] = self.graph.values if p["ramp"] == "custom" else []
        return p

    def limit(self):
        """Update the maxima that depend on other controls."""
        p = self.parameters()
        for _, key, _, _, lo, hi, step, *_ in project.CONTROLS:
            if callable(hi):
                slider, top = self.ranges[key], hi(p)
                slider.blockSignals(True)
                slider.setRange(0, int((top - lo) / step))
                slider.setValue(round((self.inputs[key].value() - lo) / step))
                slider.blockSignals(False)
                self.inputs[key].setMaximum(top)

    def switched(self):
        """Disable the controls of a part that is off."""
        p = self.parameters()
        for on, keys in [
            (p["front"], ["lip", "logo"]),
            (project.has_logo(p), ["stroke", "depth"]),
            (p["open_shelf"], ["shelf_size"]),
            (p["rib"] > 0, ["rib_length"]),
            (p["open_shelf"] or p["open_crown"], ["zones"]),
        ]:
            for key in keys:
                for w in [self.inputs[key], *self.labels[key]]:
                    w.setEnabled(on)
        item = self.camera.model().item(self.camera.findText("Logo"))
        item.setEnabled(project.has_logo(p))
        if not item.isEnabled() and self.camera.currentText() == "Logo":
            self.camera.setCurrentIndex(0)
        if not self.applying:
            self.changed()

    def repattern(self):
        """Show the controls of the chosen pattern only."""
        pattern = self.inputs["pattern"].currentData()
        used = project.PATTERN_KEYS[pattern]
        for key in set().union(*project.PATTERN_KEYS.values()):
            for w in [self.inputs[key], self.about[key], *self.labels[key]]:
                w.setVisible(key in used)
        if not self.applying:
            # Lloyd passes would turn irregular points into an even layout, so
            # they start at 0. The grid gets its own number back.
            lloyd = self.inputs["lloyd"]
            before, self.pattern = self.pattern, pattern
            self.applying = True
            if before == "grid" != pattern:
                self.passes = lloyd.value()
                lloyd.setValue(0)
            elif pattern == "grid" != before:
                lloyd.setValue(self.passes)
            self.applying = False
            self.changed()

    def redraw_curve(self):
        """Use the curve drawn in the graph."""
        ramp = self.inputs["ramp"]
        if ramp.currentData() == "custom":
            self.changed()
        else:
            ramp.setCurrentIndex(ramp.findData("custom"))

    def apply(self, p):
        self.applying = True
        self.graph.values = p["curve"] or self.graph.values
        # Controls come in order, so limits are up to date before they are used.
        for key in self.inputs:
            w = self.inputs[key]
            if isinstance(w, QCheckBox):
                w.setChecked(p[key])
            elif isinstance(w, QComboBox):
                w.setCurrentIndex(w.findData(p[key]))
            else:
                w.setValue(p[key])
        self.pattern = p["pattern"]
        self.passes = project.DEFAULT["lloyd"]
        self.applying = False
        self.changed()

    def adjust(self, slider, value):
        slider.blockSignals(True)
        slider.setValue(value)
        slider.blockSignals(False)
        if slider is self.ranges.get("height"):
            self.limit()
        if not self.applying:
            self.changed()

    def changed(self):
        self.analysis.invalidate()
        if self.job:
            self.stop()
        if not self.graph.values and self.inputs["ramp"].currentData() == "custom":
            # The first custom curve starts from the profile used until now.
            self.graph.values = sampled(self.graph.p)
        p = self.parameters()
        self.graph.show_design(p)
        self.heading.setText(
            "Light stand"
            if p == project.DEFAULT
            else "18   /   Equal spacing"
            if p == project.REFERENCE
            else "Custom variation"
        )
        count = project.openings(p)
        self.count.setText(
            (f"{count} openings" if count else "Placing openings…")
            + f"    ·    {self.materials(p)}"
        )
        self.scene.setCurrentIndex(0)
        self.analysis.reopen.setEnabled(False)
        self.analysis.run.setEnabled(False)
        self.exportbutton.setEnabled(False)
        self.renderbutton.setEnabled(False)
        self.status.setText("Updating preview…")
        self.metrics.setText("Preview pending   ·   Previous geometry remains visible")
        self.timer.start()

    def materials(self, p):
        text = "2 materials" if project.has_logo(p) else "1 material"
        return text + "    ·    long roofs" * project.long_roofs(p)

    def start(self, target=None, analysis=False, view=None):
        self.timer.stop()
        self.target = target
        self.mode = target.suffix[1:].lower() if target else "preview"
        if analysis:
            self.mode = "fem"
        if view:
            self.mode = "render"
            (self.folder / "view.json").write_text(json.dumps(view))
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
            if target or view
            else "Generating preview…"
        )
        process.start(
            sys.executable,
            ["-u", "-m", "bookstand.fem", str(folder)]
            if analysis
            else ["-u", "-m", "bookstand.render", str(folder)]
            if view
            else ["-u", "-m", "bookstand.worker", str(folder), self.mode],
        )

    def busy(self, flag):
        self.progress.setVisible(flag)
        self.cancelbutton.setVisible(flag)
        # First, because the FEM buttons report as disabled while their tab is.
        for w in [
            self.tabs,
            self.graph,
            self.resetbutton,
            self.oldbutton,
            self.openbutton,
        ]:
            w.setEnabled(not (flag and self.mode != "preview"))
        self.analysis.run.setEnabled(not flag and self.last == self.parameters())
        self.analysis.reopen.setEnabled(self.analysis.run.isEnabled())
        for w in [self.exportbutton, self.renderbutton]:
            w.setEnabled(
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
            if self.mode == "render":
                Picture(self, self.folder / "render.png").show()
                self.status.setText("Render complete")
                return
            report = json.loads((self.folder / "info.json").read_text())
            if self.target:
                src = self.folder / ("model." + self.mode)
                with tempfile.NamedTemporaryFile(
                    dir=self.target.parent, delete=False
                ) as tmp:
                    with src.open("rb") as stream:
                        shutil.copyfileobj(stream, tmp)
                Path(tmp.name).replace(self.target)
                a, b = report["spans"]
                self.status.setText(
                    f"Exported {self.target.name}    ·    {report['grams']:.2f} g    ·    Roofs {a:.2f} / {b:.2f} mm"
                )
                if max(a, b) > 8:
                    QMessageBox.warning(
                        self,
                        "Check bridges",
                        "Saved, but the model exceeds the 8 mm roof limit. Check slicing before printing, or lower the crown drop if it is above 3/8 of the width."
                        + " Full circles this large need supports or may sag. Ellipses avoid it."
                        * project.long_roofs(self.submitted),
                    )
            else:
                with np.load(self.folder / "mesh.npz") as data:
                    self.view.parts = [
                        pv.PolyData.from_regular_faces(data[v], data[f])
                        for v, f in [("v", "f"), ("a", "t")]
                        if v in data
                    ]
                self.view.model = profile(self.submitted)
                first = self.last is None
                self.last = self.submitted
                self.info = report
                asked = project.openings(self.last)
                made = report["openings"]
                self.count.setText(
                    (
                        f"{made} of {asked} openings fit"
                        if asked and made < asked
                        else f"{made} openings"
                    )
                    + f"    ·    {self.materials(self.last)}"
                )
                if self.scene.currentIndex() == 0:
                    self.draw(reset=first)
                    # Keep the chosen direction, but follow a large change of size.
                    size = np.array(report["size"])
                    if first:
                        self.framed = size
                    elif np.abs(size / self.framed - 1).max() > 0.12:
                        self.framed = size
                        if self.camera.currentText() != "Logo":
                            self.view.fit()
                self.status.setText(
                    "Ready    ·    Drag to rotate   /   "
                    f"{'Cmd' if sys.platform == 'darwin' else 'Ctrl'} + drag to pan   /   "
                    "Scroll to zoom   /   Double-click to center"
                )
        except Exception as error:
            self.status.setText(
                "Render failed"
                if self.mode == "render"
                else "Export failed"
                if self.target
                else "Update failed   ·   Try a different parameter combination"
            )
            self.status.setToolTip(str(error))
            print(error, file=sys.stderr)
            if self.mode == "fem":
                self.status.setText("FEM failed   ·   Open the run folder for logs")
                QMessageBox.warning(self, "FEM failed", str(error))
            elif self.mode == "render":
                QMessageBox.warning(self, "Render failed", str(error))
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
        self.view.clear_book = self.through.isChecked()
        self.show_through()
        if self.view.parts:
            self.draw()
            self.view.fit()

    def show_through(self):
        """The illustration of the generic load is always see-through."""
        self.through.setVisible(
            self.book.isChecked()
            and self.scene.currentIndex() == 0
            and self.analysis.book() is not None
        )

    def show_load(self):
        """Update the displayed book after a change in the FEM tab."""
        if self.scene.currentIndex() == 0:
            if self.book.isChecked():
                self.show_book()
            else:
                self.show_through()

    def draw(self, *_, reset=False):
        self.view.edges = self.wire.isChecked()
        mesh = self.view.reference
        unit = "mm" if self.units.currentIndex() else "MPa"
        self.legend.setVisible(mesh is None and self.view.book)
        if mesh is None:
            if not self.view.parts:
                return
            self.view.load = self.analysis.book()
            text = caption(self.view.model, self.view.load, self.analysis.mass.value())
            if self.view.load:
                try:
                    rest(self.view.model, self.view.load)
                    if tips(self.view.model, self.view.load):
                        text = "Tips forward, use more tilt    /    " + text
                    if self.view.clear_book:
                        text = "Orange    /    " + text
                except ValueError as error:
                    text = str(error)
            self.legend.setText(text)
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
        if self.graph.at >= 0:
            self.view.mark(self.graph.at)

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
        self.show_through()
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
        for w in [self.exportbutton, self.renderbutton]:
            w.setEnabled(not path and self.last == self.parameters() and not self.job)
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

    def render_view(self):
        view = self.view
        camera = view.camera
        shown = (view.load or illustration(view.model)) if view.book else None
        self.start(
            view=dict(
                position=camera.position,
                target=camera.focal_point,
                up=camera.up,
                height=2 * camera.parallel_scale,
                aspect=view.interactor.width() / view.interactor.height(),
                book=asdict(shown) if shown else None,
            )
        )

    def export(self):
        name, fmt = QFileDialog.getSaveFileName(
            self,
            "Export full resolution",
            "Falesiana",
            ("Two materials" if project.has_logo(self.parameters()) else "One material")
            + " (*.3mf);;Single solid (*.stl)",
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
