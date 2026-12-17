"""Reduced finite-volume geometry for one cast needle, dermis, and backing."""

from dataclasses import dataclass
from math import hypot, isfinite, pi
from numbers import Integral

import numpy as np

DERMIS = 0
NEEDLE = 1
BACKING = 2


@dataclass(frozen=True)
class DeliveryMesh:
    """Cell volumes, oriented internal faces, and boundary faces in SI units.

    Internal links point from dermis to needle to backing. Positive flux along
    a link therefore corresponds to transport toward the electrode. ``center_m``
    is the axial coordinate, including the projection of each dermis center.
    """

    volume_m3: np.ndarray
    region: np.ndarray
    center_m: np.ndarray
    left: np.ndarray
    right: np.ndarray
    area_m2: np.ndarray
    left_distance_m: np.ndarray
    right_distance_m: np.ndarray
    dermis_interface: np.ndarray
    supply_cells: np.ndarray
    supply_area_m2: np.ndarray
    supply_distance_m: np.ndarray
    electrode_cell: int
    electrode_area_m2: float
    electrode_distance_m: float
    wetted_area_m2: float


def _needle_edges(height: float, wet_start: float, cell_count: int) -> tuple[np.ndarray, int]:
    """Place a cell face exactly at the skin surface."""
    if wet_start == 0:
        return np.linspace(0, height, cell_count + 1), 0

    cell_count = max(2, cell_count)
    dry_count = max(1, min(cell_count - 1, round(cell_count * wet_start / height)))
    dry_edges = np.linspace(0, wet_start, dry_count + 1)
    wet_edges = np.linspace(wet_start, height, cell_count - dry_count + 1)
    return np.concatenate((dry_edges, wet_edges[1:])), dry_count


