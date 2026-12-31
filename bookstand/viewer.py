"""VTK scene and archived scalar data. Model coordinates are in sideways print space."""

import numpy as np
from plyfile import PlyData
import pyvista as pv
from pyvistaqt import QtInteractor
from PySide6.QtCore import Signal
from vtkmodules.vtkRenderingCore import vtkCellPicker
from . import book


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

    def pick_node(self, obj, event):
        if self.reference is None:
            return
        x, y = obj.GetEventPosition()
        picker = vtkCellPicker()
        picker.SetTolerance(0.0005)
        if picker.Pick(x, y, 0, self.renderer) and picker.GetPointId() >= 0:
            self.select_point(picker.GetPointId())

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
