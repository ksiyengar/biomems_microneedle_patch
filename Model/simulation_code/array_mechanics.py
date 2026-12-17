"""Axial mechanics of a seated microneedle array on a compliant dermis.

Tapered bars share a rigid backing prescribed a small displacement into the
skin. Flat-tip contacts interact through an elastic half-space compliance.
Hydration supplies a local free-swelling strain and, optionally, a varying
modulus. This model resolves incremental, small-strain axial response after
insertion. It uses no puncture, lateral friction, bending or damage law.
"""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import cholesky, solve_triangular
from scipy.optimize import nnls


@dataclass(frozen=True)
class MechanicsConfig:
    """Illustrative properties and a common incremental backing closure."""

    young_modulus_dry_pa: float = 50_000.0
    young_modulus_wet_pa: float = 50_000.0
    swelling_strain_at_saturation: float = 0.00035
    backing_closure_m: float = 0.15e-6
    dermis_young_modulus_pa: float = 100_000.0
    dermis_poisson_ratio: float = 0.45


@dataclass(frozen=True)
class ArrayMechanics:
    """Time by post results, with an extra axial dimension for cell fields."""

    axial_stress_pa: np.ndarray
    axial_displacement_m: np.ndarray
    peak_compressive_stress_pa: np.ndarray
    tip_axial_stress_pa: np.ndarray
    tip_displacement_m: np.ndarray
    tip_force_n: np.ndarray
    dermis_displacement_m: np.ndarray
    max_contact_residual_m: float
    relative_contact_residual: float