def build_mesh(
    *,
    needle_height_um: float,
    needle_base_diameter_um: float,
    needle_tip_diameter_um: float,
    wetted_depth_um: float,
    backing_thickness_um: float,
    backing_area_mm2: float,
    dermis_path_um: float,
    needle_cells: int = 36,
    backing_cells: int = 8,
    dermis_cells: int = 5,
) -> DeliveryMesh:
    """Mesh a tapered needle rooted at z=0 and a backing slab below it.

    Independent planar dermis columns represent the supply normal to each
    embedded shaft segment and to the flat tip. The taper radius supplies the
    effective radial distance on the needle side of a shaft contact. The same
    backing footprint is used for the electrode, while the needle-to-backing
    junction uses the smaller cross-section. Lateral spreading into the backing
    is represented by this area change rather than a separate lateral mesh.
    """
    dimensions = {
        "needle_height_um": needle_height_um,
        "needle_base_diameter_um": needle_base_diameter_um,
        "needle_tip_diameter_um": needle_tip_diameter_um,
        "wetted_depth_um": wetted_depth_um,
        "backing_thickness_um": backing_thickness_um,
        "backing_area_mm2": backing_area_mm2,
        "dermis_path_um": dermis_path_um,
    }
    for name, value in dimensions.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and positive.")
    counts = {"needle_cells": needle_cells, "backing_cells": backing_cells, "dermis_cells": dermis_cells}
    for name, value in counts.items():
        if isinstance(value, bool) or not isinstance(value, Integral) or value < 1:
            raise ValueError(f"{name} must be a positive integer.")
    if needle_tip_diameter_um > needle_base_diameter_um:
        raise ValueError("The tip diameter cannot exceed the base diameter.")
    if wetted_depth_um > needle_height_um:
        raise ValueError("The wetted depth cannot exceed the needle height.")

    height = needle_height_um * 1e-6
    taper = (needle_base_diameter_um - needle_tip_diameter_um) / (2 * needle_height_um)
    wet_start = (needle_height_um - wetted_depth_um) * 1e-6
    needle_edges, first_wet = _needle_edges(height, wet_start, needle_cells)
    needle_widths = np.diff(needle_edges)
    if np.any(needle_widths <= 0):
        raise ValueError("Needle cells must have distinct boundaries. Check the wetted depth and resolution.")

    # Interpolate from both endpoint radii to preserve a very small flat tip.
    fraction = needle_edges / height
    radii = ((1 - fraction) * needle_base_diameter_um + fraction * needle_tip_diameter_um) * 0.5e-6
    needle_face_areas = pi * radii**2
    lower_radii, upper_radii = radii[:-1], radii[1:]
    needle_volumes = (pi / 3) * needle_widths * (lower_radii**2 + lower_radii * upper_radii + upper_radii**2)

    backing_edges = np.linspace(-backing_thickness_um * 1e-6, 0, backing_cells + 1)
    backing_area = backing_area_mm2 * 1e-6
    backing_volumes = backing_area * np.diff(backing_edges)
    gel_edges = np.concatenate((backing_edges, needle_edges[1:]))
    gel_centers = (gel_edges[:-1] + gel_edges[1:]) / 2
    gel_volumes = np.concatenate((backing_volumes, needle_volumes))
    gel_regions = np.concatenate((np.full(backing_cells, BACKING), np.full(len(needle_widths), NEEDLE)))

    gel_face_areas = np.concatenate((
        np.full(backing_cells - 1, backing_area),
        [min(backing_area, needle_face_areas[0])],
        needle_face_areas[1:-1],
    ))
    gel_left = np.arange(1, len(gel_centers))
    gel_right = gel_left - 1
    gel_left_distance = gel_centers[1:] - gel_edges[1:-1]
    gel_right_distance = gel_edges[1:-1] - gel_centers[:-1]

    # Exact lateral area of each wetted frustum, plus an independent tip cap.
    slant_factor = hypot(1, taper)
    wet_radius_sums = lower_radii[first_wet:] + upper_radii[first_wet:]
    wet_side_areas = pi * wet_radius_sums * needle_widths[first_wet:] * slant_factor
    contact_areas = np.append(wet_side_areas, needle_face_areas[-1])
    needle_contacts = np.append(np.arange(backing_cells + first_wet, len(gel_centers)), len(gel_centers) - 1)
    side_path_m = wet_radius_sums / (2 * slant_factor)
    needle_contact_distance = np.append(side_path_m, needle_widths[-1] / 2)

    dermis_width = dermis_path_um * 1e-6 / dermis_cells
    dermis_ids = len(gel_centers) + np.arange(len(contact_areas) * dermis_cells).reshape(-1, dermis_cells)
    dermis_offsets = (np.arange(dermis_cells) + 0.5) * dermis_width
    contact_heights = np.append(gel_centers[backing_cells + first_wet:], height)
    normal_z = np.append(np.full(len(wet_side_areas), taper / slant_factor), 1)
    dermis_centers = contact_heights[:, None] + normal_z[:, None] * dermis_offsets
    dermis_volumes = np.repeat(contact_areas * dermis_width, dermis_cells)
    inner_dermis_areas = np.repeat(contact_areas, dermis_cells - 1)
    dermis_contact_distances = np.full(len(contact_areas), dermis_width / 2)
    inner_dermis_distances = np.full(len(inner_dermis_areas), dermis_width / 2)
    interface_links = np.concatenate((
        np.zeros(len(gel_left) + len(inner_dermis_areas), dtype=bool),
        np.ones(len(contact_areas), dtype=bool),
    ))

    return DeliveryMesh(
        volume_m3=np.concatenate((gel_volumes, dermis_volumes)),
        region=np.concatenate((gel_regions, np.full(dermis_ids.size, DERMIS))),
        center_m=np.concatenate((gel_centers, dermis_centers.ravel())),
        left=np.concatenate((gel_left, dermis_ids[:, 1:].ravel(), dermis_ids[:, 0])),
        right=np.concatenate((gel_right, dermis_ids[:, :-1].ravel(), needle_contacts)),
        area_m2=np.concatenate((gel_face_areas, inner_dermis_areas, contact_areas)),
        left_distance_m=np.concatenate((gel_left_distance, inner_dermis_distances, dermis_contact_distances)),
        right_distance_m=np.concatenate((gel_right_distance, inner_dermis_distances, needle_contact_distance)),
        dermis_interface=interface_links,
        supply_cells=dermis_ids[:, -1],
        supply_area_m2=contact_areas,
        supply_distance_m=dermis_contact_distances,
        electrode_cell=0,
        electrode_area_m2=backing_area,
        electrode_distance_m=gel_centers[0] - backing_edges[0],
        wetted_area_m2=float(np.sum(contact_areas)),
    )
