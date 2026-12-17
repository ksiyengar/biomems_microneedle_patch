"""Prehydrated 37-needle comparison with mass-conserving transient enzyme kinetics.

Run .venv/bin/python simulate_array_enzyme.py from simulation_code.
Reuses the archived pulse network, wetting geometry and matched-area convention.
The proposed geometry rescales the 37 centers of the STEP master. Binding
times and site loadings are illustrative sensitivities at fixed KM and Jmax.
"""
from dataclasses import asdict, replace
from pathlib import Path
import csv
import json

import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import splu

from array_geometry import build_array_mesh, read_array_cad
from array_transport import _current_per_flow, _electrode_law, steady_array_current_a
from compare_sensor_locations import direct_coating, sparse_film
from delivery_solver import TransportParameters, _analyte_properties, _network, _inlet_activity
from simulate_array_pulses import KNOTS, FRACTION

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'results' / 'transient_enzyme' / 'array'
ARCHIVE = HERE.parent / 'results' / 'array_pulses' / 'location_cases.csv'
COLUMNS = ['time_min', 'donor_uM', 'current_magnitude_nA', 'pct_steady_at_peak_input',
           'needle_backing_inventory_pmol', 'mean_electrode_surface_nM', 'mean_occupancy',
           'bound_pmol', 'net_uptake_pmol_s', 'catalysis_pmol_s', 'dermis_inventory_pmol',
           'cumulative_net_input_pmol', 'cumulative_catalysis_pmol', 'balance_error_pmol']


