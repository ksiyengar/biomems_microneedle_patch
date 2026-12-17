"""Conservative finite-volume transport and electrode reaction for one needle."""

from __future__ import annotations

from dataclasses import dataclass
from numbers import Integral
from typing import TYPE_CHECKING

import numpy as np
from scipy.constants import physical_constants
from scipy.sparse import coo_matrix, csc_matrix, diags
from scipy.sparse.linalg import splu

if TYPE_CHECKING:
    from delivery_geometry import DeliveryMesh


DERMIS = 0
FARADAY_C_MOL = physical_constants["Faraday constant"][0]


@dataclass(frozen=True)
class TransportParameters:
    """Region vectors are ordered dermis, needle, backing.

    Water capacity is saturated solvent volume per bulk cell volume. Aqueous
    levodopa concentration is partition times a common transport activity.
    The dry fraction regularizes accessible water for the analyte calculation
    only. Analyte diffusivity scales as accessible hydration to the specified
    exponent. Interface velocities, when supplied, use differences in
    normalized hydration or partition-scaled activity as their driving force.
    """

    water_diffusivity_m2_s: tuple[float, float, float]
    analyte_diffusivity_m2_s: tuple[float, float, float]
    water_capacity: tuple[float, float, float]
    partition: tuple[float, float, float]
    water_interface_velocity_m_s: float | None
    analyte_interface_velocity_m_s: float | None
    dry_fraction: float
    hydration_exponent: float
    kinetics: str
    reaction_rate_m_s: float
    enzyme_jmax_mol_m2_s: float
    enzyme_km_mol_m3: float
    electrons: int
    faradaic_efficiency: float

    def __post_init__(self) -> None:
        for name in ("water_diffusivity_m2_s", "analyte_diffusivity_m2_s", "water_capacity", "partition"):
            values = np.asarray(getattr(self, name), dtype=float)
            if values.shape != (3,) or not np.all(np.isfinite(values) & (values > 0)):
                raise ValueError(f"{name} must contain three positive finite regional values")
        if np.any(np.asarray(self.water_capacity) > 1):
            raise ValueError("water capacity must be at most one solvent volume per cell volume")
        for velocity in (self.water_interface_velocity_m_s, self.analyte_interface_velocity_m_s):
            if velocity is not None and (not np.isfinite(velocity) or velocity <= 0):
                raise ValueError("interface velocities must be positive finite values or None")
        if not 0 < self.dry_fraction <= 1:
            raise ValueError("the dry fraction must be greater than zero and at most one")
        if self.kinetics not in {"linear", "enzyme"}:
            raise ValueError("kinetics must be 'linear' or 'enzyme'")
        for name in ("hydration_exponent", "reaction_rate_m_s", "enzyme_jmax_mol_m2_s"):
            value = getattr(self, name)
            if not np.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be a nonnegative finite value")
        if not np.isfinite(self.enzyme_km_mol_m3) or self.enzyme_km_mol_m3 <= 0:
            raise ValueError("the Michaelis constant must be a positive finite value")
        if not isinstance(self.electrons, Integral) or isinstance(self.electrons, bool) or self.electrons < 1:
            raise ValueError("electrons must be a positive integer")
        if not 0 <= self.faradaic_efficiency <= 1:
            raise ValueError("faradaic efficiency must be between zero and one")


@dataclass(frozen=True)
class TransportResult:
    """Fields and cumulative inventories sampled at the saved times.

    The two supplied quantities are net gains through the remote dermis faces.
    Inventories cover all mesh cells. Balance errors subtract the reconstructed
    inventory (initial inventory plus supply minus reaction) from the solution.
    """

    time_s: np.ndarray
    hydration: np.ndarray
    aqueous_levodopa_mol_m3: np.ndarray
    surface_mol_m3: np.ndarray
    current_a: np.ndarray
    water_inventory_m3: np.ndarray
    levodopa_inventory_mol: np.ndarray
    water_supplied_m3: np.ndarray
    levodopa_supplied_mol: np.ndarray
    levodopa_reacted_mol: np.ndarray
    water_balance_error_m3: np.ndarray
    levodopa_balance_error_mol: np.ndarray


@dataclass(frozen=True)
class _Network:
    matrix: csc_matrix
    supply: np.ndarray

    def influx(self, field: np.ndarray, remote: float) -> float:
        return float(self.supply @ (remote - field))


