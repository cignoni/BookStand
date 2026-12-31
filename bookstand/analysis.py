"""FEM controls and result inspection, separate from the design parameters."""

from dataclasses import asdict
import json
from html import escape
from pathlib import Path
import tempfile
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QFileDialog,
    QMessageBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from . import project
from .contact import LIMITS, MASS, Book, catalogue, rest
from .help import labelled
from .profile import profile


HELP = {
    "Support": "How the feet touch the table. With grip neither foot moves. With slide the rear foot moves freely backwards, as on a slippery table, and the stand bends more.",
    "Book": "What the stand carries. The generic load presses on fixed areas, as in the earlier experiments. A real book presses where it touches the stand, with its weight at its centre. Editing a size or the mass of an example makes it a custom book. Press Book above the view to see it.",
    "Book width": "Left to right size of the closed book. A book wider than the stand sticks out equally on both sides.",
    "Book height": "Size from the shelf to the top of the book.",
    "Book thickness": "Size from the front to the back cover. It decides how far from the back the weight rests on the shelf.",
    "Book mass": "Weight of the book on the stand. Stress and movement grow in proportion.",
    "Young’s modulus": "Stiffness of the printed plastic. PLA is around 2500 MPa. A lower value makes the stand bend more.",
    "Poisson ratio": "How much the plastic narrows when stretched. 0.35 is usual for PLA, and small changes matter little.",
    "Mesh size": "Size of the pieces the stand is divided into for the calculation. Smaller is more accurate and slower.",
    "Solid layers": "Layers of pieces through the thickness of the panels. Use 1 to compare designs quickly and 2 to check the final one.",
}


class Analysis(QWidget):
    def __init__(self, studio):
        super().__init__()
        self.studio = studio
        self.results = {}
        self.folder = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(2, 10, 2, 2)
        # Results and book sizes need more height than a small window has.
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer.addWidget(scroll)
        self.page = page = QWidget()
        scroll.setWidget(page)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        form = QFormLayout()
        layout.addLayout(form)
        self.support = QComboBox()
        for name, value in [
            ("Both cases", "both"),
            ("Both feet grip", "grip"),
            ("Rear slides", "slide"),
        ]:
            self.support.addItem(name, value)
        form.addRow(*labelled("Support", self.support, HELP["Support"]))

        def number(label, lo, hi, value, step, unit):
            field = QDoubleSpinBox()
            field.setRange(lo, hi)
            field.setDecimals(0 if step >= 1 else 2)
            field.setSingleStep(step)
            field.setSuffix(unit)
            field.setValue(value)
            field.setKeyboardTracking(False)
            form.addRow(*labelled(label, field, HELP[label]))
            return field

        self.books = QComboBox()
        # Long titles are cut in the field and shown in full in its list.
        self.books.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.books.setMinimumContentsLength(8)
        self.books.addItem("Generic load", None)
        for example, kg in catalogue():
            self.books.addItem(example.name, (example, kg))
        self.books.addItem("Custom book", None)
        form.addRow(*labelled("Book", self.books, HELP["Book"]))
        self.sizes = {}
        for key, value in [("width", 170), ("height", 240), ("thickness", 30)]:
            self.sizes[key] = number("Book " + key, *LIMITS[key], value, 1, " mm")
            form.setRowVisible(self.sizes[key], False)
        self.form = form
        self.mass = number("Book mass", *MASS, 1, 0.1, " kg")
        self.mass.setDecimals(3)
        self.modulus = number("Young’s modulus", 100, 30000, 2500, 100, " MPa")
        self.poisson = number("Poisson ratio", 0, 0.45, 0.35, 0.01, "")
        self.size = number("Mesh size", 1.8, 5, 3.2, 0.1, " mm")
        self.layers = QComboBox()
        self.layers.addItems(["1 · Quick", "2 · Refined"])
        form.addRow(*labelled("Solid layers", self.layers, HELP["Solid layers"]))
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
        outer.addLayout(links)
        self.run.clicked.connect(self.start)
        for w in [self.support, self.layers]:
            w.currentIndexChanged.connect(self.invalidate)
        for w in [self.size, self.modulus, self.poisson]:
            w.valueChanged.connect(self.invalidate)
        self.books.currentIndexChanged.connect(self.choose_book)
        for w in [self.mass, *self.sizes.values()]:
            w.valueChanged.connect(self.edit_book)

    def book(self):
        """The book on the stand, or None for the generic load."""
        index = self.books.currentIndex()
        if index == 0:
            return None
        if self.books.currentData():
            return self.books.currentData()[0]
        return Book(**{key: w.value() for key, w in self.sizes.items()})

    def set_book(self, book, kg):
        """Show a book and its mass without treating them as edits."""
        fields = [self.books, self.mass, *self.sizes.values()]
        for w in fields:
            w.blockSignals(True)
        index = 0
        if book:
            index = self.books.count() - 1
            for i in range(1, index):
                if self.books.itemData(i) == (book, kg):
                    index = i
            for key, w in self.sizes.items():
                w.setValue(getattr(book, key))
        self.books.setCurrentIndex(index)
        self.mass.setValue(kg)
        for w in fields:
            w.blockSignals(False)
        for w in self.sizes.values():
            self.form.setRowVisible(w, bool(book))
        self.invalidate()
        self.studio.show_load()

    def choose_book(self):
        if self.books.currentIndex() == 0:
            self.set_book(None, 1)
        elif self.books.currentData():
            self.set_book(*self.books.currentData())
        else:
            self.set_book(self.book(), self.mass.value())

    def edit_book(self):
        """An example whose numbers change is no longer that book."""
        if self.books.currentIndex():
            book = Book(**{key: w.value() for key, w in self.sizes.items()})
            self.set_book(book, self.mass.value())
        else:
            self.invalidate()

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
        book = self.book()
        if book:
            try:
                rest(profile(self.studio.parameters()), book)
            except ValueError as error:
                QMessageBox.warning(self, "The book does not fit", str(error))
                return
        settings = dict(
            book=asdict(book) if book else None,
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
        self.set_book(Book(**s["book"]) if s.get("book") else None, s["kg"])
        for w, k in [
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
        book = report["settings"].get("book")
        if book:
            lines[0] = (
                f"{escape(book['name'])}  ·  {report['settings']['kg']:g} kg<br>{lines[0]}"
            )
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
            if rear[1] <= 0:
                lines.append(
                    "<b>The rear foot lifts.</b> The stand would tip forward under this "
                    f"book. Use more tilt{'' if book else ' or height'}."
                )
        self.summary.setText("<br><br>".join(lines))
        scene.setCurrentIndex(index)