def write_rows(filename, rows):
    with (OUT / filename).open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def pulse(mesh, par, peak, dt, tau, alpha):
    """Use tau=0 for the zero-storage Michaelis-Menten control, otherwise tau>0 s."""
    if par.kinetics != 'enzyme' or tau < 0 or not 0 < alpha <= 1 or dt <= 0 or peak <= 0:
        raise ValueError('Expected enzyme kinetics, tau >= 0, 0 < alpha <= 1, dt and peak > 0')
    t = np.arange(0, 60 * KNOTS[-1] + dt/2, dt) / 60
    if not np.allclose(np.asarray(KNOTS)*60/dt, np.rint(np.asarray(KNOTS)*60/dt)):
        raise ValueError('Time step must resolve each pulse knot exactly')
    donor = peak * np.interp(t, KNOTS, FRACTION)
    x = np.zeros_like(mesh.volume_m3)
    capacity, mobility, partition = _analyte_properties(mesh, par, np.ones_like(x))
    net = _network(mesh, mobility, par.analyte_interface_velocity_m_s)
    law = _electrode_law(mesh, par, mobility, partition)
    idx, R, V, km = law.cells, law.film, law.capacity_or_rate, law.km
    if np.unique(idx).size != idx.size:
        raise ValueError('Expected one reactive face per electrode-adjacent cell')
    weights = mesh.electrode_area_m2 / mesh.electrode_area_m2.sum()
    wet_gel = mesh.region != 0
    scale = _inlet_activity(par, peak*1e-3) / peak
    held = steady_array_current_a(mesh, par, peak*1e-3)*1e9
    M = net.matrix + diags(capacity/dt, format='csc')
    # theta is the fraction of occupied sites. V is maximum flow per face
    # [mol/s]. B is the face's site loading [mol] and R its film resistance
    # [(mol/m3)/(mol/s)]. The sparse planar coverage is already included in V.
    B = V*tau/alpha
    theta = np.zeros_like(V)
    # Eliminate the backward-Euler update of theta to obtain the transient
    # net flow q=(m*s-d)/(a+p*s) at aqueous surface concentration s.
    # Here q = B*(theta_new-theta_old)/dt + V*theta_new. QSS sets B=0.
    if tau:
        h = dt/tau
        a, p = 1+h, h/km
        m0, d0 = V*(1+alpha*h)/(alpha*km), V*(1-alpha)/alpha
    else:
        a, p, m0 = 1., 1/km, V/km
    # Fixed zero-substrate tangent is only a preconditioner. Evaluate the
    # nonlinear surface law and check the full sparse residual every step.
    tangent = np.zeros_like(x)
    tangent[idx] = law.partition * m0 / (a + R*m0)
    factor = splu(M + diags(tangent, format='csc'))
    traces = np.zeros((t.size, len(COLUMNS)))
    traces[:, 0], traces[:, 1] = t, donor
    supply = product = max_theta = max_face_error = max_resid = 0.
    max_iter = 0
    for i in range(1, t.size):
        remote = donor[i]*scale
        rhs = (capacity/dt)*x + net.supply*remote
        rhs_scale = np.max(np.abs(rhs))
        if tau:
            m, d = m0 - V*theta/(alpha*km), d0*theta
        else:
            m, d = m0, 0.
        y = factor.solve(rhs)
        for count in range(1, 25):
            # Solve s + R*q(s) = bulk. Stable positive root of p*s^2 + u*s - v.
            bulk = law.partition*y[idx]
            u, v = a + R*m - p*bulk, a*bulk + R*d
            root = np.sqrt(u*u + 4*p*v)
            s = np.where(u >= 0, (2*v)/(u+root), (root-u)/(2*p))
            q = (m*s-d)/(a+p*s)
            residual = rhs - M @ y
            residual[idx] -= q
            norm = np.max(np.abs(residual))
            if norm <= 1e-13*rhs_scale:
                break
            y += factor.solve(residual)
        else:
            raise ArithmeticError('Nonlinear film iteration did not converge')
        max_iter = max(max_iter, count)
        max_resid = max(max_resid, norm/max(rhs_scale, 1e-300))
        old, x = theta, y
        theta = (old+p*s)/(a+p*s) if tau else s/(km+s)
        if min(x.min(), s.min(), theta.min()) < -1e-14 or theta.max() > 1+1e-14:
            raise ArithmeticError('Unphysical dissolved concentration or occupied fraction')
        max_theta = max(max_theta, theta.max())
        catalysis = V*theta
        # Independently evaluate the kinetic expression for binding minus release.
        check = B*(s/(tau*km)*(1-theta) - (1-alpha)/tau*theta) if tau else catalysis
        max_face_error = max(max_face_error, np.max(np.abs((q-check)/V)))
        turnover = catalysis.sum()
        current = turnover*_current_per_flow(par)*1e9
        inventory = capacity*x
        gel = inventory[wet_gel].sum()
        bound = B @ theta
        supply += dt*net.influx(x, remote)
        product += dt*turnover
        error = inventory.sum()+bound+product-supply
        traces[i, 2:] = [current, 100*current/held, gel*1e12, 1e6*(weights @ s),
                         weights @ theta, bound*1e12, q.sum()*1e12, turnover*1e12,
                         (inventory.sum()-gel)*1e12, supply*1e12, product*1e12, error*1e12]

    balance = np.abs(traces[:, -1]).max()/traces[:, -3].max()
    if balance > 1e-7 or max_face_error > 1e-10 or not np.isfinite(traces).all():
        raise ArithmeticError('Mass or enzyme balance check failed')
    cur = traces[:, 2]
    first, second = np.flatnonzero(t < 80), np.flatnonzero(t >= 80)
    p1, p2 = (ids[np.argmax(cur[ids])] for ids in (first, second))
    if not (30 <= t[p1] < 75 and 110 <= t[p2] < 155):
        raise ArithmeticError('Unresolved current peaks')
    threshold = 0.1*cur[p2]
    above = np.flatnonzero((t >= 155) & (cur > threshold))
    recovery = 0.
    if above.size:
        k = above[-1]
        if k+1 == len(t):
            raise ArithmeticError('Insufficient time for recovery')
        recovery = t[k] + dt/60*(cur[k]-threshold)/(cur[k]-cur[k+1])-155
    stats = dict(steady_nA=held, peak1_nA=cur[p1], lag1_min=t[p1]-30,
                 peak1_pct_steady=100*cur[p1]/held,
                 at_return_pct_peak1=100*cur[round(75*60/dt)]/cur[p1],
                 carryover_pct_peak1=100*cur[round(80*60/dt)]/cur[p1],
                 peak2_nA=cur[p2], lag2_min=t[p2]-110, recovery_after_155_min=recovery,
                 relative_mass_error=balance, max_face_flow_error_per_Vmax=max_face_error,
                 max_relative_network_residual=max_resid, max_iterations=max_iter,
                 max_local_occupancy=max_theta, max_bound_pmol=traces[:, 7].max(),
                 total_sites_pmol=B.sum()*1e12, step_s=dt,
                 bulk_cells=x.size, reactive_faces=V.size)
    return stats, traces


