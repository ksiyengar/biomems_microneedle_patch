"""Independent grid and time-step comparisons for simulate_array_enzyme.py.

Run from simulation_code using .venv/bin/python verify_array_enzyme.py
after .venv/bin/python simulate_array_enzyme.py. The mesh check doubles
the resolution along each transport path while retaining the lateral grid
and the original 5 s time step. A separate check resolves tau0 = 1 s.
"""
from dataclasses import replace
import csv
import json

import numpy as np

from simulate_array_enzyme import HERE, OUT, pulse, write_rows
from array_geometry import read_array_cad, build_array_mesh
from compare_sensor_locations import direct_coating, sparse_film
from delivery_solver import TransportParameters


def main():
    config = json.loads((HERE/'array_config.json').read_text())
    parameters = TransportParameters(**json.loads((HERE/config['delivery_config']).read_text())['transport'])
    master = read_array_cad(HERE / config['step_file'])
    proposal = replace(master, centers_m=np.round(master.centers_m*700e-6/master.pitch_m,12),
                       pitch_m=700e-6, height_m=np.full(37,600e-6),
                       base_radius_m=np.full(37,200e-6), tip_radius_m=np.full(37,5e-6))
    with (OUT/'cases.csv').open(encoding='utf-8') as stream:
        rows = {r['case']:r for r in csv.DictReader(stream)}
    with (OUT/'traces.csv').open(encoding='utf-8') as stream:
        ref = {}
        for r in csv.DictReader(stream):
            ref.setdefault(r['case'],[]).append(float(r['current_magnitude_nA']))

    for filename, backs, level, tau, dt in [
        ('spatial_check.csv', (0,100,200), 2, 60, 5.),
        ('fast_time_check.csv', (100,), 1, 1, 0.5),
    ]:
        results = []
        for back in backs:
            geometry = dict(config['geometry'], wetted_depth_um=350, backing_thickness_um=back or 200)
            for key in ('needle_cells','dermis_cells','backing_cells'):
                geometry[key] *= level
            mesh = build_array_mesh(proposal, **geometry)
            direct = direct_coating(mesh)
            area = direct.electrode_area_m2.sum()
            if back:
                par = sparse_film(parameters, area / mesh.electrode_area_m2.sum())
                model = mesh
            else:
                model, par = direct, parameters
            label = f'planar_b{back}' if back else 'direct'
            name = f'proposal_w350_{label}_c10_tau{tau}'
            historical = rows[name]
            if not np.isclose(float(historical['active_area_mm2']), area*1e6, rtol=1e-10,atol=0):
                raise ValueError('Grid refinement altered the target active area')
            stats, trace = pulse(model, par, 10, dt, tau, float(historical['alpha']))
            delta = trace[::round(10/dt),2] - np.asarray(ref[name])
            result = dict(case=name, axial_refinement=level,
                primary_step_s=float(historical['step_s']), active_area_mm2=area*1e6,
                **stats,
                change_peak_pct=100*(stats['peak1_nA']/float(historical['peak1_nA'])-1),
                change_lag_s=60*(stats['lag1_min']-float(historical['lag1_min'])),
                change_carryover_pp=stats['carryover_pct_peak1']-float(historical['carryover_pct_peak1']),
                change_recovery_s=60*(stats['recovery_after_155_min']-float(historical['recovery_after_155_min'])),
                max_trace_difference_pct_peak=100*np.max(np.abs(delta))/float(historical['peak1_nA']))
            results.append(result)
            print(name, {k: v for k,v in result.items() if k.startswith('change')}, flush=True)
        write_rows(filename, results)


if __name__ == '__main__':
    main()
