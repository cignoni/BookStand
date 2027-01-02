"""VTK scene and archived scalar data. Model coordinates are in sideways print space."""

import numpy as np
from plyfile import PlyData
import pyvista as pv
from pyvistaqt import QtInteractor
from PySide6.QtCore import Qt, Signal
from vtkmodules.vtkRenderingCore import vtkCellPicker
from . import arcball, book
from .profile import sculpt

# The MeshLab mapping. On macOS Qt reports the Command key as Control.
GESTURES = {
    (Qt.LeftButton, Qt.NoModifier): arcball.rotate,
    (Qt.MiddleButton, Qt.AltModifier): arcball.rotate,
    (Qt.LeftButton, Qt.ControlModifier): arcball.pan,
    (Qt.MiddleButton, Qt.NoModifier): arcball.pan,
    (Qt.LeftButton, Qt.ShiftModifier): arcball.zoom,
}


def field(path):
    ply = PlyData.read(path)
    vs = ply["vertex"].data
    scalar = next(
        (k for k in ("von_mises_MPa", "quality") if k in vs.dtype.names), None
    )
    if scalar is None:
        raise ValueError("Expected a vertex field named von_mises_MPa or quality")
    xyz = np.column_stack([vs[k] for k in "xyz"])
    faces = np.stack(ply["face"]["vertex_indices"])
    if (
        faces.ndim != 2
        or faces.shape[1] != 3
        or faces.min() < 0
        or faces.max() >= len(vs)
    ):
        raise ValueError("Expected a triangulated stress mesh")
    data = pv.PolyData.from_regular_faces(xyz, faces)
    data["MPa"] = vs[scalar]
    if "displacement_mm" in vs.dtype.names:
        data["mm"] = vs["displacement_mm"]
    if all(k in vs.dtype.names for k in ("ux", "uy", "uz")):
        data["U"] = np.column_stack([vs[k] for k in ("ux", "uy", "uz")])
    return data