def main():
    settings = json.loads((HERE/'array_config.json').read_text())
    par = TransportParameters(**json.loads((HERE/settings['delivery_config']).read_text())['transport'])
    cad = read_array_cad(HERE/settings['step_file'])
    if len(cad.height_m) != 37 or not np.isclose(cad.pitch_m,900e-6):
        raise ValueError('Check STEP master geometry')
    proposal = replace(cad, centers_m=np.round(cad.centers_m*700e-6/cad.pitch_m, 12),
                       pitch_m=700e-6, height_m=np.full(37,600e-6),
                       base_radius_m=np.full(37,200e-6), tip_radius_m=np.full(37,5e-6))
    with ARCHIVE.open(encoding='utf-8') as archive:
        lookup = {row['case']: row for row in csv.DictReader(archive)}
    alpha, dt = 0.5, 5.
    OUT.mkdir(parents=True, exist_ok=True)
    cases, checks, refined, controls = [], [], [], []
    with (OUT/'traces.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['case', *COLUMNS])
        for back in (0,100,200):
            mesh = build_array_mesh(proposal, **dict(settings['geometry'], wetted_depth_um=350,
                                                     backing_thickness_um=back or 200))
            direct = direct_coating(mesh)
            area = direct.electrode_area_m2.sum()
            coverage = area / mesh.electrode_area_m2.sum() if back else 1.
            model, chem = (mesh, sparse_film(par, coverage)) if back else (direct, par)
            label = f'planar_b{back}' if back else 'direct'
            key = f'proposal_w350_{label}'
            for peak in (10,2):
                for tau in (0,1,10,60):
                    ident = f'{key}_c{peak}_' + (f'tau{tau}' if tau else 'qss')
                    stats, tr = pulse(model, chem, peak, dt, tau, alpha)
                    row = dict(case=ident, sensing='planar' if back else 'direct',
                               backing_um=back, active_area_mm2=area*1e6, peak_input_uM=peak,
                               model='transient' if tau else 'qss', tau0_s=tau,
                               alpha=alpha if tau else None, **stats,
                               film_coverage=coverage, wetted_um=350)
                    cases.append(row)
                    writer.writerows([ident, *r] for r in tr[::round(10/dt)])
                    print(ident, f"peak {stats['peak1_nA']:.6f} nA, lag {stats['lag1_min']:.4f} min, "
                          f"mass error {stats['relative_mass_error']:.2g}", flush=True)
                    if peak == 10 and tau == 0:
                        ref = lookup[key]
                        checks.append(dict(case=ident, archive_case=key,
                          change_peak_pct=100*(stats['peak1_nA']/float(ref['peak1_nA'])-1),
                          change_lag_s=60*(stats['lag1_min']-float(ref['lag1_min'])),
                          change_carryover_pp=stats['carryover_pct_peak1']-float(ref['carryover_pct_peak1']),
                          change_recovery_s=60*(stats['recovery_after_155_min']-float(ref['recovery_after_155_min']))))
                    if peak == 10 and tau == 60:
                        controls.append((model, chem, row, tr[:,2].copy()))
    write_rows('cases.csv', cases)
    write_rows('archive_check.csv', checks)
    if any(abs(x) > 1e-5 for check in checks for x in list(check.values())[2:]):
        raise ArithmeticError('QSS reproduction differs from historical results')
    for model, chem, row, base_trace in controls:
        stats, tr = pulse(model, chem, row['peak_input_uM'], dt/2, row['tau0_s'], alpha)
        refined.append(dict(case=row['case'], **stats,
            change_peak_pct=100*(stats['peak1_nA']/row['peak1_nA']-1),
            change_lag_s=60*(stats['lag1_min']-row['lag1_min']),
            change_carryover_pp=stats['carryover_pct_peak1']-row['carryover_pct_peak1'],
            change_recovery_s=60*(stats['recovery_after_155_min']-row['recovery_after_155_min']),
            max_trace_difference_pct_peak=100*np.max(abs(tr[::2,2]-base_trace))/row['peak1_nA']))
    write_rows('refinement.csv', refined)
    meta = dict(primary_cases=len(cases), refinement_cases=len(refined),
                archive_checks=len(checks), pulses_min=KNOTS, relative_inlet=FRACTION,
                step_s=dt, trace_stride_s=10, refinement_step_s=dt/2,
                transport=asdict(par), mesh_defaults=settings['geometry'],
                geometry='37 positions rescaled from master STEP. Virtual 700 um pitch, 600 um height, 400 um base diameter, 10 um tip diameter, 350 um wetted depth. Master backing footprint retained.',
                condition='Initially saturated. No initial levodopa in tissue, gel or enzyme. Input prescribed at remote dermis.',
                electrode='Direct on the wetted faces with no gel uptake, or uniform partial planar coverage matching the active area. The half-cell film remains full-area. Catalytic flow alone gives current magnitude.',
                kinetics='QSS has instantaneous equilibrium occupancy for plotting and no stored mass. For tau0>0, kon=1/(KM*tau0), koff=(1-alpha)/tau0, kcat=alpha/tau0, active site density=Jmax/kcat. These sensitivity cases preserve intrinsic steady response while varying site loading and kinetics together.',
                limitations='One-pass conversion with no oxygen limitation, recycling, interferents, noise, blood delay or measured enzyme calibration. No dry start in this comparison.',
                metrics='Peak lag from minute 30 or 110. Carryover uses current at minute 80 divided by first peak. Recovery starts at minute 155 and ends when current stays below 10% of second peak. Steady response comes from a separate constant donor solve.',
                verification='Inventory of dissolved plus bound substrate and cumulative product balances cumulative net remote supply. Error is normalized by maximum net cumulative supply. QSS controls use archived location_cases.csv. Refinement halves dt at fixed spatial grid for 10 uM, tau0=60 s. Change means refined minus primary or primary minus archive.')
    (OUT/'run.json').write_text(json.dumps(meta, indent=2)+'\n')
    print('Verified QSS control and completed time-step refinement.', flush=True)


if __name__ == '__main__':
    main()
