"""Small-strain elasticity for one solid microneedle."""

from dataclasses import dataclass

import numpy as np
from scipy.sparse.linalg import splu
from skfem import Basis, BilinearForm, ElementTetP1, ElementVector, MeshTet, asm
from skfem.helpers import div
from skfem.models.elasticity import lame_parameters, linear_elasticity


@BilinearForm
def hydration_load(hydration, virtual_displacement, _):
    return hydration * div(virtual_displacement)


@dataclass(frozen=True)
class ElasticResult:
    displacement_m: np.ndarray
    von_mises_pa: np.ndarray
    tip_force_n: float
    peak_elastic_strain: float
    axial_stress_pa: np.ndarray


class Elasticity:
    """Axial compression with an isotropic hydration-dependent eigenstrain."""

    def __init__(
        self,
        mesh: MeshTet,
        young_modulus_pa: float,
        poisson_ratio: float,
        tip_displacement_m: float,
        swelling_strain: float,
    ):
        if not np.isfinite(
            [young_modulus_pa, poisson_ratio, tip_displacement_m, swelling_strain]
        ).all():
            raise ValueError("Mechanical parameters must be finite.")
        if young_modulus_pa <= 0 or not -1.0 < poisson_ratio < 0.5:
            raise ValueError("Use a positive modulus and Poisson ratio between -1 and 0.5.")
        if tip_displacement_m < 0 or swelling_strain < 0:
            raise ValueError("Compression magnitude and swelling coefficient must be nonnegative.")
        if not mesh.boundaries or not {"base", "tip"} <= mesh.boundaries.keys():
            raise ValueError("The mesh must identify the base and tip boundaries.")
        if not len(mesh.boundaries["base"]) or not len(mesh.boundaries["tip"]):
            raise ValueError("The base and tip boundaries must both have mesh facets.")

        self._mesh = mesh
        self._swelling_strain = swelling_strain
        self._lame_lambda, self._shear_modulus = lame_parameters(
            young_modulus_pa, poisson_ratio
        )
        self._basis = Basis(mesh, ElementVector(ElementTetP1()))
        self._stiffness = asm(
            linear_elasticity(self._lame_lambda, self._shear_modulus), self._basis
        )
        base_dofs = self._basis.get_dofs("base").all()
        self._tip_dofs = self._basis.get_dofs("tip").all("u^3")
        if np.intersect1d(base_dofs, self._tip_dofs).size:
            raise ValueError("The base and tip boundaries must have disjoint nodes.")

        constrained = np.union1d(base_dofs, self._tip_dofs)
        self._free_dofs = np.setdiff1d(np.arange(self._basis.N), constrained)
        self._prescribed = np.zeros(self._basis.N)
        self._prescribed[self._tip_dofs] = -tip_displacement_m
        self._prescribed_load = self._stiffness @ self._prescribed
        self._factor = splu(self._stiffness[self._free_dofs][:, self._free_dofs].tocsc())

        scalar_basis = Basis(mesh, ElementTetP1(), quadrature=self._basis.quadrature)
        swelling_modulus = (3 * self._lame_lambda + 2 * self._shear_modulus) * swelling_strain
        self._hydration_load = swelling_modulus * asm(hydration_load, scalar_basis, self._basis)

    def solve(self, hydration: np.ndarray) -> ElasticResult:
        """Solve equilibrium at a given field of nodal hydration fractions."""
        hydration = np.asarray(hydration, dtype=float)
        if hydration.shape != (self._mesh.nvertices,) or not np.isfinite(hydration).all():
            raise ValueError("Hydration must have one finite value per mesh vertex.")

        load = self._hydration_load @ hydration
        displacement = self._prescribed.copy()
        free_load = (load - self._prescribed_load)[self._free_dofs]
        displacement[self._free_dofs] = self._factor.solve(free_load)

        reaction = self._stiffness @ displacement - load
        tip_force = float(-np.sum(reaction[self._tip_dofs]))
        nodal_displacement = displacement[self._basis.nodal_dofs].T
        von_mises, axial_stress, strain = self._cell_response(displacement, hydration)
        if not (np.isfinite(nodal_displacement).all() and np.isfinite(tip_force)):
            raise RuntimeError("The mechanical equilibrium solve returned non-finite values.")
        return ElasticResult(
            displacement_m=nodal_displacement,
            von_mises_pa=von_mises,
            tip_force_n=tip_force,
            peak_elastic_strain=strain,
            axial_stress_pa=axial_stress,
        )

    def _cell_response(
        self, displacement: np.ndarray, hydration: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray, float]:
        # P1 displacement gradients are constant on each tetrahedron.
        gradient = self._basis.interpolate(displacement).grad[..., 0].transpose(2, 0, 1)
        strain = 0.5 * (gradient + gradient.transpose(0, 2, 1))
        cell_hydration = hydration[self._mesh.t].mean(axis=0)
        identity = np.eye(3)
        elastic_strain = strain - self._swelling_strain * cell_hydration[:, None, None] * identity
        volumetric_strain = np.trace(elastic_strain, axis1=1, axis2=2)
        dev_strain = elastic_strain - volumetric_strain[:, None, None] / 3 * identity
        dev_stress = 2 * self._shear_modulus * dev_strain
        von_mises = np.sqrt(1.5 * np.sum(dev_stress**2, axis=(1, 2)))
        axial_stress = (
            2 * self._shear_modulus * elastic_strain[:, 2, 2]
            + self._lame_lambda * volumetric_strain
        )
        if not all(np.isfinite(field).all() for field in (elastic_strain, von_mises, axial_stress)):
            raise RuntimeError("The mechanical solve returned non-finite strains or stresses.")
        peak_elastic_strain = float(np.max(np.abs(np.linalg.eigvalsh(elastic_strain))))
        return von_mises, axial_stress, peak_elastic_strain
