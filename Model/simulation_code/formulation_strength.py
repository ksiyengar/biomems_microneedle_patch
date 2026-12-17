"""Independent elastic buckling screen for a tapered microneedle."""

from dataclasses import dataclass
from math import atan2, cos, isfinite, pi

from scipy.integrate import quad
from scipy.optimize import brentq


@dataclass(frozen=True)
class BucklingScreen:
    """Bounds on the ideal Euler load of one needle, in millinewtons."""

    lower_bound_mn: float
    estimate_upper_bound_mn: float
    base_cylinder_upper_bound_mn: float
    ideal_critical_mn: float | None
    insertion_force_mn: float | None
    screen_status: str


def buckling_screen(
    *,
    needle_length_um: float,
    base_diameter_um: float,
    tip_diameter_um: float,
    elastic_modulus_mpa: float,
    effective_length_factor: float = 2.0,
    insertion_force_mn: float | None = None,
) -> BucklingScreen:
    """Bound the critical load of a solid, linearly tapered circular post.

    The tip and base cylinders bracket the tapered beam for the same ideal
    restraints because bending stiffness is monotone along the shaft. For a
    clamped base and free tip (K=2), the uniform cantilever buckling mode gives
    a tighter Rayleigh upper bound with taper-weighted section stiffness. The
    same fixed-free case also admits the exact ideal beam load for a linear
    taper. Other effective length factors use the cylinder bounds.

    Compare only with a measured compressive force per needle and a modulus
    for the material state at insertion. This is a linear elastic screen and
    does not cover fracture, local crushing, or imperfections.
    """
    for name, value in (
        ("needle length", needle_length_um),
        ("base diameter", base_diameter_um),
        ("elastic modulus", elastic_modulus_mpa),
        ("effective length factor", effective_length_factor),
    ):
        if not isfinite(value) or value <= 0:
            raise ValueError(f"The {name} must be positive and finite.")
    if not isfinite(tip_diameter_um) or not 0 <= tip_diameter_um <= base_diameter_um:
        raise ValueError("The tip diameter must be finite and between zero and the base diameter.")
    if insertion_force_mn is not None and (not isfinite(insertion_force_mn) or insertion_force_mn < 0):
        raise ValueError("The per-needle insertion force must be finite and nonnegative.")

    base_diameter_m = base_diameter_um * 1e-6
    effective_length_m = effective_length_factor * needle_length_um * 1e-6
    modulus_pa = elastic_modulus_mpa * 1e6
    base_second_moment_m4 = pi * base_diameter_m**4 / 64.0
    base_upper = 1e3 * pi**2 * modulus_pa * base_second_moment_m4 / effective_length_m**2
    diameter_ratio = tip_diameter_um / base_diameter_um
    lower = base_upper * diameter_ratio**4
    upper = base_upper
    ideal_critical = None
    if effective_length_factor == 2:
        taper = 1 - diameter_ratio
        weighted_stiffness, _ = quad(
            lambda x: 2 * (1 - taper * x)**4 * cos(pi * x / 2)**2, 0, 1,
        )
        upper = base_upper * weighted_stiffness
        # Substituting inverse diameter in (EI*w'')' + P*w' = 0 gives
        # tan(theta) = -theta*ratio/(1-ratio) for the first fixed-free mode.
        theta = brentq(lambda angle: angle + atan2(angle * diameter_ratio, taper) - pi, pi / 2, pi)
        ideal_critical = base_upper * (2 * diameter_ratio * theta / pi)**2

    screening_lower = lower if ideal_critical is None else ideal_critical
    screening_upper = upper if ideal_critical is None else ideal_critical

    if insertion_force_mn is None:
        status = "insertion_force_unavailable"
    elif insertion_force_mn > screening_upper:
        status = "above_ideal_bound"
    elif insertion_force_mn < screening_lower:
        status = "below_ideal_bound"
    else:
        status = "indeterminate"

    return BucklingScreen(lower, upper, base_upper, ideal_critical, insertion_force_mn, status)