def solve_mechanics(
    centers_xy_m: np.ndarray,
    needle_edges_m: np.ndarray,
    needle_face_areas_m2: np.ndarray,
    hydration_fraction: np.ndarray,
    config: MechanicsConfig = MechanicsConfig(),
) -> ArrayMechanics:
    """Determine each post's response to closure and hydration simultaneously.

    Edges go from the clamped base toward the tip. Pass one shared edge array
    or one row per post, along with a face area for each post edge. Hydration
    has shape (frames, posts, axial cells). Tip and edge displacements are
    relative to the rigid backing and negative when directed toward it.
    Dermis displacements are absolute and positive down into the skin.

    The cell-averaged stress is signed and compression is negative. Treat
    peak compression and the ideal cap-average traction as separate outputs.
    """
    centers = np.asarray(centers_xy_m, dtype=float)
    edges = np.asarray(needle_edges_m, dtype=float)
    areas = np.asarray(needle_face_areas_m2, dtype=float)
    hydration = np.asarray(hydration_fraction, dtype=float)
    configuration = np.array([
        config.young_modulus_dry_pa,
        config.young_modulus_wet_pa,
        config.swelling_strain_at_saturation,
        config.backing_closure_m,
        config.dermis_young_modulus_pa,
        config.dermis_poisson_ratio,
    ])
    if not all(np.isfinite(field).all() for field in (centers, edges, areas, hydration, configuration)):
        raise ValueError("Mechanical geometry, hydration and properties must be finite.")
    if (configuration[[0, 1, 4]] <= 0).any() or (configuration[[2, 3]] < 0).any():
        raise ValueError("Moduli must be positive and closure and swelling must be nonnegative.")
    if not -1.0 < config.dermis_poisson_ratio < 0.5:
        raise ValueError("Dermis Poisson ratio must be between -1 and 0.5.")
    if centers.ndim != 2 or centers.shape[1] != 2 or len(centers) == 0:
        raise ValueError("A post center in x and y is required for each post.")
    if hydration.ndim != 3 or hydration.shape[1] != len(centers) or 0 in hydration.shape:
        raise ValueError("Hydration shape must be (frames, posts, axial cells).")
    if np.any((hydration < 0) | (hydration > 1)):
        raise ValueError("Hydration must be between dry (0) and saturated (1).")

    _, count, cells = hydration.shape
    shape = (count, cells + 1)
    if areas.shape != shape or edges.shape not in (shape, (cells + 1,)):
        raise ValueError("Needle edges and areas must match the post and cell dimensions.")
    lengths = np.diff(np.broadcast_to(edges, shape), axis=1)
    if np.any(lengths <= 0) or np.any(areas <= 0):
        raise ValueError("Post cells need positive lengths and face areas.")

    # Average 1/A(z) exactly for linear radius within each tapered cell.
    effective_area = np.sqrt(areas[:, :-1] * areas[:, 1:])
    modulus_change = config.young_modulus_wet_pa - config.young_modulus_dry_pa
    modulus = config.young_modulus_dry_pa + modulus_change * hydration
    cell_compliance = lengths / (modulus * effective_area)
    swelling = config.swelling_strain_at_saturation * hydration * lengths
    gap_without_load = config.backing_closure_m + swelling.sum(axis=-1)

    skin_compliance = _dermis_compliance(centers, areas[:, -1], config)
    system = np.broadcast_to(skin_compliance, (len(hydration), count, count)).copy()
    diagonal = np.arange(count)
    system[:, diagonal, diagonal] += cell_compliance.sum(axis=-1)
    if modulus_change == 0:
        force = np.linalg.solve(system[0], gap_without_load.T).T
    else:
        force = np.linalg.solve(system, gap_without_load[..., None])[..., 0]

    # A contact can open if neighbouring contacts displace the skin away.
    # Enforce unilateral (compression-only) contact if the linear solution
    # requires tension. NNLS solves the resulting positive-definite energy.
    for frame in np.flatnonzero((force < 0).any(axis=1)):
        lower = np.tril(cholesky(system[frame], lower=True))
        rhs = solve_triangular(lower, gap_without_load[frame], lower=True)
        force[frame], _ = nnls(lower.T, rhs)

    displacement_increment = swelling - cell_compliance * force[..., None]
    displacement = np.concatenate(
        (np.zeros_like(force[..., None]), np.cumsum(displacement_increment, axis=-1)), axis=-1
    )
    stress = -force[..., None] / effective_area
    tip_displacement = displacement[..., -1]
    dermis_displacement = force @ skin_compliance.T
    gap = dermis_displacement - config.backing_closure_m - tip_displacement
    contact_residual = np.where(force > 0, np.abs(gap), np.maximum(-gap, 0))
    absolute_residual = float(np.max(contact_residual))
    scale = float(np.max(gap_without_load))
    relative_residual = absolute_residual / scale if scale else 0.0
    if not np.isfinite(relative_residual) or relative_residual > 1e-8:
        raise RuntimeError("Array mechanics did not satisfy unilateral contact equilibrium.")

    return ArrayMechanics(
        axial_stress_pa=stress,
        axial_displacement_m=displacement,
        peak_compressive_stress_pa=-stress.min(axis=-1),
        tip_axial_stress_pa=-force / areas[:, -1],
        tip_displacement_m=tip_displacement,
        tip_force_n=force,
        dermis_displacement_m=dermis_displacement,
        max_contact_residual_m=absolute_residual,
        relative_contact_residual=relative_residual,
    )


def _dermis_compliance(
    centers: np.ndarray, tip_areas: np.ndarray, config: MechanicsConfig
) -> np.ndarray:
    """Flat-punch self term and far-field vertical point-load influence."""
    radii = np.sqrt(tip_areas / np.pi)
    separation = np.linalg.norm(centers[:, None, :] - centers[None, :, :], axis=-1)
    off_diagonal = ~np.eye(len(centers), dtype=bool)
    if np.any(separation[off_diagonal] <= (radii[:, None] + radii[None, :])[off_diagonal]):
        raise ValueError("Dermis contact disks of different posts must not overlap.")

    inverse_elastic_modulus = (1 - config.dermis_poisson_ratio**2) / config.dermis_young_modulus_pa
    compliance = np.zeros_like(separation)
    compliance[off_diagonal] = inverse_elastic_modulus / (np.pi * separation[off_diagonal])
    np.fill_diagonal(compliance, inverse_elastic_modulus / (2 * radii))
    return compliance
