"""Run a uniform 1D diffusion path with zero or finite enzyme response time."""
import csv
from dataclasses import asdict
import itertools
import json
from pathlib import Path

import numpy as np

from transient_enzyme import Electrode, simulate

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'results' / 'transient_enzyme'
GEL = json.loads((HERE/'formulation_config.json').read_text())
CHEM = json.loads((HERE/'delivery_config.json').read_text())['transport']
KNOTS = [0, 30, 75, 80, 110, 155, 215]
FRACTION = [0, 1, 0, 0, 1, 0, 0]
TAUS = [0, 1, 10, 60]
BASE = GEL['baseline']
H = next(x['length_um'] for x in GEL['needle_designs'] if x['name']==BASE['needle_design'])
D_REF = next(x['diffusivity_m2_s'] for x in GEL['materials'] if x['name']==BASE['material'])
L_REF = (H + BASE['backing_thickness_um'])*1e-6
N, DT = GEL['run']['cells'], GEL['run']['step_s']


def sensor(tau, alpha=.5):
    return Electrode(CHEM['enzyme_km_mol_m3'], CHEM['enzyme_jmax_mol_m2_s'], tau, alpha,
                     GEL['electrode']['active_area_mm2']*1e-6,
                     CHEM['electrons'], CHEM['faradaic_efficiency'])


def write_table(filename, records):
    with filename.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=records[0].keys())
        w.writeheader()
        w.writerows(records)


def run_pulses(e, length=L_REF, D=D_REF, peak=10, n=N, dt=DT):
    t = np.arange(0, KNOTS[-1]*60 + dt/2, dt)
    donor = peak*1e-3*np.interp(t/60, KNOTS, FRACTION)
    return simulate(e, length, D, n, dt, t, donor)


def metrics(a):
    t, i = a.t / 60, a.current*1e9
    j = int(np.searchsorted(t, 80.))
    p1, p2 = np.argmax(i[:j]), j+np.argmax(i[j:])
    threshold = .1*i[p2]
    high = np.flatnonzero((t >= 155) & (i > threshold))
    recovery = 0.
    if high.size:
        k = high[-1]
        if k == len(t)-1:
            raise RuntimeError('Extend the blank interval to estimate recovery')
        recovery = t[k] + (t[k+1]-t[k])*(i[k]-threshold)/(i[k]-i[k+1])-155.
    return dict(peak1_nA=i[p1], lag1_min=t[p1]-30, carryover_pct_peak1=100*i[j]/i[p1],
                peak2_nA=i[p2], lag2_min=t[p2]-110, recovery_after_155_min=recovery,
                max_occupancy=a.theta.max(), max_surface_uM=a.cs.max()*1e3,
                relative_mass_error=a.relative_mass_error, surface_error_div_jmax=a.surface_residual,
                min_gel_mol_m3=a.min_gel_concentration)


def trace_rows(ident, a):
    vals = np.column_stack((a.t/60, a.inlet*1e3, a.cs*1e3, a.theta, a.current*1e9,
                            a.jin, a.jcat, a.gel, a.bound, a.net_donor, a.consumed, a.residual))
    return ([ident, *[f'{v:.11g}' for v in row]] for row in vals[::round(10/DT)])


def main():
    path = OUT/'slab'
    path.mkdir(exist_ok=True, parents=True)
    parameters = []
    for tau, alpha in [(t,.5) for t in TAUS] + [(10,.2), (10,.8)]:
        e = sensor(tau, alpha)
        parameters.append(dict(tau0_s=tau, alpha=alpha if tau else None, KM_mol_m3=e.km,
            Jmax_mol_m2_s=e.jmax, kon_m3_mol_s=e.kon if tau else None,
            koff_per_s=e.koff if tau else None, kcat_per_s=e.kcat if tau else None,
            sites_mol_m2=e.sites if tau else None))
    write_table(OUT/'kinetics.csv', parameters)
    cases, startup = [], []
    with (path/'traces.csv').open('w', newline='', encoding='utf-8') as file:
        out = csv.writer(file)
        out.writerow(['case','time_min','donor_uM','surface_uM','occupancy','current_magnitude_nA',
                      'net_uptake_mol_m2_s','catalysis_mol_m2_s','gel_mol_m2','bound_mol_m2',
                      'net_donor_mol_m2','consumed_mol_m2','balance_mol_m2'])
        Ds = [x['diffusivity_m2_s'] for x in GEL['materials']]
        sweep = list(itertools.product([100,200], Ds, [2,10], TAUS, [.5]))
        sweep += [(200,D_REF,10,10,alpha) for alpha in (.2,.8)]
        for back, D, peak, tau, alpha in sweep:
            length = (H+back)*1e-6
            ident = f'b{back}_D{D:.0e}_c{peak}_t{tau}_a{alpha:g}'
            e = sensor(tau,alpha)
            result = run_pulses(e, length, D, peak)
            cases.append(dict(case=ident, needle_um=H, backing_um=back, D_m2_s=D,
                peak_input_uM=peak, model='transient' if tau else 'qss', tau0_s=tau,
                alpha=alpha if tau else None, **metrics(result)))
            out.writerows(trace_rows(ident, result))
        # Matched conditions for the original C014 ideal-sink result. No
        # second pulse, wetting delay is a gate and no signal precedes it.
        clock, level = np.array(GEL['source_profile_min_uM']).T
        t = np.arange(0, clock[-1]*60+DT/2, DT)
        c = 1e-3*np.interp(t/60,clock,level)
        wetting = BASE['wetting_delay_min']*60
        for tau in TAUS:
            a = simulate(sensor(tau), L_REF, D_REF, N, DT, t, c, wetting)
            if np.any(a.current[t <= wetting] != 0):
                raise ArithmeticError('Wetting gate failure')
            ident = f'startup_t{tau}'
            pick = np.arange(0, len(t), round(GEL['run']['sample_s']/DT))
            k = pick[np.argmax(a.current[pick])]
            startup.append(dict(case=ident, tau0_s=tau, wetting_s=wetting,
                peak_nA=a.current[k]*1e9, lag_s=t[k]-clock[level.argmax()]*60,
                relative_mass_error=a.relative_mass_error))
            out.writerows(trace_rows(ident,a))
    write_table(path/'cases.csv', cases)
    write_table(path/'startup.csv', startup)
    meta = dict(cases=len(cases), separate_startup_cases=len(startup),
                electrode_example_SI=asdict(sensor(10)), time_min=KNOTS, fraction=FRACTION,
                setup='Uniform hydrated gel. Zero initial levodopa and occupied sites. First and second peaks at donor minutes 30 and 110.',
                startup='Separate single pulse with wetting gate, C014 geometry, samples at 10 s.',
                grid_cells=N, step_s=DT, trace_s=10, input=GEL,
                scope='Illustrative parameters. No measured blend or electrode rate constants. QSS tracks no bound inventory.')
    (path/'setup.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(len(cases),'two-pulse cases and',len(startup),'startup cases')
    print('Maximum relative mass residual',max(x['relative_mass_error'] for x in cases))


if __name__ == '__main__':
    main()
