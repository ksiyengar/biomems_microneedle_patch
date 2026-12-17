"""Conservative water and levodopa transport across a shared microneedle array."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from scipy.sparse import csc_matrix, diags
from scipy.sparse.linalg import splu

from delivery_solver import (
    DERMIS,
    FARADAY_C_MOL,
    TransportParameters,
    TransportResult,
    _analyte_properties,
    _inlet_activity,
    _network,
    _sample_times,
)

if TYPE_CHECKING:
    from array_geometry import ArrayMesh


@dataclass(frozen=True)
class ArrayTransportResult(TransportResult):
    """Saved fields, area-weighted electrode concentration, and array current.

    The appended arrays retain one column per active electrode tile, in mesh
    order. Each column is a spatial electrode reading. Lateral mixing means
    that it cannot be attributed only to the needle located above that tile.
    """

    surface_by_electrode_mol_m3: np.ndarray
    current_by_electrode_a: np.ndarray


@dataclass(frozen=True)
class _ElectrodeLaw:
    cells: np.ndarray
    partition: np.ndarray
    film: np.ndarray
    capacity_or_rate: np.ndarray
    km: float | None

    def evaluate(self, activity: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return aqueous surface concentration, molar flow, and flux slope.

        The half-cell conductance balances the enzyme turnover on each tile.
        The slope is with respect to activity in the adjacent backing cell.
        """
        bulk = self.partition * activity[self.cells]
        if self.km is None:
            denominator = 1.0 + self.film * self.capacity_or_rate
            surface = bulk / denominator
            flow = self.capacity_or_rate * surface
            return surface, flow, self.partition * self.capacity_or_rate / denominator

        # Solve s + film * Jmax * s / (Km + s) = bulk for its nonnegative root.
        # The rational form avoids cancellation when bulk is very small.
        km = self.km
        coefficient = km + self.film * self.capacity_or_rate - bulk
        discriminant = np.hypot(coefficient, 2.0 * np.sqrt(bulk * km))
        surface = (discriminant - coefficient) / 2.0
        positive = coefficient > 0
        surface[positive] = (
            2.0 * bulk[positive] * km / (coefficient[positive] + discriminant[positive])
        )
        flow = self.capacity_or_rate * surface / (km + surface)
        surface_slope = self.capacity_or_rate * km / (km + surface) ** 2
        slope = self.partition * surface_slope / (1.0 + self.film * surface_slope)
        return surface, flow, slope


def _electrode_law(
    mesh: ArrayMesh, parameters: TransportParameters, mobility: np.ndarray, partition: np.ndarray
) -> _ElectrodeLaw:
    cells = mesh.electrode_cells
    cell_partition = partition[cells]
    film = cell_partition * mesh.electrode_distance_m / (mesh.electrode_area_m2 * mobility[cells])
    if parameters.kinetics == "enzyme":
        return _ElectrodeLaw(
            cells, cell_partition, film, mesh.electrode_area_m2 * parameters.enzyme_jmax_mol_m2_s,
            parameters.enzyme_km_mol_m3,
        )
    return _ElectrodeLaw(cells, cell_partition, film, mesh.electrode_area_m2 * parameters.reaction_rate_m_s, None)


