"""Compare candidate lengths at a common insertion depth. No fitted recipe properties."""
from dataclasses import replace
import json,csv
import numpy as np
from simulate_array_enzyme import HERE, pulse, COLUMNS
from array_geometry import read_array_cad,build_array_mesh
from compare_sensor_locations import direct_coating,sparse_film
from delivery_solver import TransportParameters
cfg=json.loads((HERE/'array_config.json').read_text())
p=TransportParameters(**json.loads((HERE/cfg['delivery_config']).read_text())['transport'])
master=read_array_cad(HERE/cfg['step_file'])
assert len(master.height_m)==37
out=HERE.parent/'results'/'window'
out.mkdir(exist_ok=True,parents=True)
def run(H,wet,back,f,A,level=1,d=10):
    cad=replace(master,centers_m=np.round(master.centers_m*700e-6/master.pitch_m,12),
        pitch_m=700e-6,height_m=np.full(37,H*1e-6),base_radius_m=np.full(37,200e-6),tip_radius_m=np.full(37,d*.5e-6))
    g=dict(cfg['geometry'],wetted_depth_um=wet,backing_thickness_um=back or 100)
    for k in ['needle_cells','dermis_cells','backing_cells']: g[k]*=level
    mesh=build_array_mesh(cad,**g)
    control=direct_coating(mesh)
    area=control.electrode_area_m2.sum()
    # Hold active area fixed within each comparison including when H changes.
    # Equalize to the common 600/350 geometry in the main length screen.
    # If the shorter wet depth exposes less, scale both sensors to the available area.
    common=min(area,5.296721139717606e-6)
    m=mesh if back else control
    chem=sparse_film(p,min(1.,common/m.electrode_area_m2.sum()))
    D=p.analyte_diffusivity_m2_s
    chem=replace(chem,analyte_diffusivity_m2_s=(D[0],D[1]*f,D[2]*f))
    stats,tr=pulse(m,chem,A,5/level,10.,.5)
    return dict(height_um=H,wetted_um=wet,back_um=back,tip_d_um=d,factor=f,peak_uM=A,grid=level,active_mm2=common*1e6,**stats),tr
def main():
 jobs=[(H,350,10,10,1,[1,1.5,2,2.5]) for H in [600,500,450,550]]
 jobs += [(600,350,10,A,1,[1]) for A in [.2,.5,1,2,5]]
 jobs += [(500,wet,d,10,1,[1,2,2.5]) for wet,d in [(250,10),(350,20)]]
 jobs += [(500,350,10,10,2,[1,2,2.5]),(450,350,10,10,2,[2,2.5])]
 with (out/'screen.csv').open('w',newline='') as file,(out/'signals.csv').open('w',newline='') as wave:
    w=None
    tw=csv.writer(wave)
    tw.writerow(['height_um','wetted_um','tip_d_um','peak_uM','grid','back_um','factor',*COLUMNS])
    for H,wet,d,A,grid,factors in jobs:
        for b,f in [(0,1)]+[(100,f) for f in factors]:
            st,tr=run(H,wet,b,f,A,grid,d)
            if not b: direct=st
            lag=st['lag1_min']-direct['lag1_min']
            ok=lag<=5 and st['recovery_after_155_min']<=10
            r=dict(**st,added_min=lag,retained_pct=100*st['peak1_nA']/direct['peak1_nA'],timing_pass=ok if b else None)
            if not w:
                w=csv.DictWriter(file,fieldnames=list(r));w.writeheader()
            w.writerow(r);file.flush()
            tw.writerows([H,wet,d,A,grid,b,f,*row] for row in tr[::6*grid])
            print(H,wet,d,A,grid,b,f,*[round(r[k],4) for k in ('peak1_nA','lag1_min','added_min','recovery_after_155_min')],ok,flush=True)
if __name__=='__main__':main()
