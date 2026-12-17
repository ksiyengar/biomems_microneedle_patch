"""Transient diffusion of a normalized solvent concentration into a needle."""

from collections.abc import Iterator
from math import ceil, isfinite
from numbers import Integral

import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import splu
from skfem import Basis, ElementTetP1, MeshTet, asm
from skfem.models.poisson import laplace, mass


def hydration_frames(
    mesh: MeshTet,
    diffusivity_m2_s: float,
    duration_s: float,
    step_s: float,
    frames: int,
) -> Iterator[tuple[float, np.ndarray]]:
    """Yield the dry state and evenly spaced snapshots, with SI mesh coordinates.

    The `wet` facets contact a reservoir at unit concentration immediately after
    time zero. The remaining facets have natural zero flux. The requested time
    step is an upper bound, and each output interval uses equal substeps.
    """
    for name, value in (
        ("Diffusivity", diffusivity_m2_s),
        ("Duration", duration_s),
        ("Time step", step_s),
    ):
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and positive.")
    if isinstance(frames, bool) or not isinstance(frames, Integral) or frames < 1:
        raise ValueError("The number of output frames must be a positive integer.")
    if mesh.boundaries is None or "wet" not in mesh.boundaries or not mesh.boundaries["wet"].size:
        raise ValueError("The mesh must have at least one facet named 'wet'.")

    basis = Basis(mesh, ElementTetP1())
    wet = basis.get_dofs("wet").all()
    free = basis.complement_dofs(wet)
    nodal_mass = np.asarray(asm(mass, basis).sum(axis=1)).ravel()
    if not np.all(np.isfinite(nodal_mass)) or np.any(nodal_mass <= 0):
        raise ValueError("Hydration requires a mesh with positive nodal volumes.")

    # Positive off-diagonal FE stiffness entries can violate the discrete
    # maximum principle on tetrahedra. Add symmetric edge diffusion at those
    # entries and rebalance each diagonal to conserve internal fluxes.
    conductivity = (-asm(laplace, basis)).maximum(0.0)
    conductivity.setdiag(0.0)
    conductivity.eliminate_zeros()
    stiffness = diags(np.asarray(conductivity.sum(axis=1)).ravel()) - conductivity

    frame_interval_s = duration_s / frames
    substeps = ceil(frame_interval_s / step_s)
    dt_s = frame_interval_s / substeps
    diffusion_scale = diffusivity_m2_s * dt_s
    if not isfinite(diffusion_scale) or diffusion_scale <= 0:
        raise ValueError("Diffusivity and time step yield an invalid diffusion scale.")

    free_mass = nodal_mass[free]
    system = diags(free_mass) + diffusion_scale * stiffness[free][:, free]
    factor = splu(system.tocsc())
    reservoir = diffusion_scale * np.asarray(conductivity[free][:, wet].sum(axis=1)).ravel()
    hydration = np.zeros(basis.N)
    yield 0.0, hydration.copy()

    hydration[wet] = 1.0
    for frame in range(1, frames + 1):
        for _ in range(substeps):
            previous = hydration[free]
            update = factor.solve(free_mass * previous + reservoir)
            tolerance = 1e-9
            if (
                not np.all(np.isfinite(update))
                or np.any(update < previous - tolerance)
                or np.any(update > 1.0 + tolerance)
            ):
                raise RuntimeError("The hydration solve violated its discrete bounds.")
            # Restrict floating-point noise only, after checking the solve.
            hydration[free] = np.clip(update, 0.0, 1.0)
        yield duration_s * (frame / frames), hydration.copy()