def _reacting_activity(
    matrix: csc_matrix,
    rhs: np.ndarray,
    electrode: _ElectrodeLaw,
    initial: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Iterate an implicit sink on the same sparse network as bulk transport.

    Local film elimination keeps the reaction Jacobian diagonal. A Newton
    update that would leave the physical domain is restarted at zero, where
    the monotone, concave film-limited sink gives nonnegative iterates.
    """
    cells = electrode.cells
    count = rhs.size
    # Zero inlet with no stored analyte and an inactive electrode is valid.
    if not np.any(rhs):
        return np.zeros_like(rhs), np.zeros(cells.size), np.zeros(cells.size)

    if electrode.km is None or not np.any(electrode.capacity_or_rate):
        _, _, slopes = electrode.evaluate(np.zeros_like(rhs))
        diagonal = np.bincount(cells, weights=slopes, minlength=count)
        activity = splu(matrix + diags(diagonal, format="csc")).solve(rhs)
        surface, flow, _ = electrode.evaluate(activity)
        return activity, surface, flow

    activity = initial
    tolerance = 1e-12 * np.max(np.abs(rhs))
    for _ in range(24):
        surface, flow, slopes = electrode.evaluate(activity)
        sink = np.bincount(cells, weights=flow, minlength=count)
        residual = matrix @ activity + sink - rhs
        if np.max(np.abs(residual)) <= tolerance:
            return activity, surface, flow
        diagonal = np.bincount(cells, weights=slopes, minlength=count)
        correction = splu(matrix + diags(diagonal, format="csc")).solve(residual)
        candidate = activity - correction
        if np.min(candidate) < -1e-12 * max(np.max(activity), np.max(np.abs(candidate))):
            activity = np.zeros_like(rhs)
        else:
            activity = np.maximum(candidate, 0.0)
    raise RuntimeError("The implicit array electrode reaction did not converge.")


def _current_per_flow(parameters: TransportParameters) -> float:
    return FARADAY_C_MOL * parameters.electrons * parameters.faradaic_efficiency


def simulate_array_transport(
    mesh: ArrayMesh,
    parameters: TransportParameters,
    *,
    inlet_mol_m3: float,
    duration_s: float,
    step_s: float,
    sample_s: float,
    prehydrated: bool = False,
) -> ArrayTransportResult:
    """Advance water and levodopa with conservative backward Euler steps.

    The dermis starts wet and in equilibrium with the fixed remote reservoir.
    All gel starts analyte-free. Gel is initially dry unless prehydrated. The
    reference geometry stays fixed. The old analyte mass is retained in each
    cell even when water uptake changes storage capacity at the new time step.
    """
    times = _sample_times(duration_s, step_s, sample_s)
    remote = _inlet_activity(parameters, inlet_mol_m3)
    water_capacity = np.asarray(parameters.water_capacity)[mesh.region]
    water_storage = water_capacity * mesh.volume_m3
    water_mobility = water_capacity * np.asarray(parameters.water_diffusivity_m2_s)[mesh.region]
    water_network = _network(mesh, water_mobility, parameters.water_interface_velocity_m_s)

    is_dermis = mesh.region == DERMIS
    hydration = np.ones(mesh.region.size) if prehydrated else is_dermis.astype(float)
    activity = remote * is_dermis
    capacity, mobility, partition = _analyte_properties(mesh, parameters, hydration)
    analyte_mass = capacity * activity
    if prehydrated:
        analyte_network = _network(mesh, mobility, parameters.analyte_interface_velocity_m_s)
        electrode = _electrode_law(mesh, parameters, mobility, partition)

    shape = (times.size, mesh.volume_m3.size)
    hydration_log, analyte_log = np.empty(shape), np.empty(shape)
    hydration_log[0], analyte_log[0] = hydration, partition * activity
    electrode_shape = (times.size, mesh.electrode_cells.size)
    surface_log, flow_log = np.zeros(electrode_shape), np.zeros(electrode_shape)
    water_inventory, analyte_inventory = np.empty_like(times), np.empty_like(times)
    water_inventory[0], analyte_inventory[0] = water_storage @ hydration, analyte_mass.sum()
    water_supplied, analyte_supplied, analyte_reacted = (np.zeros_like(times) for _ in range(3))

    previous_step = 0.0
    for index in range(1, times.size):
        interval = times[index] - times[index - 1]
        substeps = int(np.ceil(interval / step_s))
        step = interval / substeps
        if step != previous_step:
            if prehydrated:
                analyte_matrix = analyte_network.matrix + diags(capacity / step, format="csc")
            else:
                water_capacity_rate = water_storage / step
                water_factor = splu(water_network.matrix + diags(water_capacity_rate, format="csc"))
            previous_step = step

        supplied_water = supplied_analyte = reacted = 0.0
        for _ in range(substeps):
            if not prehydrated:
                hydration = water_factor.solve(water_capacity_rate * hydration + water_network.supply)
                capacity, mobility, _ = _analyte_properties(mesh, parameters, hydration)
                analyte_network = _network(mesh, mobility, parameters.analyte_interface_velocity_m_s)
                electrode = _electrode_law(mesh, parameters, mobility, partition)
                analyte_matrix = analyte_network.matrix + diags(capacity / step, format="csc")
                supplied_water += step * water_network.influx(hydration, 1.0)

            rhs = analyte_mass / step + analyte_network.supply * remote
            activity, surface, flow = _reacting_activity(analyte_matrix, rhs, electrode, activity)
            analyte_mass = capacity * activity
            supplied_analyte += step * analyte_network.influx(activity, remote)
            reacted += step * flow.sum()

        hydration_log[index], analyte_log[index] = hydration, partition * activity
        surface_log[index], flow_log[index] = surface, flow
        water_inventory[index], analyte_inventory[index] = water_storage @ hydration, analyte_mass.sum()
        water_supplied[index] = water_supplied[index - 1] + supplied_water
        analyte_supplied[index] = analyte_supplied[index - 1] + supplied_analyte
        analyte_reacted[index] = analyte_reacted[index - 1] + reacted

    tile_current = _current_per_flow(parameters) * flow_log
    surface_mean = np.average(surface_log, axis=1, weights=mesh.electrode_area_m2)
    return ArrayTransportResult(
        time_s=times,
        hydration=hydration_log,
        aqueous_levodopa_mol_m3=analyte_log,
        surface_mol_m3=surface_mean,
        current_a=tile_current.sum(axis=1),
        water_inventory_m3=water_inventory,
        levodopa_inventory_mol=analyte_inventory,
        water_supplied_m3=water_supplied,
        levodopa_supplied_mol=analyte_supplied,
        levodopa_reacted_mol=analyte_reacted,
        water_balance_error_m3=water_inventory - water_inventory[0] - water_supplied,
        levodopa_balance_error_mol=analyte_inventory - analyte_inventory[0] - analyte_supplied + analyte_reacted,
        surface_by_electrode_mol_m3=surface_log,
        current_by_electrode_a=tile_current,
    )


def steady_array_electrodes(
    mesh: ArrayMesh, parameters: TransportParameters, inlet_mol_m3: float
) -> tuple[np.ndarray, np.ndarray]:
    """Return tile surface concentrations and Faradaic currents at full wetting."""
    remote = _inlet_activity(parameters, inlet_mol_m3)
    wet = np.ones(mesh.volume_m3.size)
    _, mobility, partition = _analyte_properties(mesh, parameters, wet)
    network = _network(mesh, mobility, parameters.analyte_interface_velocity_m_s)
    electrode = _electrode_law(mesh, parameters, mobility, partition)
    _, surface, flow = _reacting_activity(network.matrix, network.supply * remote, electrode, np.zeros_like(wet))
    return surface, _current_per_flow(parameters) * flow


def steady_array_current_a(mesh: ArrayMesh, parameters: TransportParameters, inlet_mol_m3: float) -> float:
    """Return the summed electrode current from the independent steady solve."""
    _, current = steady_array_electrodes(mesh, parameters, inlet_mol_m3)
    return float(current.sum())
