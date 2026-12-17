"""Exploratory 50 um sensitivity screen for the BioMEMS presentation and paper, with no assigned blend.

Run after simulate_array_enzyme.py using .venv/bin/python screen_thin_backing.py
Only scale the two gel diffusivities in the matched equal-area array. Use each
grid's own direct-coating control. A pass here means only the two timing tests.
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
    cfg = json.loads((HERE/'array_config.json').read_text())
    p = TransportParameters(**json.loads((HERE/cfg['delivery_config']).read_text())['transport'])
    master = read_array_cad(HERE/cfg['step_file'])
    assert len(master.height_m)==37
    proposal = replace(master, centers_m=np.round(master.centers_m*700e-6/master.pitch_m,12),
                       pitch_m=700e-6, height_m=np.full(37,600e-6),
                       base_radius_m=np.full(37,200e-6),tip_radius_m=np.full(37,5e-6))
    with (OUT/'cases.csv').open(encoding='utf-8') as file:
        base={int(r['backing_um']):r for r in csv.DictReader(file)
              if float(r['peak_input_uM'])==10 and float(r['tau0_s'])==10}
    assert set(base)=={0,100,200}
    for level,dt in [(1,5.),(2,2.5)]:
        rows=[]
        for back in [0,50]:
            geometry=dict(cfg['geometry'],wetted_depth_um=350,backing_thickness_um=back or 200)
            for key in ['needle_cells','dermis_cells','backing_cells']:
                geometry[key]*=level
            mesh=build_array_mesh(proposal,**geometry)
            control=direct_coating(mesh)
            area=control.electrode_area_m2.sum()
            model,params=(mesh,sparse_film(p,area/mesh.electrode_area_m2.sum())) if back else (control,p)
            derm,needle,film=p.analyte_diffusivity_m2_s
            for f in ([1.,1.25,1.5,2.,2.5] if back else [1.]):
                chem=replace(params,analyte_diffusivity_m2_s=(derm,needle*f,film*f))
                stats,_=pulse(model,chem,10.,dt,10.,.5)
                if not back: direct=stats['lag1_min']
                if level==1 and f==1 and back==0:
                    for k in ['peak1_nA','lag1_min','carryover_pct_peak1','recovery_after_155_min']:
                        np.testing.assert_allclose(stats[k],float(base[back][k]),rtol=1e-9)
                added=stats['lag1_min']-direct
                passed=added<=5 and stats['recovery_after_155_min']<=10
                rows.append(dict(backing_um=back,factor=f if back else None,D_needle_m2_s=needle*f if back else None,
                    D_backing_m2_s=film*f if back else None,peak_uM=10,tau0_s=10,alpha=.5,
                    axial_multiplier=level,area_mm2=area*1e6,added_lag_min=added,
                    both_timing_goals=passed if back else None,**stats))
                print(level,back,f,*(round(x,4) for x in [stats['peak1_nA'],added,stats['recovery_after_155_min']]),passed,flush=True)
        write_rows('diffusivity_exploratory50.csv' if level==1 else 'diffusivity_exploratory50_refinement.csv',rows)

if __name__=='__main__':
    main()
