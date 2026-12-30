"""FEM controls and result inspection, separate from the design parameters."""

import json
from pathlib import Path
import tempfile
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFileDialog,
    QMessageBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from . import project


class Analysis(QWidget):
    def __init__(self, studio):
        super().__init__()
        self.studio = studio
        self.results = {}
        self.folder = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 10, 2, 2)
        form = QFormLayout()
        layout.addLayout(form)
        self.support = QComboBox()
        for name, value in [
            ("Both cases", "both"),
            ("Both feet grip", "grip"),
            ("Rear slides", "slide"),
        ]:
            self.support.addItem(name, value)
        form.addRow("Support", self.support)

        def number(label, lo, hi, value, step, unit):
            field = QDoubleSpinBox()
            field.setRange(lo, hi)
            field.setDecimals(0 if step >= 1 else 2)
            field.setSingleStep(step)
            field.setSuffix(unit)
            field.setValue(value)
            field.setKeyboardTracking(False)
            form.addRow(label, field)
            return field

        self.mass = number("Book mass", 0.1, 10, 1, 0.1, " kg")
        self.modulus = number("Young’s modulus", 100, 30000, 2500, 100, " MPa")
        self.poisson = number("Poisson ratio", 0, 0.45, 0.35, 0.01, "")
        self.size = number("Mesh size", 1.8, 5, 3.2, 0.1, " mm")
        self.layers = QComboBox()
        self.layers.addItems(["1 · Quick", "2 · Refined"])
        form.addRow("Solid layers", self.layers)
        self.run = QPushButton("Run FEM")
        self.run.setObjectName("primary")
        self.run.setEnabled(False)
        layout.addWidget(self.run)
        self.notes = QLabel(
            "Linear elastic solid  ·  C3D15\nSame material for body and inlay."
        )
        self.notes.setWordWrap(True)
        layout.addWidget(self.notes)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        layout.addStretch()
        links = QHBoxLayout()
        self.reopen = QPushButton("Load run…")
        self.reopen.clicked.connect(self.choose_run)
        links.addWidget(self.reopen)
        self.files = QPushButton("Run folder")
        self.files.setEnabled(False)
        self.files.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder)))
        )
        links.addWidget(self.files)
        layout.addLayout(links)
        self.run.clicked.connect(self.start)
        for w in [self.support, self.layers]:
            w.currentIndexChanged.connect(self.invalidate)
        for w in [self.mass, self.size, self.modulus, self.poisson]:
            w.valueChanged.connect(self.invalidate)

    def invalidate(self):
        if self.results:
            scene = self.studio.scene
            if scene.currentData() in self.results:
                scene.setCurrentIndex(0)
            for path in self.results:
                for i in range(scene.count() - 1, 0, -1):
                    if scene.itemData(i) == path:
                        scene.removeItem(i)
            self.results.clear()
        self.summary.clear()

    def start(self):
        self.invalidate()
        self.studio.scene.setCurrentIndex(0)
        settings = dict(
            kg=self.mass.value(),
            h=self.size.value(),
            layers=self.layers.currentIndex() + 1,
            E=self.modulus.value(),
            nu=self.poisson.value(),
            case=self.support.currentData(),
        )
        root = project.ROOT / "runs"
        root.mkdir(exist_ok=True)
        self.folder = Path(tempfile.mkdtemp(prefix="fem-", dir=root))
        (self.folder / "settings.json").write_text(json.dumps(settings, indent=2))
        self.files.setEnabled(True)
        self.studio.start(analysis=True)

    def choose_run(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select FEM report",
            str(project.ROOT / "runs"),
            "FEM report (report.json)",
        )
        if path:
            try:
                self.restore(Path(path).parent)
            except Exception as e:
                QMessageBox.warning(self, "Cannot open run", str(e))

    def restore(self, folder):
        if project.load(folder / "design.json") != self.studio.parameters():
            raise ValueError(
                "This result is for a different design. Open its design.json first."
            )
        report = json.loads((folder / "report.json").read_text())
        s = report["settings"]
        cases = report["cases"]
        if (
            not cases
            or not set(cases) <= {"grip", "slide"}
            or not all((folder / (name + ".ply")).is_file() for name in cases)
        ):
            raise ValueError("Missing or invalid case files")
        self.invalidate()
        self.support.setCurrentIndex(self.support.findData(s["case"]))
        self.layers.setCurrentIndex(s["layers"] - 1)
        for w, k in [
            (self.mass, "kg"),
            (self.modulus, "E"),
            (self.poisson, "nu"),
            (self.size, "h"),
        ]:
            w.setValue(s[k])
        self.folder = folder
        self.files.setEnabled(True)
        self.completed()
        self.studio.status.setText("Loaded matching FEM run    ·    " + folder.name)

    def completed(self):
        report = json.loads((self.folder / "report.json").read_text())
        scene = self.studio.scene
        index = scene.count()
        lines = [f"{report['wedges']:,} wedges  ·  {report['nodes']:,} nodes"]
        for name, stats in report["cases"].items():
            path = self.folder / (name + ".ply")
            self.results[path] = stats
            label = "Grip" if name == "grip" else "Slide"
            scene.addItem("Current FEM   /   " + label, path)
            front, rear = stats["reactions_N"]
            lines.append(
                f"<b>{label}</b>  ·  {stats['peak_MPa']:.3f} MPa  ·  {stats['peak_mm']:.3f} mm<br>"
                f"P99 {stats['p99_MPa']:.3f} MPa<br>Feet ↑ {front[1]:.2f} / {rear[1]:.2f} N"
            )
        self.summary.setText("<br><br>".join(lines))
        scene.setCurrentIndex(index)
