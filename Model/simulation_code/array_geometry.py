"""Read the mold master and build shared backing and dermis for the cast patch."""

from dataclasses import dataclass
from math import isfinite, pi, sqrt
from numbers import Integral
from pathlib import Path

import gmsh
import numpy as np
from scipy.integrate import quad
from scipy.spatial.distance import pdist

from delivery_geometry import BACKING, DERMIS, NEEDLE, _needle_edges
from geometry import _plane_faces_at_y


@dataclass(frozen=True)
class ArrayCAD:
    """Nominal cast post geometry read from the positive STEP mold master."""

    centers_m: np.ndarray
    height_m: np.ndarray
    base_radius_m: np.ndarray
    tip_radius_m: np.ndarray
    bounds_m: np.ndarray
    pitch_m: float


@dataclass(frozen=True)
class ArrayMesh:
    """Finite-volume links and array membership in SI units.

    Needle and backing cell indices are ordered from base-side to tip-side in
    the shared axial coordinate. Dermis indices increase from skin to donor.
    Distances on interface links run from the respective cell centers to the
    same shaft or tip surface. Lateral links have an arbitrary orientation.
    """

    cad: ArrayCAD
    volume_m3: np.ndarray
    region: np.ndarray
    center_m: np.ndarray
    cell_xyz_m: np.ndarray
    cell_post: np.ndarray
    cell_tile: np.ndarray
    left: np.ndarray
    right: np.ndarray
    area_m2: np.ndarray
    left_distance_m: np.ndarray
    right_distance_m: np.ndarray
    dermis_interface: np.ndarray
    supply_cells: np.ndarray
    supply_area_m2: np.ndarray
    supply_distance_m: np.ndarray
    electrode_cells: np.ndarray
    electrode_area_m2: np.ndarray
    electrode_distance_m: np.ndarray
    electrode_tile: np.ndarray
    wetted_area_m2: float
    needle_cell_ids: np.ndarray
    needle_edges_m: np.ndarray
    needle_face_radii_m: np.ndarray
    wetted_needle_cells: np.ndarray
    backing_cell_ids: np.ndarray
    backing_edges_m: np.ndarray
    dermis_cell_ids: np.ndarray
    dermis_edges_m: np.ndarray
    tile_areas_m2: np.ndarray
    tile_centers_m: np.ndarray
    tile_bounds_m: np.ndarray
    tile_post: np.ndarray
    post_tile: np.ndarray


def _rims(tip_face: int, tip_y: float) -> tuple[float, float]:
    """Follow the topology of one tip to its root, measured in millimeters."""

    (tip_edge,) = gmsh.model.getAdjacencies(2, tip_face)[1]
    if gmsh.model.getType(1, tip_edge) != "Circle":
        raise ValueError("Expected a circular flat tip on the mold master.")
    (shaft,) = [
        face for face in gmsh.model.getAdjacencies(1, tip_edge)[0]
        if gmsh.model.getType(2, face) == "Cone"
    ]
    (root_edge,) = [
        edge for edge in np.unique(gmsh.model.getAdjacencies(2, shaft)[1])
        if gmsh.model.getType(1, edge) == "Circle"
        and gmsh.model.occ.getCenterOfMass(1, edge)[1] < tip_y - 1e-6
    ]
    root_radius = gmsh.model.occ.getMass(1, root_edge) / (2 * pi)
    tip_radius = gmsh.model.occ.getMass(1, tip_edge) / (2 * pi)
    return root_radius, tip_radius


def read_array_cad(step_path: Path) -> ArrayCAD:
    """Extract all 37 frusta, their pitch, and the mold's rectangular footprint."""

    gmsh.initialize(["gmsh", "-nopopup"])
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.option.setString("Geometry.OCCTargetUnit", "MM")
        gmsh.model.add("array_master")
        volumes = gmsh.model.occ.importShapes(str(step_path))
        gmsh.model.occ.synchronize()
        if len(volumes) != 1 or volumes[0][0] != 3:
            raise ValueError("Expected one solid in the STEP mold master.")
        planes = _plane_faces_at_y(volumes[0])
        levels = sorted({round(float(center[1]), 8) for _, center in planes})
        if len(levels) != 3:
            raise ValueError("Expected three horizontal planes in the Y-up mold master.")
        _, base_y, tip_y = levels
        tips = [(face, center) for face, center in planes if abs(center[1] - tip_y) < 1e-6]
        if len(tips) != 37:
            raise ValueError(f"Expected 37 post tips in the STEP mold master, found {len(tips)}.")
        (base_face,) = [face for face, center in planes if abs(center[1] - base_y) < 1e-6]
        x_low, _, z_low, x_high, _, z_high = gmsh.model.occ.getBoundingBox(2, base_face)

        # Match the single-needle coordinates: rotate Y-up to Z-up
        # and translate so the center post is at the origin.
        centers = np.array([(center[0], -center[2]) for _, center in tips])
        origin = centers[np.linalg.norm(centers - centers.mean(axis=0), axis=1).argmin()]
        centers_m = np.round((centers - origin) * 1e-3, 12)
        bounds_m = (np.round([[x_low, x_high], [-z_high, -z_low]], 6) - origin[:, None]) * 1e-3
        radii = np.array([_rims(face, center[1]) for face, center in tips]) * 1e-3
        heights = (np.array([center[1] for _, center in tips]) - base_y) * 1e-3
        order = np.lexsort((centers_m[:, 0], centers_m[:, 1]))
        return ArrayCAD(
            centers_m=centers_m[order],
            height_m=heights[order],
            base_radius_m=radii[order, 0],
            tip_radius_m=radii[order, 1],
            bounds_m=bounds_m,
            pitch_m=float(pdist(centers_m).min()),
        )
    finally:
        gmsh.finalize()