def _network(mesh: DeliveryMesh, mobility: np.ndarray, transfer: float | None) -> _Network:
    """Harmonic face conductance with optional interface resistance in series."""
    left, right = mesh.left, mesh.right
    resistance = mesh.left_distance_m / mobility[left] + mesh.right_distance_m / mobility[right]
    if transfer is not None:
        resistance[mesh.dermis_interface] += 1.0 / transfer
    conductance = mesh.area_m2 / resistance
    count = mesh.volume_m3.size
    supply = np.bincount(
        mesh.supply_cells,
        weights=mesh.supply_area_m2 * mobility[mesh.supply_cells] / mesh.supply_distance_m,
        minlength=count,
    )
    diagonal = (
        np.bincount(left, weights=conductance, minlength=count)
        + np.bincount(right, weights=conductance, minlength=count)
        + supply
    )
    rows = np.concatenate((np.arange(count), left, right))
    columns = np.concatenate((np.arange(count), right, left))
    entries = np.concatenate((diagonal, -conductance, -conductance))
    return _Network(coo_matrix((entries, (rows, columns)), shape=(count, count)).tocsc(), supply)


def _analyte_properties(
    mesh: DeliveryMesh, parameters: TransportParameters, hydration: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    region = mesh.region
    available = np.maximum(hydration, parameters.dry_fraction)
    partition = np.asarray(parameters.partition)[region]
    capacity_fraction = np.asarray(parameters.water_capacity)[region] * available * partition
    diffusivity = np.asarray(parameters.analyte_diffusivity_m2_s)[region]
    diffusivity = diffusivity * available**parameters.hydration_exponent
    return mesh.volume_m3 * capacity_fraction, capacity_fraction * diffusivity, partition


def _electrode(
    unrestricted: float, resistance: float, area: float, parameters: TransportParameters
) -> tuple[float, float]:
    """Return surface concentration and consumption rate (mol/s).

    ``resistance`` maps reaction molar flow to the decrease in aqueous surface
    concentration. It includes the diffusion half-cell and the implicit bulk
    response. Solve c_surface + resistance * rate(c_surface) = unrestricted.
    """
    if parameters.kinetics == "linear":
        rate_per_concentration = area * parameters.reaction_rate_m_s
        surface = unrestricted / (1.0 + resistance * rate_per_concentration)
        return surface, rate_per_concentration * surface

    maximum_rate = area * parameters.enzyme_jmax_mol_m2_s
    km = parameters.enzyme_km_mol_m3
    coefficient = km + resistance * maximum_rate - unrestricted
    discriminant = np.hypot(coefficient, 2.0 * np.sqrt(unrestricted * km))
    if coefficient > 0:
        surface = 2.0 * unrestricted * km / (coefficient + discriminant)
    else:
        surface = (discriminant - coefficient) / 2.0
    return surface, maximum_rate * (surface / (km + surface))


def _solve_analyte(
    mesh: DeliveryMesh,
    parameters: TransportParameters,
    network: _Network,
    mobility: np.ndarray,
    partition: np.ndarray,
    capacity_rate: np.ndarray,
    previous_rate: np.ndarray,
    remote: float,
) -> tuple[np.ndarray, float, float]:
    """Schur elimination of the zero-storage electrode boundary condition."""
    matrix = network.matrix + diags(capacity_rate, format="csc")
    right_hand_side = np.zeros((mesh.volume_m3.size, 2))
    right_hand_side[:, 0] = previous_rate + network.supply * remote
    cell = mesh.electrode_cell
    right_hand_side[cell, 1] = 1.0
    unrestricted, response = splu(matrix).solve(right_hand_side).T

    film = mesh.electrode_distance_m / (mesh.electrode_area_m2 * mobility[cell])
    resistance = partition[cell] * (film + response[cell])
    surface, rate = _electrode(partition[cell] * unrestricted[cell], resistance, mesh.electrode_area_m2, parameters)
    return unrestricted - rate * response, surface, rate


def _sample_times(duration_s: float, step_s: float, sample_s: float) -> np.ndarray:
    if not all(np.isfinite(value) and value > 0 for value in (duration_s, step_s, sample_s)):
        raise ValueError("duration, step, and sample interval must be positive finite values")
    interior = np.arange(0.0, duration_s, sample_s)
    if interior.size > 1 and duration_s - interior[-1] <= 2 * np.spacing(duration_s):
        interior = interior[:-1]
    return np.append(interior, duration_s)


def _inlet_activity(parameters: TransportParameters, inlet_mol_m3: float) -> float:
    if not np.isfinite(inlet_mol_m3) or inlet_mol_m3 < 0:
        raise ValueError("the inlet concentration must be a nonnegative finite value")
    return inlet_mol_m3 / parameters.partition[DERMIS]


def simulate_transport(
    mesh: DeliveryMesh,
    parameters: TransportParameters,
    *,
    inlet_mol_m3: float,
    duration_s: float,
    step_s: float,
    sample_s: float,
    prehydrated: bool = False,
) -> TransportResult:
    """Advance hydration and levodopa with conservative backward Euler steps.

    The dermis starts wet and at inlet concentration. Needle and backing start
    dry and analyte-free. The outer dermis faces remain wet at the inlet
    concentration. The prehydrated control instead starts the needle and backing
    wet while keeping both analyte-free. At each step the old analyte mass
    enters the right-hand side even as hydration changes the accessible
    capacity for the new state.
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
    capacity, _, partition = _analyte_properties(mesh, parameters, hydration)
    analyte_mass = capacity * activity

    shape = (times.size, mesh.volume_m3.size)
    hydration_log, analyte_log = np.empty(shape), np.empty(shape)
    hydration_log[0], analyte_log[0] = hydration, partition * activity
    surface_log, rate_log = np.zeros_like(times), np.zeros_like(times)
    water_inventory, analyte_inventory = np.empty_like(times), np.empty_like(times)
    water_inventory[0], analyte_inventory[0] = water_storage @ hydration, analyte_mass.sum()
    water_supplied, analyte_supplied, analyte_reacted = (np.zeros_like(times) for _ in range(3))

    water_step_s = 0.0
    for index in range(1, times.size):
        interval = times[index] - times[index - 1]
        substeps = int(np.ceil(interval / step_s))
        step = interval / substeps
        if step != water_step_s:
            water_capacity_rate = water_storage / step
            water_factor = splu(water_network.matrix + diags(water_capacity_rate, format="csc"))
            water_step_s = step

        supply_water = supply_analyte = reacted = 0.0
        for _ in range(substeps):
            hydration = water_factor.solve(water_capacity_rate * hydration + water_network.supply)
            capacity, mobility, _ = _analyte_properties(mesh, parameters, hydration)
            network = _network(mesh, mobility, parameters.analyte_interface_velocity_m_s)
            activity, surface, rate = _solve_analyte(
                mesh, parameters, network, mobility, partition, capacity / step, analyte_mass / step, remote
            )
            analyte_mass = capacity * activity
            supply_water += step * water_network.influx(hydration, 1.0)
            supply_analyte += step * network.influx(activity, remote)
            reacted += step * rate

        hydration_log[index], analyte_log[index] = hydration, partition * activity
        surface_log[index], rate_log[index] = surface, rate
        water_inventory[index], analyte_inventory[index] = water_storage @ hydration, analyte_mass.sum()
        water_supplied[index] = water_supplied[index - 1] + supply_water
        analyte_supplied[index] = analyte_supplied[index - 1] + supply_analyte
        analyte_reacted[index] = analyte_reacted[index - 1] + reacted

    current = FARADAY_C_MOL * parameters.electrons * parameters.faradaic_efficiency * rate_log
    return TransportResult(
        time_s=times,
        hydration=hydration_log,
        aqueous_levodopa_mol_m3=analyte_log,
        surface_mol_m3=surface_log,
        current_a=current,
        water_inventory_m3=water_inventory,
        levodopa_inventory_mol=analyte_inventory,
        water_supplied_m3=water_supplied,
        levodopa_supplied_mol=analyte_supplied,
        levodopa_reacted_mol=analyte_reacted,
        water_balance_error_m3=water_inventory - water_inventory[0] - water_supplied,
        levodopa_balance_error_mol=analyte_inventory - analyte_inventory[0] - analyte_supplied + analyte_reacted,
    )


def steady_current_a(mesh: DeliveryMesh, parameters: TransportParameters, inlet_mol_m3: float) -> float:
    """Steady electrode current for the fully hydrated device."""
    remote = _inlet_activity(parameters, inlet_mol_m3)
    wet = np.ones(mesh.volume_m3.size)
    _, mobility, partition = _analyte_properties(mesh, parameters, wet)
    network = _network(mesh, mobility, parameters.analyte_interface_velocity_m_s)
    zero = np.zeros_like(wet)
    _, _, rate = _solve_analyte(mesh, parameters, network, mobility, partition, zero, zero, remote)
    return FARADAY_C_MOL * parameters.electrons * parameters.faradaic_efficiency * rate
