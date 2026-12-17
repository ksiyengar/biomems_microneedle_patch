"""Test the 500-um, 20-um-tip, 100-um-backing candidate against its own direct control."""
import startup as su
import window as w
import numpy as np
from dataclasses import replace
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
folder=w.out.parent/'candidate'
folder.mkdir(parents=True,exist_ok=True)
def ramp(job):
    b,a,g=job
    stats,tr=w.run(500,350,b,2 if b else 1,a,g,20)
    return stats,tr
def start(dt):
    def exact(m,h,b):
        return w.build_array_mesh(replace(m,centers_m=np.round(m.centers_m*700e-6/m.pitch_m,12),
          pitch_m=700e-6,height_m=np.full(37,h*1e-6),base_radius_m=np.full(37,200e-6),tip_radius_m=np.full(37,10e-6)),
          **dict(w.cfg['geometry'],wetted_depth_um=350,backing_thickness_um=b))
    su.mesh_for=exact
    su.CHEM=replace(w.p,analyte_diffusivity_m2_s=(3e-10,6e-10,4e-10))
    st,tr=su.run(w.master,5.296721139717606e-6,500,100,False,dt)
    st.update(tip_d_um=20,factor=2)
    return st,tr
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as ex:
        starts=[ex.submit(start,d) for d in [5.,2.5]]
        pulse=list(ex.map(ramp,[(b,a,g) for a,g in [(10,1),(10,2),(.2,1),(.5,1),(1,1),(2,1),(5,1)] for b in [0,100]]))
        su.write_csv(folder/'pulses.csv',[r[0] for r in pulse])
        su.write_csv(folder/'signals.csv',[dict(back_um=st['back_um'],peak_uM=st['peak_uM'],grid=st['grid'],**dict(zip(w.COLUMNS,row))) for st,tr in pulse for row in tr[::6*st['grid']]])
        su.write_csv(folder/'startup.csv',[j.result()[0] for j in starts])
        su.write_csv(folder/'startup_series.csv',starts[0].result()[1])