def _tile_edges(centers: np.ndarray, bounds: np.ndarray) -> np.ndarray:
    return np.concatenate((bounds[:1], (centers[:-1] + centers[1:]) / 2, bounds[1:]))


def _plane_tiles(cad: ArrayCAD):
    """Build shared rectangular columns, including empty corners of the array."""

    centers_x, centers_y = [np.unique(cad.centers_m[:, axis]) for axis in (0, 1)]
    x = _tile_edges(centers_x, cad.bounds_m[0])
    y = _tile_edges(centers_y, cad.bounds_m[1])
    ix, iy = np.meshgrid(np.arange(len(centers_x)), np.arange(len(centers_y)))
    tile_bounds = np.column_stack((x[ix.ravel()], x[ix.ravel() + 1], y[iy.ravel()], y[iy.ravel() + 1]))
    tile_centers = (tile_bounds[:, ::2] + tile_bounds[:, 1::2]) / 2
    tile_widths = tile_bounds[:, 1::2] - tile_bounds[:, ::2]
    post_tile = np.searchsorted(centers_y, cad.centers_m[:, 1]) * len(centers_x)
    post_tile += np.searchsorted(centers_x, cad.centers_m[:, 0])
    if len(np.unique(post_tile)) != len(post_tile):
        raise ValueError("The CAD layout must contain a single post in each occupied tile.")
    root_clearances = np.minimum(
        cad.centers_m - tile_bounds[post_tile, ::2],
        tile_bounds[post_tile, 1::2] - cad.centers_m,
    )
    if np.any(root_clearances <= cad.base_radius_m[:, None]) or np.any(tile_widths <= 0):
        raise ValueError("The mold bounds and column widths must contain each post in its tile.")
    tile_post = np.full(len(tile_bounds), -1, dtype=int)
    tile_post[post_tile] = np.arange(len(post_tile))
    tile_grid = np.arange(len(tile_bounds)).reshape(ix.shape)
    lateral = [
        (tile_grid[:, :-1].ravel(), tile_grid[:, 1:].ravel(), 0),
        (tile_grid[:-1, :].ravel(), tile_grid[1:, :].ravel(), 1),
    ]
    return tile_bounds, tile_centers, tile_widths, post_tile, tile_post, lateral


def _disk_overlaps_tile(bounds: np.ndarray, radius: float) -> float:
    """Area of the centered circular electrode in a rectangular backing tile."""

    x_min, x_max, y_min, y_max = bounds
    left, right = max(x_min, -radius), min(x_max, radius)
    if left >= right:
        return 0.0

    def column_length(x):
        reach = sqrt(max(0.0, radius**2 - x**2))
        return max(0.0, min(y_max, reach) - max(y_min, -reach))

    split_x = []
    for y in (y_min, y_max):
        if abs(y) < radius:
            split = sqrt(radius**2 - y**2)
            split_x.extend(x for x in (-split, split) if left < x < right)
    area, _ = quad(column_length, left, right, points=split_x, epsabs=1e-16, epsrel=1e-9)
    return area


