"""Coupled dry-start study. Run python -B startup.py from simulation_code."""
import csv
import json
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path

for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
from array_geometry import read_array_cad, build_array_mesh
from array_transport import simulate_array_transport, steady_array_current_a
from compare_sensor_locations import sparse_film
from delivery_solver import TransportParameters

HERE=Path(__file__).resolve().parent
DEST=HERE.parent/'results'/'startup'
CONFIG=json.loads((HERE/'array_config.json').read_text())
CHEM=TransportParameters(**json.loads((HERE/CONFIG['delivery_config']).read_text())['transport'])
GEOMETRIES=[(600,100),(600,200),(500,100)]
C0=10e-3   # mol/m^3 = 10 micromolar
DURATION_S=14400.
SAMPLE_S=10.
TARGET_MIN=15.


def mesh_for(master, height, backing):
    proposal=replace(master,centers_m=np.round(master.centers_m*700e-6/master.pitch_m,12),
                     pitch_m=700e-6,height_m=np.full(37,height*1e-6),
                     base_radius_m=np.full(37,200e-6),tip_radius_m=np.full(37,5e-6))
    return build_array_mesh(proposal,**dict(CONFIG['geometry'],wetted_depth_um=350,
                                            backing_thickness_um=backing))


def crossing(t, signal, threshold):
    # Linear interpolation on the first upward crossing. Fully hydrated controls start at 1.
    above=np.flatnonzero(signal>=threshold)
    if not len(above):
        raise ArithmeticError('Increase the observation window to resolve this threshold.')
    i=above[0]
    if i==0:
        return 0.
    return t[i-1]+(t[i]-t[i-1])*(threshold-signal[i-1])/(signal[i]-signal[i-1])


def write_csv(path,records):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=records[0])
        w.writeheader()
        w.writerows(records)


def run(master, area, height, backing, wet, dt):
    mesh=mesh_for(master,height,backing)
    coverage=area/mesh.electrode_area_m2.sum()
    p=sparse_film(CHEM,coverage)
    assert p.kinetics=='enzyme'
    steady=steady_array_current_a(mesh,p,C0)*1e9
    sol=simulate_array_transport(mesh,p,inlet_mol_m3=C0,duration_s=DURATION_S,
                                 step_s=dt,sample_s=SAMPLE_S,prehydrated=wet)
    t=sol.time_s/60.
    storage=np.asarray(p.water_capacity)[mesh.region]*mesh.volume_m3
    def hydration(mask):
        return np.average(sol.hydration[:,mask],axis=1,weights=storage[mask])
    gel=mesh.region!=0
    water=hydration(gel)
    needle=hydration(mesh.region==1)
    back=hydration(mesh.region==2)
    capacity=storage[gel].sum()*1e9
    cur=sol.current_a*1e9
    ratio=cur/steady
    watererr=max(abs(sol.water_balance_error_m3))/storage.sum()
    drugerr=max(abs(sol.levodopa_balance_error_mol))/(sol.levodopa_inventory_mol[0]+max(sol.levodopa_supplied_mol))
    if (max(watererr,drugerr)>1e-7 or np.min(cur)<-1e-13 or
        np.min(sol.hydration)<-1e-10 or np.max(sol.hydration)>1+1e-10 or
        not np.isfinite(ratio).all() or np.min(sol.aqueous_levodopa_mol_m3)<-1e-12):
        raise ArithmeticError('Balance or positivity check failed.')
    label='prehydrated' if wet else 'dry'
    ident=f'h{height}_b{backing}_{label}_dt{dt:g}'
    t50=crossing(t,water,.5)
    i50=crossing(t,ratio,.5)
    stats=dict(case=ident,height_um=height,backing_um=backing,start=label,dt_s=dt,
          area_mm2=area*1e6,wetted_mm2=mesh.wetted_area_m2*1e6,coverage=coverage,
          capacity_uL=capacity,water_10min_pct=100*np.interp(10,t,water),
          water_10min_uL=capacity*np.interp(10,t,water),
          water_t50_min=t50,water_t90_min=crossing(t,water,.90),
          steady_nA=steady,current_10min_nA=np.interp(10,t,cur),
          current_t50_min=i50,current_t90_min=crossing(t,ratio,.90),
          water_t50_le15=t50<=TARGET_MIN if not wet else '',
          current_t50_le15=i50<=TARGET_MIN,
          water_relative_error=watererr,analyte_relative_error=drugerr)
    traces=[dict(case=ident,time_min=t[k],water_pct=100*water[k],water_uL=capacity*water[k],
                 needle_water_pct=100*needle[k],backing_water_pct=100*back[k],
                 current_nA=cur[k],current_pct_steady=100*ratio[k],
                 surface_nM=sol.surface_mol_m3[k]*1e6) for k in range(len(t))]
    return stats,traces


def main():
    DEST.mkdir(exist_ok=True,parents=True)
    master=read_array_cad(HERE/CONFIG['step_file'])
    assert len(master.height_m)==37
    area=mesh_for(master,600,100).wetted_area_m2
    assert np.isclose(area*1e6,5.296721139717606)
    data={}
    keys=[(h,b,wet,dt) for dt in (5.,2.5) for wet in (False,True) for h,b in GEOMETRIES]
    with ProcessPoolExecutor(max_workers=6) as executor:
        tasks={executor.submit(run,master,area,*key):key for key in keys}
        for job in as_completed(tasks):
            key=tasks[job]
            s,tr=job.result()
            data[key]=(s,tr)
            print(s,flush=True)
            done=[k for k in keys if k in data]
            write_csv(DEST/'cases.csv',[data[k][0] for k in done])
            write_csv(DEST/'traces.csv',[row for k in done for row in data[k][1]])
    comparisons=[]
    for height,back,wet,dt in keys:
        if dt!=5.:
            continue
        primary,tr1=data[height,back,wet,5.]
        fine,tr2=data[height,back,wet,2.5]
        diff={f'delta_{k}':fine[k]-primary[k] for k in
              ('water_10min_pct','water_t50_min','water_t90_min',
               'current_10min_nA','current_t50_min','current_t90_min')}
        diff['max_current_change_pct_steady']=max(abs(f['current_pct_steady']-b['current_pct_steady'])
                                                  for f,b in zip(tr2,tr1,strict=True))
        comparisons.append(dict(case=primary['case'],**diff))
    write_csv(DEST/'refinement.csv',comparisons)


if __name__=='__main__':
    main()
