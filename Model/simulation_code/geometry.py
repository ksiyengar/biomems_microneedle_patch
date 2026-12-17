"""Import the master CAD and mesh its center needle in SI units."""

from dataclasses import dataclass
from pathlib import Path

import gmsh
import meshio
import numpy as np
from skfem import MeshTet


@dataclass(frozen=True)
class NeedleGeometry:
    mesh: MeshTet
    height_um: float
    base_diameter_um: float
    tip_diameter_um: float
    pitch_um: float
    cad_volume_mm3: float
    post_count: int


def _plane_faces_at_y(volume: tuple[int, int]) -> list[tuple[int, np.ndarray]]:
    planes = []
    for _, face in gmsh.model.getBoundary([volume], oriented=False):
        if gmsh.model.getType(2, face) != "Plane":
            continue
        _, y_min, _, _, y_max, _ = gmsh.model.occ.getBoundingBox(2, face)
        if y_max - y_min < 1e-6:
            center = np.array(gmsh.model.occ.getCenterOfMass(2, face))
            planes.append((face, center))
    return planes


def _mesh_arrays(element_type: int, entity: int, origin_mm: np.ndarray):
    labels, coordinates, _ = gmsh.model.mesh.getNodes()
    _, element_nodes = gmsh.model.mesh.getElementsByType(element_type, entity)
    if not len(element_nodes):
        raise RuntimeError("Gmsh did not generate the expected element type.")
    used_labels, connectivity = np.unique(element_nodes, return_inverse=True)
    order = np.argsort(labels)
    coordinates = coordinates.reshape(-1, 3)[order[np.searchsorted(labels[order], used_labels)]]
    xyz = coordinates - origin_mm
    # The STEP is Y-up. Rotate it to Z-up for the solver and viewer.
    rotated = np.column_stack((xyz[:, 0], -xyz[:, 2], xyz[:, 1]))
    nodes_per_element = gmsh.model.mesh.getElementProperties(element_type)[3]
    return rotated, connectivity.reshape(-1, nodes_per_element)


def _diameter_um(face: int) -> float:
    area_mm2 = gmsh.model.occ.getMass(2, face)
    return float(2_000 * np.sqrt(area_mm2 / np.pi))


def mesh_center_needle(step_path: Path, master_preview: Path, max_size_um: float) -> NeedleGeometry:
    """Mesh the solid post cropped at its root, with the backing represented by a clamp."""
    gmsh.initialize(["gmsh", "-nopopup"])
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.option.setString("Geometry.OCCTargetUnit", "MM")
        gmsh.model.add("center_microneedle")
        volumes = gmsh.model.occ.importShapes(str(step_path))
        gmsh.model.occ.synchronize()
        if len(volumes) != 1 or volumes[0][0] != 3:
            raise ValueError("Expected the STEP master to contain one solid volume.")
        volume = volumes[0]

        planes = _plane_faces_at_y(volume)
        levels = sorted({round(float(center[1]), 8) for _, center in planes})
        if len(levels) != 3:
            raise ValueError("Expected a Y-up master with a flat backing and coplanar post tips.")
        _, base_y, tip_y = levels
        tips = np.array([center for _, center in planes if np.isclose(center[1], tip_y)])
        if len(tips) < 2:
            raise ValueError("Expected an array of at least two post tips.")
        center_index = int(np.argmin(np.linalg.norm(tips - tips.mean(axis=0), axis=1)))
        origin_mm = tips[center_index].copy()
        origin_mm[1] = base_y
        neighbor_distances = np.linalg.norm(np.delete(tips, center_index, axis=0) - tips[center_index], axis=1)
        pitch_mm = float(neighbor_distances.min())
        height_mm = tip_y - base_y

        gmsh.option.setNumber("Mesh.MeshSizeMin", 0.015)
        gmsh.option.setNumber("Mesh.MeshSizeMax", 0.2)
        gmsh.model.mesh.generate(2)
        preview_points, preview_faces = _mesh_arrays(2, -1, origin_mm)
        meshio.write_points_cells(master_preview, preview_points * 1_000, [("triangle", preview_faces)], binary=True)
        gmsh.model.mesh.clear()

        half_width = 0.49 * pitch_mm
        x, _, z = origin_mm
        crop = gmsh.model.occ.addBox(x - half_width, base_y, z - half_width,
                                    2 * half_width, height_mm + 0.05, 2 * half_width)
        isolated, _ = gmsh.model.occ.intersect([volume], [(3, crop)])
        gmsh.model.occ.synchronize()
        if len(isolated) != 1 or len(gmsh.model.getBoundary(isolated, oriented=False)) != 3:
            raise RuntimeError("The center post did not isolate as one truncated cone.")
        post = isolated[0]
        (base_face, _), (tip_face, _) = sorted(_plane_faces_at_y(post), key=lambda plane: plane[1][1])

        # Resolve the tip independently of the coarser shaft size. All CAD and Gmsh lengths are mm.
        tip_diameter_um = _diameter_um(tip_face)
        gmsh.option.setNumber("Mesh.MeshSizeMin", min(max_size_um, tip_diameter_um / 6) * 1e-3)
        gmsh.option.setNumber("Mesh.MeshSizeMax", max_size_um * 1e-3)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 16)
        gmsh.model.mesh.generate(3)
        points_mm, tetrahedra = _mesh_arrays(4, post[1], origin_mm)
        mesh = MeshTet(np.ascontiguousarray(points_mm.T * 1e-3), np.ascontiguousarray(tetrahedra.T))
        base = mesh.facets_satisfying(lambda x: np.abs(x[2]) < 1e-10, boundaries_only=True)
        tip = mesh.facets_satisfying(lambda x: np.abs(x[2] - height_mm * 1e-3) < 1e-10, boundaries_only=True)
        wet = np.setdiff1d(mesh.boundary_facets(), np.union1d(base, tip))
        if not all(map(len, (base, tip, wet))):
            raise RuntimeError("The mesh did not resolve the base, tip and wetted side.")

        return NeedleGeometry(mesh.with_boundaries({"base": base, "tip": tip, "wet": wet}),
                              height_mm * 1_000, _diameter_um(base_face), tip_diameter_um,
                              pitch_mm * 1_000, gmsh.model.occ.getMass(*post), len(tips))
    finally:
        gmsh.finalize()
