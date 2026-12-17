from pathlib import Path
import sys
sys.path.insert(0,str(Path('../../Model/simulation_code').resolve()))
import window as w
from dataclasses import replace
from array_transport import simulate_array_transport,steady_array_current_a
import numpy as np
cad=replace(w.master,centers_m=np.round(w.master.centers_m*700e-6/w.master.pitch_m,12),
  pitch_m=700e-6,height_m=np.full(37,500e-6),base_radius_m=np.full(37,200e-6),tip_radius_m=np.full(37,10e-6))
mesh=w.build_array_mesh(cad,**dict(w.cfg['geometry'],wetted_depth_um=350,backing_thickness_um=100))
chem=w.sparse_film(replace(w.p,analyte_diffusivity_m2_s=(3e-10,6e-10,4e-10)),5.296721139717606e-6/mesh.electrode_area_m2.sum())
print(cad.centers_m*1e6,mesh.needle_edges_m*1e6,mesh.needle_cell_ids.shape,mesh.backing_cell_ids.shape,mesh.tile_centers_m.shape,flush=True)
sol=simulate_array_transport(mesh,chem,inlet_mol_m3=.01,duration_s=1800,step_s=5,sample_s=5)
np.savez('startup.npz',t=sol.time_s,x=cad.centers_m*1e6,tiles=mesh.tile_centers_m*1e6,ni=mesh.needle_cell_ids,bi=mesh.backing_cell_ids,e=mesh.needle_edges_m*1e6,be=mesh.backing_edges_m*1e6,u=sol.hydration,c=sol.aqueous_levodopa_mol_m3*1000,I=sol.current_a*1e9)
print(sol.current_a[120]*1e9,sol.current_a[-1]*1e9)
