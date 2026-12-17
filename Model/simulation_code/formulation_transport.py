"""One-dimensional diffusion through an equivalent gel slab to an electrode."""

from dataclasses import dataclass
from numbers import Integral

import numpy as np
from scipy.linalg import cho_solve_banded, cholesky_banded

from delivery_solver import FARADAY_C_MOL, _sample_times


@dataclass(frozen=True)
class FormulationTransportResult:
    """Saved response and per-area inventories, all in SI units.

    Net inlet is signed so levodopa can diffuse back to the skin. Electrode
    flux and cumulative electrode uptake are positive toward the electrode.
    """

    time_s: np.ndarray
    skin_concentration_mol_m3: np.ndarray
    electrode_flux_mol_m2_s: np.ndarray
    current_a: np.ndarray
    gel_inventory_mol_m2: np.ndarray
    net_inlet_mol_m2: np.ndarray
    electrode_uptake_mol_m2: np.ndarray
    mass_balance_error_mol_m2: np.ndarray
    cell_positions_m: np.ndarray
    gel_concentration_mol_m3: np.ndarray


def _positive(value: float, name: str) -> None:
    if not np.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be positive and finite")


def _reaction_resistance(electrode_rate_m_s: float | None) -> float:
    if electrode_rate_m_s is None:
        return 0.0
    _positive(electrode_rate_m_s, "electrode_rate_m_s")
    return 1.0 / electrode_rate_m_s


def steady_electrode_flux_mol_m2_s(
    path_length_m: float,
    diffusivity_m2_s: float,
    skin_concentration_mol_m3: float,
    electrode_rate_m_s: float | None = None,
) -> float:
    """Steady flux under a constant donor, with gel and reaction in series."""
    _positive(path_length_m, "path_length_m")
    _positive(diffusivity_m2_s, "diffusivity_m2_s")
    if not np.isfinite(skin_concentration_mol_m3) or skin_concentration_mol_m3 < 0:
        raise ValueError("skin_concentration_mol_m3 must be finite and nonnegative")
    resistance = path_length_m / diffusivity_m2_s + _reaction_resistance(electrode_rate_m_s)
    return skin_concentration_mol_m3 / resistance


def _step_factor(conductance: np.ndarray, step_over_width: float) -> np.ndarray:
    """Factor the symmetric tridiagonal backward-Euler matrix in banded form."""
    band = np.zeros((2, conductance.size - 1))
    band[0] = 1 + step_over_width * (conductance[:-1] + conductance[1:])
    band[1, :-1] = -step_over_width * conductance[1:-1]
    return cholesky_banded(band, lower=True, check_finite=False)


def simulate_formulation_transport(
    *,
    path_length_m: float,
    diffusivity_m2_s: float,
    wetting_delay_s: float,
    source_time_s: np.ndarray,
    source_concentration_mol_m3: np.ndarray,
    duration_s: float,
    step_s: float,
    sample_s: float,
    cells: int = 64,
    active_area_m2: float = 1e-6,
    electrons: int = 2,
    faradaic_efficiency: float = 1.0,
    electrode_rate_m_s: float | None = None,
) -> FormulationTransportResult:
    """Integrate Fickian transport in an initially analyte-free gel.

    The donor follows a piecewise-linear time trace, held at the nearest
    endpoint outside the supplied times. Wetting gates transport rather than
    shifting the donor trace. After wetting, the donor face is at the specified
    skin concentration. The electrode is a perfect sink by default, or consumes
    at a finite first-order surface rate when a rate is supplied. The gel is
    represented by equal control volumes with conservative face fluxes.
    """
    _positive(path_length_m, "path_length_m")
    _positive(diffusivity_m2_s, "diffusivity_m2_s")
    _positive(active_area_m2, "active_area_m2")
    if not np.isfinite(wetting_delay_s) or wetting_delay_s < 0:
        raise ValueError("wetting_delay_s must be finite and nonnegative")
    if isinstance(cells, bool) or not isinstance(cells, Integral) or cells < 1:
        raise ValueError("cells must be a positive integer")
    if isinstance(electrons, bool) or not isinstance(electrons, Integral) or electrons < 1:
        raise ValueError("electrons must be a positive integer")
    if not np.isfinite(faradaic_efficiency) or not 0 <= faradaic_efficiency <= 1:
        raise ValueError("faradaic_efficiency must be between zero and one")

    source_time = np.asarray(source_time_s, dtype=float)
    source_concentration = np.asarray(source_concentration_mol_m3, dtype=float)
    if (source_time.ndim != 1 or source_time.size == 0
            or not np.all(np.isfinite(source_time)) or not np.all(np.diff(source_time) > 0)):
        raise ValueError("source times must be finite and strictly increasing")
    if (source_concentration.shape != source_time.shape
            or not np.all(np.isfinite(source_concentration) & (source_concentration >= 0))):
        raise ValueError("each source time needs one finite, nonnegative concentration")

    times = _sample_times(duration_s, step_s, sample_s)
    skin = np.interp(times, source_time, source_concentration)
    width = path_length_m / cells
    conductance = np.full(cells + 1, diffusivity_m2_s / width)
    conductance[0] *= 2.0
    conductance[-1] = 1.0 / (width / (2 * diffusivity_m2_s) + _reaction_resistance(electrode_rate_m_s))
    endpoints = np.unique(np.concatenate((
        times[times > wetting_delay_s],
        source_time[(source_time > wetting_delay_s) & (source_time < duration_s)],
    )))

    gel = np.zeros((times.size, cells))
    concentration = np.zeros(cells)
    flux, inlet, uptake = (np.zeros_like(times) for _ in range(3))
    total_inlet = total_uptake = 0.0
    previous_step = 0.0
    start = wetting_delay_s
    for stop in endpoints:
        interval = stop - start
        steps = int(np.ceil(interval / step_s))
        step = interval / steps
        step_over_width = step / width
        if step != previous_step:
            factor = _step_factor(conductance, step_over_width)
            previous_step = step
        sub_times = np.linspace(start, stop, num=steps + 1)[1:]
        for donor in np.interp(sub_times, source_time, source_concentration):
            rhs = concentration.copy()
            rhs[0] += step_over_width * conductance[0] * donor
            concentration = cho_solve_banded((factor, True), rhs, check_finite=False)
            outlet_flux = conductance[-1] * concentration[-1]
            total_inlet += step * conductance[0] * (donor - concentration[0])
            total_uptake += step * outlet_flux

        index = np.searchsorted(times, stop)
        if index < times.size and times[index] == stop:
            gel[index] = concentration
            flux[index], inlet[index], uptake[index] = outlet_flux, total_inlet, total_uptake
        start = stop

    inventory = width * np.sum(gel, axis=1)
    return FormulationTransportResult(
        time_s=times,
        skin_concentration_mol_m3=skin,
        electrode_flux_mol_m2_s=flux,
        current_a=electrons * FARADAY_C_MOL * faradaic_efficiency * active_area_m2 * flux,
        gel_inventory_mol_m2=inventory,
        net_inlet_mol_m2=inlet,
        electrode_uptake_mol_m2=uptake,
        mass_balance_error_mol_m2=inventory - inlet + uptake,
        cell_positions_m=(np.arange(cells) + 0.5) * width,
        gel_concentration_mol_m3=gel,
    )
