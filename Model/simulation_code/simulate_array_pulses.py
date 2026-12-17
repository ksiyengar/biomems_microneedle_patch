"""Hydrated array pulse test using the project finite-volume network.

From simulation_code run: .venv/bin/python simulate_array_pulses.py
Results are independent of the earlier dry-start and single-path studies.
Both variants use the full master footprint. Only the 1000 um geometry is CAD.
"""
from dataclasses import asdict, replace
import csv
import json
from pathlib import Path
import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import splu
from array_geometry import read_array_cad, build_array_mesh
from array_transport import _electrode_law, _current_per_flow, steady_array_current_a, _reacting_activity
from delivery_solver import _analyte_properties, _network, _inlet_activity, TransportParameters

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'results' / 'array_pulses'
KNOTS = [0, 30, 75, 80, 110, 155, 215]
FRACTION = [0, 1, 0, 0, 1, 0, 0]

def write_rows(file, rows):
    with (OUT / file).open('w', encoding='utf-8', newline='') as stream:
        w = csv.DictWriter(stream, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def solve(mesh, par, peak, dt, duration_min=215):
    # All cells start saturated and free of analyte, including the dermis.
    t = np.arange(0, 60 * duration_min + dt / 2, dt) / 60
    donor = peak * np.interp(t, KNOTS, FRACTION)
    activity = np.zeros_like(mesh.volume_m3)
    capacity, mobility, partition = _analyte_properties(mesh, par, np.ones_like(activity))
    net = _network(mesh, mobility, par.analyte_interface_velocity_m_s)
    law = _electrode_law(mesh, par, mobility, partition)
    idx = law.cells
    assert np.unique(idx).size == idx.size
    M = net.matrix + diags(capacity/dt, format='csc')
    # Use fixed zero-concentration tangent as a preconditioner only.
    # Evaluate the nonlinear film + Michaelis-Menten law at every iterate.
    slope = law.evaluate(activity)[2]
    tangent = np.zeros_like(activity)
    tangent[idx] = slope
    factor = splu(M + diags(tangent, format='csc'))
    current, gel, cumulative, reacted, err, electrode = (np.zeros_like(t) for _ in range(6))
    scale = _inlet_activity(par, peak*1e-3) / peak
    mask = mesh.region != 0
    check = 0.
    for i in range(1,len(t)):
        remote = donor[i] * scale
        rhs = capacity/dt * activity + net.supply * remote
        x = factor.solve(rhs)
        for _ in range(16):
            surface, flow, _ = law.evaluate(x)
            residual = rhs - M @ x
            residual[idx] -= flow
            if np.max(np.abs(residual)) <= 1e-13 * np.max(np.abs(rhs)):
                break
            x += factor.solve(residual)
        else:
            raise RuntimeError('Nonlinear electrode residual tolerance not met')
        if i in (int(1800/dt),int(4800/dt),int(9300/dt)):
            _, _, ref = _reacting_activity(M, rhs, law, activity)
            check = max(check, abs(float(flow.sum()/ref.sum()-1)))
        if np.min(x) < -1e-14:
            raise RuntimeError('Negative concentration')
        activity = x
        current[i] = flow.sum()*_current_per_flow(par)*1e9
        electrode[i] = np.average(surface, weights=mesh.electrode_area_m2)*1e6
        inventory = capacity * x
        gel[i] = inventory[mask].sum()*1e12
        cumulative[i] = cumulative[i-1] + dt*net.influx(x, remote)
        reacted[i] = reacted[i-1] + dt*flow.sum()
        err[i] = inventory.sum() - cumulative[i] + reacted[i]
    balance = float(max(abs(err))/max(cumulative))
    assert balance < 1e-7 and check < 1e-6 and np.all(np.isfinite(current))
    held = steady_array_current_a(mesh, par, peak*1e-3)*1e9
    first = np.flatnonzero(t < 80)
    second = np.flatnonzero(t >= 80)
    p1, p2 = (m[np.argmax(current[m])] for m in (first,second))
    assert 30 <= t[p1] < 75 and 110 <= t[p2] < 155
    threshold = 0.10*current[p2]
    last = np.flatnonzero((t >= 155) & (current > threshold))
    recovery = 0.
    if len(last):
        k = last[-1]
        if k+1 == len(t):
            raise RuntimeError('Recovery window too short')
        recovery = t[k] + dt/60*(current[k]-threshold)/(current[k]-current[k+1])-155
    at = lambda v: int(round(v*60/dt))
    stats = dict(steady_nA=held,peak1_nA=current[p1],lag1_min=t[p1]-30,
                 peak1_pct_steady=100*current[p1]/held,
                 at_return_pct_peak1=100*current[at(75)]/current[p1],
                 carryover_pct_peak1=100*current[at(80)]/current[p1],
                 gel_retained_at_80_pct_max1=(100*gel[at(80)]/max(gel[first]) if mask.any() else None),
                 peak2_nA=current[p2],lag2_min=t[p2]-110,
                 recovery_after_155_min=recovery,
                 relative_mass_error=balance,max_relative_solver_difference=check)
    return stats, np.column_stack((t,donor,current,100*current/held,gel,electrode))

def main():
    settings = json.loads((HERE/'array_config.json').read_text())
    cad = read_array_cad(HERE / settings['step_file'])
    assert len(cad.height_m) == 37 and np.isclose(cad.pitch_m,900e-6)
    par = TransportParameters(**json.loads((HERE/settings['delivery_config']).read_text())['transport'])
    candidate = replace(cad,centers_m=np.round(cad.centers_m*700e-6/cad.pitch_m,12),
                        pitch_m=700e-6, height_m=np.full(37,600e-6), base_radius_m=np.full(37,200e-6),
                        tip_radius_m=np.full(37,5e-6))
    OUT.mkdir(exist_ok=True, parents=True)
    rows, controls = [], []
    with (OUT/'traces.csv').open('w', newline='', encoding='utf-8') as f:
        out = csv.writer(f)
        out.writerow(['case','time_min','donor_uM','current_magnitude_nA','pct_steady_at_peak_input',
                      'needle_backing_inventory_pmol','mean_electrode_surface_nM'])
        for name, shape in [('master',cad),('proposal',candidate)]:
            for depth in [350,210]:
                for back in [200,100,300]:
                    options = dict(settings['geometry'],wetted_depth_um=depth,backing_thickness_um=back)
                    mesh = build_array_mesh(shape,**options)
                    for peak in [10,2]:
                        ident = f'{name}_w{depth}_b{back}_c{peak}'
                        stats, traces = solve(mesh,par,peak,5)
                        base = dict(case=ident, height_um=round(shape.height_m[0]*1e6),
                                    base_diameter_um=round(2e6*shape.base_radius_m[0]),
                                    pitch_um=round(shape.pitch_m*1e6),wetted_depth_um=depth,
                                    backing_um=back,peak_input_uM=peak,area_mm2=mesh.electrode_area_m2.sum()*1e6)
                        rows.append(dict(base,**stats))
                        out.writerows([ident,*x] for x in traces[::2])
                        print(ident,'lag/peak%/residual%/recovery',*[round(stats[k],3) for k in
                            ['lag1_min','peak1_pct_steady','carryover_pct_peak1','recovery_after_155_min']],flush=True)
                        if depth==350 and back==200 and peak==10:
                            fine = dict(options)
                            for key in ('needle_cells','backing_cells','dermis_cells'):
                                fine[key] *= 2
                            finer, _ = solve(build_array_mesh(shape,**fine),par,peak,2.5)
                            controls.append(dict(case=ident,**finer,
                                change_peak_pct=100*(finer['peak1_nA']/stats['peak1_nA']-1),
                                change_lag_s=60*(finer['lag1_min']-stats['lag1_min']),
                                change_recovery_s=60*(finer['recovery_after_155_min']-stats['recovery_after_155_min'])))
    write_rows('cases.csv', rows)
    write_rows('refinement.csv',controls)
    meta = dict(pulses_min=KNOTS,relative_inlet=FRACTION,primary_cases=len(rows),numerical_controls=len(controls),
                step_s=5,trace_stride_s=10,control_step_s=2.5,control_axial_resolution_factor=2,
                base_geometry_before_sweep=settings['geometry'],transport=asdict(par),
                geometry='Master from STEP. Proposal resizes post locations and frusta with fixed backing footprint and 10 um flat tips.',
                initial='Prehydrated. Zero initial levodopa in tissue and gel. Remote dermal boundary follows both triangular pulses.',
                scope='Finite volumes with effective one-pass enzyme kinetics and magnitude of Faradaic current. No blood model, binding, redox recycling, oxygen, noise or measured electrode calibration.',
                metric='Peak lag from 30 or 110 min. Peak percentage uses own independent steady current at input peak. Carryover is current at minute 80 divided by first peak. Recovery is time after minute 155 to remain within 10% of second peak.',
                checks='Compare transient solver to original implicit array solver on individual steps ending at minutes 30, 80, 155. Relative mass balance error normalized by maximum cumulative net supply.')
    (OUT/'run.json').write_text(json.dumps(meta,indent=2)+'\n')
if __name__ == '__main__':
    main()
