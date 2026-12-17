import csv,json
from pathlib import Path
import numpy as np
R=Path('../../Model/results')
def read(p):
 with (R/(p+'.csv')).open() as f:return list(csv.DictReader(f))
def vec(a,k):return [float(r[k]) for r in a]
def vs(a,*args):return [vec(a,k) for k in args]
T='transient_enzyme/'
pulse=read(T+'array/traces')
data={}
for des,tag in [('direct','direct'),('planar_b100','thin'),('planar_b200','thick')]:
 t=[r for r in pulse if r['case']=='proposal_w350_'+des+'_c10_tau10' and round(float(r['time_min'])*60)%60==0]
 data[tag]=vs(t,'time_min','current_magnitude_nA','donor_uM','needle_backing_inventory_pmol')
c=read('candidate/signals')
for b,key in [(100,'test'),(0,'testD')]:
 data[key]=vs([r for r in c if r['grid']=='1' and r['peak_uM']=='10' and int(r['back_um'])==b][::2],'time_min','current_magnitude_nA','donor_uM','needle_backing_inventory_pmol')
data['low']=vs([r for r in read('candidate/robustness_traces') if r['change']=='second dose 2 uM' and r['backing']=='100'][::2],'time_min','current_magnitude_nA','donor_uM')
for ad in ['test','thin','thick','direct','low']:
 print(ad,'min 80',*[round(a[80],5) for a in data[ad]])
s=read('startup/traces')
for b in (100,200):
 data['h'+str(b)]=vs([r for r in s if r['case']==f'h600_b{b}_dry_dt5'][::6][:121],'time_min','current_pct_steady','water_pct','current_nA')
data['hC']=vs(read('candidate/startup_series')[::6][:121],'time_min','current_pct_steady','water_pct','current_nA')
sw=read('window/screen')
for h in (450,500,550,600):
 a=[r for r in sw if r['grid']=='1' and r['height_um']==str(h) and r['back_um']=='100' and r['peak_uM']=='10' and r['tip_d_um']=='10' and r['wetted_um']=='350']
 data['d'+str(h)]=vs(a,'factor','recovery_after_155_min','added_min','peak1_nA')
 assert len(a)==4
data['cal']=vs(read(T+'verification/fixed_surface_trace')[::40],'time_s','exact_occupancy','numerical_occupancy')
for k,rows,cond in [('base',sw,lambda r:r['height_um']=='600' and r['factor']=='1'),('cand',read('candidate/pulses'),lambda r:True)]:
 for b in (0,100):
  dat=[r for r in rows if int(r['back_um'])==b and r['grid']=='1' and cond(r)]
  data[k+str(b)]=vs(sorted(dat,key=lambda r:float(r['peak_uM'])),'peak_uM','peak1_nA')
  assert len(dat)==6
print(data['cand100'])
Path('data.json').write_text(json.dumps(data))
