from pathlib import Path
import sys, numpy as np
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Model/simulation_code'))
from array_geometry import read_array_cad
model=read_array_cad(root/'Model/simulation_references/pdms_master_mold.step')
assert len(model.height_m)==37
xy=np.round(model.centers_m*700e-6/model.pitch_m,12)*1e3
print(model.bounds_m*1000,model.pitch_m*1e3)
np.savetxt(Path(__file__).with_name('xy_mm.txt'),xy,fmt='%.7f')