class Viewer(QtInteractor):
    probed = Signal(str)

    def __init__(self, parent):
        super().__init__(parent, auto_update=False)
        self.set_background("#dce5eb", top="#f7f9fa")
        self.enable_parallel_projection()
        self.show_axes()
        self.parts = []
        self.model = None
        self.book = False
        self.load = None
        self.clear_book = False
        self.reference = None
        self.edges = False
        self.direction = "Upright"
        self.iren.add_observer("RightButtonPressEvent", self.pick_node)
        self.selected = None
        self.dragging = False
        self.held = None

    def pick(self, x, y):
        picker = vtkCellPicker()
        picker.SetTolerance(0.0005)
        return picker if picker.Pick(x, y, 0, self.renderer) else None

    def pick_node(self, obj, event):
        if self.reference is None:
            return
        picker = self.pick(*obj.GetEventPosition())
        if picker and picker.GetPointId() >= 0:
            self.select_point(picker.GetPointId())

    def pointer(self, event):
        """Position from the center of the view, in view heights with y up."""
        at = event.position()
        x, y = at.x() - self.width() / 2, self.height() / 2 - at.y()
        return x / self.height(), y / self.height()

    def look(self):
        camera = self.camera
        focus = np.array(camera.focal_point)
        axes = arcball.axes(np.array(camera.position) - focus, camera.up)
        return arcball.View(focus, axes, 2 * camera.parallel_scale)

    def look_from(self, view):
        focus, axes, height = view
        distance = self.camera.distance
        self.camera_position = [focus + distance * axes[:, 2], focus, axes[:, 1]]
        self.camera.parallel_scale = height / 2
        self.reset_camera_clipping_range()
        self.render()

    def mousePressEvent(self, event):
        # The right button keeps the VTK behaviour: probe a node, drag to zoom.
        if event.button() == Qt.RightButton:
            super().mousePressEvent(event)
        else:
            self.dragging, self.held = True, None
            self.mouseMoveEvent(event)

    def mouseMoveEvent(self, event):
        if not self.dragging:
            super().mouseMoveEvent(event)
            return
        gesture = GESTURES.get((event.buttons(), event.modifiers()))
        point = self.pointer(event)
        if self.held is None or self.held[0] != gesture:
            # A key pressed during a drag starts the new gesture from here.
            self.held = gesture, point, self.look()
        elif gesture:
            _, start, view = self.held
            self.look_from(gesture(view, start, point))

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.RightButton:
            super().mouseReleaseEvent(event)
        else:
            self.dragging = bool(event.buttons() & ~Qt.RightButton)
        self.held = None

    def mouseDoubleClickEvent(self, event):
        if event.button() != Qt.LeftButton:
            self.mousePressEvent(event)
            return
        x, y = self.pointer(event)
        width, height = self.render_window.GetSize()
        picker = self.pick(width / 2 + x * height, height / 2 + y * height)
        if picker:
            focus = np.array(picker.GetPickPosition())
            view = self.look()
            self.look_from(view._replace(focus=focus, height=view.height / 1.25))

    def wheelEvent(self, event):
        view, notches = self.look(), event.angleDelta().y() / 120
        self.look_from(view._replace(height=view.height * 1.2**notches))
        self.held = None
        event.accept()

    def select_point(self, i):
        self.selected = i
        self.add_points(
            self.shown.points[i : i + 1],
            name="probe",
            pickable=False,
            reset_camera=False,
            color="#00c4d6",
            point_size=13,
            render_points_as_spheres=True,
        )
        x, y, z = self.reference.points[i]
        msg = f"{x:.1f}, {y:.1f}, {z:.1f} mm   ·   {self.reference['MPa'][i]:.3f} MPa"
        if "mm" in self.reference.array_names:
            msg += f"   ·   {self.reference['mm'][i]:.3f} mm"
        self.probed.emit(msg)

    def mark(self, i):
        """Outline the section at a point of the thickness curve, or none."""
        self.remove_actor("mark", render=False)
        if i >= 0 and self.model and self.reference is None:
            model, s = self.model, self.model.knots[i]
            z = np.linspace(0, model.width, 120)
            a, at, b = model.curve(np.array([s - 0.001, s, s + 0.001]))
            normal = (b - a)[::-1] * [1, -1] / 0.002
            half = model.t(np.array([s])) / 2 + 0.3
            back = half + model.rib(np.full_like(z, s), z)
            sides = [
                sculpt(model, np.c_[at + np.outer(offset, normal), z])
                for offset in (np.full_like(z, -half[0]), back)
            ]
            loop = np.vstack([sides[0], sides[1][::-1], sides[0][:1]])
            self.add_mesh(
                pv.lines_from_points(loop),
                name="mark",
                color="#f0561d",
                line_width=4,
                lighting=False,
                pickable=False,
                reset_camera=False,
                render=False,
            )
        self.render()

    def deform(self, factor):
        if self.reference is None or "U" not in self.reference.array_names:
            return
        self.shown.points = self.reference.points + factor * self.reference["U"]
        if self.selected is not None:
            self.select_point(self.selected)
        self.reset_camera_clipping_range()
        self.render()

    def orient(self, direction):
        self.direction = direction
        self.held = None
        direction, up = {
            "Upright": [(-1, 0.35, 0.61), (0, 1, 0)],
            "Front": [(-1, 0, 0), (0, 1, 0)],
            "Side": [(0, 0, 1), (0, 1, 0)],
            "Print": [(0.65, -1, 0.6), (0, 0, 1)],
            "Logo": [(-1, 0.19, 0), (0, 1, 0)],
        }[direction]
        self.view_vector(direction, viewup=up)
        if self.direction == "Logo" and len(self.parts) == 2 and self.reference is None:
            center = np.array(self.parts[1].center)
            self.camera_position = [center + np.array(direction) * 120, center, up]
            self.camera.parallel_scale = 18
            self.reset_camera_clipping_range()
        else:
            self.camera.zoom(1.10 if self.reference is not None else 1.16)
        self.render()

    def fit(self):
        self.reset_camera()
        self.camera.zoom(1.16)
        self.render()

    def add_book(self):
        try:
            patches = book.areas(self.model, self.parts[0], self.load)
        except ValueError:
            # The book does not fit, which the legend explains.
            patches = []
        for (*_, normal), patch in zip(book.contacts(self.model, self.load), patches):
            # Lift the overlay slightly to keep it in front of the same surface.
            self.add_mesh(
                patch.translate([*(0.15 * normal), 0]),
                color="#f0561d",
                ambient=0.5,
                render=False,
            )
        solid = book.solid(self.model, self.load)
        if self.load and not self.clear_book:
            self.add_mesh(solid, color="#efe7d6", ambient=0.35, render=False)
            for page, picture in book.covers(self.model, self.load):
                look = dict(texture=picture) if picture else dict(color="#8a6f5a")
                self.add_mesh(page, lighting=False, render=False, **look)
        else:
            self.add_mesh(solid, color="#8a6f5a", opacity=0.22, render=False)
        self.add_mesh(
            solid.extract_feature_edges(60),
            color="#5b4636",
            line_width=1.5,
            render=False,
        )

    def draw(self, reset=False, unit="MPa", factor=0):
        self.selected = None
        camera = self.camera_position
        scale = self.camera.parallel_scale
        self.clear()
        self.remove_all_lights()
        self.add_light(
            pv.Light(
                position=(-0.55, 0.82, 1), light_type="camera light", intensity=0.83
            )
        )
        self.add_light(
            pv.Light(
                position=(0.7, 0.3, -0.6), light_type="camera light", intensity=0.38
            )
        )
        if self.reference is None:
            for part, color in zip(self.parts, ["#33799d", "#ffdb93"]):
                self.add_mesh(
                    part,
                    color=color,
                    smooth_shading=True,
                    lighting=True,
                    ambient=0.32,
                    specular=0.18,
                    show_edges=self.edges,
                    edge_color="#193753",
                    render=False,
                )
            if self.book:
                self.add_book()
        else:
            self.shown = self.reference.copy(deep=True)
            if factor and "U" in self.reference.array_names:
                self.shown.points = self.reference.points + factor * self.reference["U"]
            self.add_mesh(
                self.shown,
                scalars=unit,
                cmap="inferno",
                lighting=False,
                show_edges=self.edges,
                scalar_bar_args=dict(
                    title="von Mises (MPa)" if unit == "MPa" else "Displacement (mm)",
                    color="#142d40",
                    fmt="%.2f",
                    vertical=True,
                    position_x=0.84,
                    position_y=0.2,
                    height=0.6,
                    width=0.14,
                ),
                render=False,
            )
        if reset or self.direction == "Logo":
            self.orient(self.direction)
        else:
            self.camera_position = camera
            self.camera.parallel_scale = scale
            self.reset_camera_clipping_range()
            self.render()
