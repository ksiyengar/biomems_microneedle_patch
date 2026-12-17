"""Reproduce a conditional mechanical screen of the proposed 37-needle patch.

Run with Python 3.9+ and no third-party packages. All results are written
beside this file. See README.md for assumptions and intended use.
"""
from csv import DictWriter
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from itertools import product
from math import atan2, isclose, pi, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
N = 37
TARGET = 2.0  # design assumption on ideal buckling only


@dataclass(frozen=True)
class Case:
    height_um: float = 600
    base_diameter_um: float = 400
    tip_diameter_um: float = 10
    pitch_um: float = 700
    dry_E_GPa: float = 1
    mean_force_mN: float = 50   # array force divided by 37
    peak_to_mean: float = 1.0   # scenario for the most loaded post


@lru_cache(maxsize=None)
def angle(r):
    """First fixed-free mode for a linear taper with diameter ratio r."""
    if not 0 < r <= 1:
        raise ValueError("tip/base ratio must lie in (0,1]")
    lo, hi = pi / 2, pi
    for _ in range(60):
        mid = (lo + hi) / 2
        if mid + atan2(mid*r, 1-r) < pi:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def evaluate(c):
    """Critical force in SI, then convert to units in each column."""
    if min(asdict(c).values()) <= 0 or c.pitch_um <= c.base_diameter_um:
        raise ValueError("Inputs must be positive and dry bases separated.")
    if not 1 <= c.peak_to_mean <= N:
        raise ValueError("Peak/mean force must lie in [1,37].")
    L, B, d = (v*1e-6 for v in (c.height_um, c.base_diameter_um, c.tip_diameter_um))
    r = d/B
    E = c.dry_E_GPa*1e9
    Ib = pi*B**4/64
    P = E*Ib*(r*angle(r)/L)**2
    F = c.mean_force_mN*c.peak_to_mean*1e-3
    cap_pressure = 4*F/(pi*d*d)  # only if ALL force passes through a flat cap
    return dict(
        **asdict(c),
        needle_count=N,
        array_applied_N=N*c.mean_force_mN*1e-3,
        peak_force_mN=F*1e3,
        ideal_Pcr_mN=P*1e3,
        buckling_ratio=P/F,
        target_ratio=TARGET,
        E_min_for_target_GPa=c.dry_E_GPa*TARGET*F/P,
        meets_ideal_buckling_target=int(P/F >= TARGET),
        nominal_cap_pressure_MPa=cap_pressure*1e-6,
        nominal_cap_pressure_over_E=cap_pressure/E,
        dry_gap_um=c.pitch_um-c.base_diameter_um,
        diameter_ratio_at_contact=c.pitch_um/c.base_diameter_um,
    )


def literature_load(d):
    """Sensitivity only. Chord joining cited endpoint means, no extrapolation."""
    if not 5 <= d <= 37:
        raise ValueError("Tip must lie between 5 and 37 micrometres.")
    return 20 + (167-20)*(d-5)/(37-5)


def comparison():
    ref = Case()
    changes = {
        'Proposed geometry': {},
        'Shorter': {'height_um':500},
        'Longer': {'height_um':700},
        'Narrower': {'base_diameter_um':300},
        'Wider': {'base_diameter_um':500},
        'Sharper': {'tip_diameter_um':5},
        'Blunter': {'tip_diameter_um':20},
        'Smaller pitch': {'pitch_um':600},
        'Larger pitch': {'pitch_um':800},
        'Half modulus': {'dry_E_GPa':0.5},
        'Double modulus': {'dry_E_GPa':2},
        'Lower load': {'mean_force_mN':20},
        'Higher load': {'mean_force_mN':100},
        'Unequal load': {'peak_to_mean':1.5},
    }
    for name, change in changes.items():
        yield dict(case=name, **evaluate(replace(ref, **change)))
    for d in [10,20]:
        case = replace(ref, tip_diameter_um=d, mean_force_mN=literature_load(d))
        yield dict(case=f'Tip-dependent scenario {d} um', **evaluate(case))


def sweep():
    for inputs in product([500,600,700], [300,400,500], [5,10,15,20,24,37],
                          [600,700,800], [0.1,0.5,1,2,5], [20,50,100,167],
                          [1,1.5]):
        yield evaluate(Case(*inputs))


def end_residual(lam, r, n):
    """Independent RK4 integration of z''=−lam*z/q^4, x in [0,1].

    z is the lateral offset of a given cross-section from the load line.
    At the clamp use z=1, z'=0. At the free tip z must vanish.
    """
    h = 1/n
    z, v = 1., 0.
    for j in range(n):
        q = 1-(1-r)*j*h
        qm, qe = q-(1-r)*h/2, q-(1-r)*h
        k1, a1 = v, -lam*z/q**4
        k2, a2 = v+h*a1/2, -lam*(z+h*k1/2)/qm**4
        k3, a3 = v+h*a2/2, -lam*(z+h*k2/2)/qm**4
        k4, a4 = v+h*a3, -lam*(z+h*k3)/qe**4
        z += (h/6)*(k1+2*k2+2*k3+k4)
        v += (h/6)*(a1+2*a2+2*a3+a4)
    return z


def verify():
    ref = Case()
    p = evaluate(ref)['ideal_Pcr_mN']
    def critical(**kw):
        return evaluate(replace(ref, **kw))['ideal_Pcr_mN']
    assert isclose(critical(dry_E_GPa=2), 2*p)
    assert isclose(critical(height_um=1200), p/4)
    assert isclose(critical(pitch_um=800), p)
    assert isclose(critical(mean_force_mN=20), p)
    assert isclose(critical(tip_diameter_um=400),
                   pi**2*1e9*(pi*(400e-6)**4/64)/(2*600e-6)**2*1e3)
    for c in [ref, replace(ref, tip_diameter_um=20)]:
        # Start from a dimensional analytical result and obtain the
        # dimensionless eigenvalue independently by numerical shooting.
        r = c.tip_diameter_um/c.base_diameter_um
        P = evaluate(c)['ideal_Pcr_mN']
        scale = c.dry_E_GPa*1e9*pi*(c.base_diameter_um*1e-6)**4/64
        scale /= (c.height_um*1e-6)**2
        for n in [256,1024,4096]:
            lo, hi = 0., (1.5*pi*r)**2
            assert end_residual(hi, r, n)<0
            for _ in range(44):
                mid = (lo+hi)/2
                if end_residual(mid, r, n)>0:
                    lo=mid
                else:
                    hi=mid
            shot = scale*(lo+hi)/2*1e3
            err = abs(shot/P-1)
            if n == 4096:
                assert err < 1e-7
            yield dict(tip_diameter_um=c.tip_diameter_um, intervals=n,
                       analytic_mN=P, numerical_mN=shot, relative_error=err)


def write(name, rows):
    rows = list(rows)
    with (HERE/name).open("w", newline="", encoding="utf-8") as f:
        w = DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for row in rows:
            w.writerow({k:format(v,'.12g') if isinstance(v,float) else v
                        for k,v in row.items()})
    print(name,len(rows),'rows')


if __name__ == "__main__":
    write("verification.csv", verify())
    write("comparison.csv", comparison())
    write("sweep.csv", sweep())