def build_array_mesh(
    cad: ArrayCAD,
    *,
    wetted_depth_um: float,
    backing_thickness_um: float,
    dermis_path_um: float,
    needle_cells: int = 36,
    backing_cells: int = 8,
    dermis_cells: int = 5,
    electrode_radius_mm: float | None = None,
) -> ArrayMesh:
    """Build a reduced array finite-volume geometry on a common footprint.

    Axial gel cells retain the mold-derived post shape. Dermis column volumes
    and horizontal areas exclude the wetted needle interior, with lateral
    links through contiguous tissue and a remote donor plane below the tips.
    The wetted shaft interface uses an area-equivalent circular tissue annulus
    for its effective radial distance. Grid positions and plate footprint come
    from the mold. Casting assumes no shrinkage; the cast backing thickness is
    specified independently of the steel plate. The underside is active by
    default or can be restricted to a centered circular electrode.
    """

    dimensions = {
        "wetted_depth_um": wetted_depth_um,
        "backing_thickness_um": backing_thickness_um,
        "dermis_path_um": dermis_path_um,
    }
    if electrode_radius_mm is not None:
        dimensions["electrode_radius_mm"] = electrode_radius_mm
    for name, value in dimensions.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and positive.")
    counts = {"needle_cells": needle_cells, "backing_cells": backing_cells, "dermis_cells": dermis_cells}
    for name, value in counts.items():
        if isinstance(value, bool) or not isinstance(value, Integral) or value < 1:
            raise ValueError(f"{name} must be a positive integer.")

    height = float(cad.height_m[0])
    if not np.allclose(cad.height_m, height, rtol=0, atol=1e-10):
        raise ValueError("The shared dermis layers require all mold tips to be coplanar.")
    wet_length = wetted_depth_um * 1e-6
    if wet_length > height + 1e-12:
        raise ValueError("The wetted depth cannot exceed the post height.")
    needle_edges, first_wet = _needle_edges(height, max(0.0, height - wet_length), needle_cells)
    needle_cells = len(needle_edges) - 1
    backing_edges = np.linspace(-backing_thickness_um * 1e-6, 0, backing_cells + 1)
    dermis_edges = np.concatenate((
        needle_edges[first_wet:],
        np.linspace(height, height + dermis_path_um * 1e-6, dermis_cells + 1)[1:],
    ))
    nz_dermis = len(dermis_edges) - 1

    needle_widths, backing_widths, dermis_widths = (
        np.diff(edges) for edges in (needle_edges, backing_edges, dermis_edges)
    )
    if min(needle_widths.min(), backing_widths.min(), dermis_widths.min()) <= 0:
        raise ValueError("The axial cell boundaries must remain distinct.")
    centers_needle, centers_backing, centers_dermis = (
        (edges[:-1] + edges[1:]) / 2 for edges in (needle_edges, backing_edges, dermis_edges)
    )

    bounds, tile_centers, widths, post_tile, tile_post, lateral_pairs = _plane_tiles(cad)
    tile_areas = np.prod(widths, axis=1)
    n_tiles = len(tile_areas)
    n_post = len(cad.centers_m)
    n_backing = n_tiles * backing_cells
    n_needle = n_post * needle_cells
    backing_id = np.arange(n_backing).reshape(n_tiles, backing_cells)
    needle_id = n_backing + np.arange(n_needle).reshape(n_post, needle_cells)
    dermis_id = n_backing + n_needle + np.arange(n_tiles * nz_dermis).reshape(n_tiles, nz_dermis)

    face_radii = cad.base_radius_m[:, None] + (
        cad.tip_radius_m - cad.base_radius_m
    )[:, None] * (needle_edges / height)
    face_areas = pi * face_radii**2
    radii_low, radii_high = face_radii[:, :-1], face_radii[:, 1:]
    radii_avg = (radii_low + radii_high) / 2
    needle_volume = (pi / 3) * needle_widths * (
        radii_low**2 + radii_low * radii_high + radii_high**2
    )
    dermis_volume = tile_areas[:, None] * dermis_widths
    n_wet_shaft = needle_cells - first_wet
    dermis_volume[post_tile, :n_wet_shaft] -= needle_volume[:, first_wet:]
    dermis_axial_area = np.broadcast_to(tile_areas[:, None], (n_tiles, nz_dermis - 1)).copy()
    dermis_axial_area[post_tile, :n_wet_shaft] -= face_areas[:, first_wet + 1:]

    links = []

    def link(left, right, area, ld, rd, is_interface=False):
        shape = np.shape(left)
        links.append((
            np.asarray(left).ravel(), np.asarray(right).ravel(),
            np.broadcast_to(area, shape).ravel(), np.broadcast_to(ld, shape).ravel(),
            np.broadcast_to(rd, shape).ravel(), np.broadcast_to(is_interface, shape).ravel(),
        ))

    link(backing_id[:, 1:], backing_id[:, :-1], tile_areas[:, None], backing_widths[1:] / 2, backing_widths[:-1] / 2)
    link(needle_id[:, 1:], needle_id[:, :-1], face_areas[:, 1:-1], needle_widths[1:] / 2, needle_widths[:-1] / 2)
    link(needle_id[:, 0], backing_id[post_tile, -1], face_areas[:, 0], needle_widths[0] / 2, backing_widths[-1] / 2)
    link(dermis_id[:, 1:], dermis_id[:, :-1], dermis_axial_area, dermis_widths[1:] / 2, dermis_widths[:-1] / 2)

    for left_tiles, right_tiles, axis in lateral_pairs:
        for ids, depth_width in ((backing_id, backing_widths), (dermis_id, dermis_widths)):
            area = widths[left_tiles, 1 - axis, None] * depth_width
            link(ids[left_tiles], ids[right_tiles], area, widths[left_tiles, axis, None] / 2,
                 widths[right_tiles, axis, None] / 2)

    slant = np.hypot(1, (cad.base_radius_m - cad.tip_radius_m) / height)[:, None]
    wet_radii = radii_avg[:, first_wet:]
    shaft_area = 2 * pi * wet_radii * needle_widths[first_wet:] * slant
    equivalent_radius = np.sqrt(tile_areas[post_tile] / pi)[:, None]
    radial_offset = (equivalent_radius - wet_radii) * (2 * equivalent_radius + wet_radii)
    radial_offset /= 3 * (equivalent_radius + wet_radii)
    link(dermis_id[post_tile, :n_wet_shaft], needle_id[:, first_wet:], shaft_area,
         radial_offset / slant, wet_radii / slant, True)
    link(dermis_id[post_tile, n_wet_shaft], needle_id[:, -1], face_areas[:, -1],
         dermis_widths[n_wet_shaft] / 2, needle_widths[-1] / 2, True)
    left, right, areas, left_dist, right_dist, interfaces = (
        np.concatenate(column) for column in zip(*links, strict=True)
    )

    active_area = tile_areas
    if electrode_radius_mm is not None:
        radius = electrode_radius_mm * 1e-3
        active_area = np.array([_disk_overlaps_tile(tile, radius) for tile in bounds])
    electrode_tiles = np.flatnonzero(active_area > 0)
    if electrode_tiles.size == 0:
        raise ValueError("The active electrode does not overlap any backing tile.")

    def xyz(xy, z):
        return np.column_stack((np.repeat(xy, len(z), axis=0), np.tile(z, len(xy))))

    cell_xyz = np.concatenate((
        xyz(tile_centers, centers_backing), xyz(cad.centers_m, centers_needle), xyz(tile_centers, centers_dermis),
    ))
    cell_tiles = np.concatenate((
        np.repeat(np.arange(n_tiles), backing_cells), np.repeat(post_tile, needle_cells),
        np.repeat(np.arange(n_tiles), nz_dermis),
    ))
    volumes = np.concatenate(((tile_areas[:, None] * backing_widths).ravel(),
                              needle_volume.ravel(), dermis_volume.ravel()))
    if min(volumes.min(), areas.min(), left_dist.min(), right_dist.min()) <= 0:
        raise ValueError("The mesh contains a nonpositive cell volume, face area, or distance.")

    return ArrayMesh(
        cad=cad,
        volume_m3=volumes,
        region=np.repeat([BACKING, NEEDLE, DERMIS], [n_backing, n_needle, dermis_id.size]),
        center_m=cell_xyz[:, 2],
        cell_xyz_m=cell_xyz,
        cell_post=tile_post[cell_tiles],
        cell_tile=cell_tiles,
        left=left,
        right=right,
        area_m2=areas,
        left_distance_m=left_dist,
        right_distance_m=right_dist,
        dermis_interface=interfaces,
        supply_cells=dermis_id[:, -1],
        supply_area_m2=tile_areas,
        supply_distance_m=np.full(n_tiles, dermis_widths[-1] / 2),
        electrode_cells=backing_id[electrode_tiles, 0],
        electrode_area_m2=active_area[electrode_tiles],
        electrode_distance_m=np.full(len(electrode_tiles), backing_widths[0] / 2),
        electrode_tile=electrode_tiles,
        wetted_area_m2=float(areas[interfaces].sum()),
        needle_cell_ids=needle_id,
        needle_edges_m=needle_edges,
        needle_face_radii_m=face_radii,
        wetted_needle_cells=np.arange(needle_cells) >= first_wet,
        backing_cell_ids=backing_id,
        backing_edges_m=backing_edges,
        dermis_cell_ids=dermis_id,
        dermis_edges_m=dermis_edges,
        tile_areas_m2=tile_areas,
        tile_centers_m=tile_centers,
        tile_bounds_m=bounds,
        tile_post=tile_post,
        post_tile=post_tile,
    )
