"""One-variable departures from the 500/20/100 candidate. A different second dose tests memory."""
from concurrent.futures import ProcessPoolExecutor
import simulate_array_enzyme as sim
import window as w
from dataclasses import replace
import numpy as np
import csv
from startup import write_csv
def test(job):
    name,back,tau,Dfac,kfac,second,wet=job
    cad=replace(w.master,centers_m=np.round(w.master.centers_m*700e-6/w.master.pitch_m,12),
                pitch_m=700e-6,height_m=np.full(37,500e-6),base_radius_m=np.full(37,200e-6),tip_radius_m=np.full(37,10e-6))
    mesh=w.build_array_mesh(cad,**dict(w.cfg['geometry'],wetted_depth_um=wet,backing_thickness_um=100))
    m=mesh if back else w.direct_coating(mesh)
    area=min(w.direct_coating(mesh).electrode_area_m2.sum(),5.296721139717606e-6)
    p=w.sparse_film(w.p,area/m.electrode_area_m2.sum())
    p=replace(p,analyte_diffusivity_m2_s=(3e-10,6e-10*Dfac,4e-10*Dfac),partition=(1.,0.8*kfac,0.8*kfac))
    sim.FRACTION=[0,1,0,0,second/10,0,0]
    s,tr=sim.pulse(m,p,10,5.,tau,.5)
    return dict(change=name,backing=back,tau_s=tau,gel_D_multiplier=2*Dfac,Kgel=.8*kfac,second_uM=second,depth_um=wet,active_area_mm2=area*1e6,**s),tr
if __name__=='__main__':
    folder=w.out.parent/'candidate'
    folder.mkdir(parents=True,exist_ok=True)
    cases=[('reference',10,1,1,10,350),('D minus 10%',10,.90,1,10,350),('K minus 25%',10,1,.75,10,350),('K plus 25%',10,1,1.25,10,350),('slow film',60,1,1,10,350),('fast film',1,1,1,10,350),('second dose 2 uM',10,1,1,2,350),('250 um wetted',10,1,1,10,250)]
    with ProcessPoolExecutor(max_workers=3) as ex:
        results=list(ex.map(test,[(name,b,*args) for name,*args in cases for b in (0,100)]))
    stats=[]
    for r,tr in results:
        if not r['backing']: lag=r['lag1_min']
        stats.append(dict(**r,added_lag=r['lag1_min']-lag,passes=r['lag1_min']-lag<=5. and r['recovery_after_155_min']<=10.))
    write_csv(folder/'robustness.csv',stats)
    write_csv(folder/'robustness_traces.csv',[dict(change=r['change'],backing=r['backing'],**dict(zip(sim.COLUMNS,v))) for r,tr in results for v in tr[::6]])
