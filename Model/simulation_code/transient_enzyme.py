"""Dynamic enzyme boundary on the original uniform, hydrated Fickian path.

The x-axis runs from the donor to the electrode. All solver inputs and outputs
are SI. Current is the magnitude of the ideal one-pass collection signal.
See Lecture 13, printed slide 22, and the derivation in the results folder.
"""
from dataclasses import dataclass
from math import isfinite, sqrt

import numpy as np
from scipy.linalg import cho_solve_banded

from formulation_transport import _step_factor
from delivery_solver import FARADAY_C_MOL


@dataclass(frozen=True)
class Electrode:
    km: float                       # mol/m^3
    jmax: float                     # mol/(m^2 s)
    tau: float                      # s. Zero selects quasi-steady (QSS)
    alpha: float = 0.5              # kcat / (koff + kcat)
    area: float = 1e-6              # m^2
    electrons: int = 2
    efficiency: float = 1.

    def __post_init__(self):
        args = [self.km, self.jmax, self.tau, self.alpha, self.area, self.efficiency]
        if (not all(map(isfinite, args)) or min(self.km, self.jmax, self.area) <= 0
                or self.tau < 0 or not 0 < self.alpha <= 1
                or not 0 <= self.efficiency <= 1 or self.electrons < 1):
            raise ValueError('Invalid electrode parameters')

    @property
    def kon(self):
        return 1. / (self.km * self.tau)

    @property
    def kcat(self):
        return self.alpha / self.tau

    @property
    def koff(self):
        return (1. - self.alpha) / self.tau

    @property
    def sites(self):
        # The quasi-steady model has no tracked bound inventory.
        return self.jmax * self.tau / self.alpha

    @property
    def current_per_flux(self):
        return self.electrons * FARADAY_C_MOL * self.efficiency * self.area

    def boundary(self, last_free, resistance, old, dt):
        """Eliminate the unknown flux from an implicit gel + electrode step.

        last_free is the last gel concentration with zero flux this step.
        cs = last_free - resistance * Jin, with a half-cell contribution
        plus the response of all gel cells. A zero resistance clamps cs.
        Occupancy theta = b/bm. Solve the rational flux law using the
        nonnegative root of p*cs^2 + B*cs - C = 0, avoiding cancellation.
        """
        if self.tau:
            a, p = 1 + dt / self.tau, dt * self.kon
            m = self.sites * self.kon * (1 + dt * self.kcat - old)
            d = self.sites * self.koff * old
        else:
            a, p, m, d = self.km, 1., self.jmax, 0.
        B = a + resistance*m - p*last_free
        C = a*last_free + resistance*d
        disc = sqrt(B*B + 4*p*C)
        cs = 2*C/(B+disc) if B >= 0 else (disc-B)/(2*p)
        theta = (old + p*cs)/(a+p*cs) if self.tau else cs/(self.km+cs)
        # Net uptake includes reversible binding. Only turnover yields current.
        jin = (m*cs - d)/(a + p*cs)
        return cs, theta, jin, self.jmax*theta


@dataclass
class Trace:
    t: np.ndarray
    inlet: np.ndarray
    cs: np.ndarray
    theta: np.ndarray
    jin: np.ndarray
    jcat: np.ndarray
    gel: np.ndarray
    bound: np.ndarray
    net_donor: np.ndarray
    consumed: np.ndarray
    residual: np.ndarray
    current: np.ndarray
    relative_mass_error: float
    surface_residual: float
    min_gel_concentration: float


def simulate(electrode, length, D, cells, dt, t, donor, wetting=0.):
    """Conservative, fully implicit finite-volume diffusion and surface reaction.

    t is a uniform grid starting at zero, donor is prescribed on that grid.
    An optional grid-aligned wetting delay blocks the entire path, while the
    external trace keeps advancing, matching formulation_transport.py.
    """
    t, donor = np.asarray(t, float), np.asarray(donor, float)
    if (min(length, D, cells, dt) <= 0 or not np.isfinite([length, D, dt, wetting]).all()
            or wetting < 0 or not np.isclose(wetting/dt, round(wetting/dt))
            or t.size < 2 or t.ndim != 1 or donor.shape != t.shape or t[0] != 0
            or not np.allclose(np.diff(t), dt) or not np.isfinite(donor).all()
            or np.min(donor) < 0):
        raise ValueError('Check path parameters, time grid, wetting gate and donor')
    dx = length/cells
    g = np.full(cells+1, D/dx)
    g[0] *= 2
    g[-1] = 0.
    factor = (_step_factor(g, dt/dx), True)
    rhs = np.zeros(cells)
    rhs[-1] = dt/dx
    w = cho_solve_banded(factor, rhs, check_finite=False)
    R = float(w[-1]) + dx/(2*D)
    c = np.zeros(cells)
    cs, theta, jin, jcat, gel, net, consumed = np.zeros((7, len(t)))
    minimum = 0.
    for i in range(round(wetting/dt)+1, len(t)):
        rhs = c.copy()
        rhs[0] += dt/dx * g[0] * donor[i]
        v = cho_solve_banded(factor, rhs, check_finite=False)
        cs[i], theta[i], jin[i], jcat[i] = electrode.boundary(float(v[-1]), R, float(theta[i-1]), dt)
        c = v - w*jin[i]
        minimum = min(minimum, c.min())
        gel[i] = dx*c.sum()
        net[i] = net[i-1] + dt*g[0]*(donor[i]-c[0])
        consumed[i] = consumed[i-1] + dt*jcat[i]
    bound = electrode.sites*theta
    residual = gel + bound + consumed - net
    current = electrode.current_per_flux*jcat
    norm = max(abs(net).max(), 1e-30)
    err = abs(residual).max()/norm
    surf_err = np.max(abs(np.diff(bound)/dt + jcat[1:] - jin[1:])) / electrode.jmax
    if (not np.isfinite([err, surf_err, minimum, current.max()]).all()
            or err > 1e-7 or surf_err > 1e-10 or min(minimum, cs.min(), theta.min()) < -1e-14
            or theta.max() > 1+1e-12):
        raise ArithmeticError(f'Unphysical state or mass balance: {minimum=}, {err=}, {surf_err=}')
    return Trace(t, donor, cs, theta, jin, jcat, gel, bound, net, consumed, residual, current,
                 float(err), float(surf_err), float(minimum))
