from pathlib import Path
from pypdf import PdfReader
import hashlib,zipfile,csv,math,sys,json
import ezdxf
from reportlab.lib.units import mm
d=Path('../../Machine_Drawings');g=json.load(open('../cad3d/geometry_checks.json'))
P=PdfReader(d/'BioMEMS_Machine_Drawings.pdf')
out=[]
assert len(P.pages)==3
centers=list(csv.DictReader(open(d/'Array_centers_mm.csv')))
assert len(centers)==111
for i,part in enumerate(g['parts']):
 name=Path(part['filename']).stem; k=name[:5]
 stp=d/'STEP'/part['filename']
 assert hashlib.sha256(stp.read_bytes()).hexdigest()==part['sha256']
 f=d/'DXF'/(name+'.dxf'); dr=ezdxf.readfile(f); audit=dr.audit()
 assert not audit.errors and not audit.fixes and dr.units==4
 dm=part['nominal_dimensions_mm'];t,h,p,b,tip=map(dm.get,['backing','height','pitch','base_diameter','tip_diameter'])
 m=dr.modelspace();values=[e.get_measurement()*dr.dimstyles.get(e.dxf.dimstyle).dxf.dimlfac for e in m.query('DIMENSION')]
 assert len(values)==12 and all(abs(a-b)<1e-8 for a,b in zip(values,[6.6,6.6,3.3-3*p,p,3.3-3*p,p,t+h,h,t,b,tip,h]))
 coords={(round(float(row['plan_X_mm']),5),round(float(row['plan_Y_mm']),5)) for row in centers if row['drawing']==k}
 assert coords=={(round(3.3+a*p,5),round(3.3+j*p,5)) for a in range(-3,4) for j in range(-3,4) if abs(a)+abs(j)<=4}
 page=P.pages[i]
 assert abs(page.mediabox.width/mm-420)<.001 and abs(page.mediabox.height/mm-297)<.001
 s=page.extract_text()
 for z in [k,'Ø'+f'{b:.3f}','Ø'+f'{tip:.3f}',f'{h:.3f}',f'{t:.3f}',f'{t+h:.3f}','6.600','DESIGN REVIEW ONLY']:assert z in s,(z,k)
 assert s==PdfReader(d/(name+'.pdf')).pages[0].extract_text()
 out.append(k+'   PASS    37 paired rims, 12 DXF dimensions, 1 STEP solid, A3 PDF, 37 coordinates.')
print(*out,sep='\n')
(d/'Readme.txt').write_text('''BioMEMS microneedle array    /    Revision A    /    Design review

Open BioMEMS_Machine_Drawings.pdf for all three A3 landscape sheets.
Use actual size at 100% for the annotated print scales. Use the stated
dimensions for design. The individual PDF sheets match the compiled set.

BM-01   Original positive master from pdms_master_mold.step, unchanged.
BM-02   Simulated baseline with a 0.600 mm needle and 0.100 mm backing.
BM-03   Simulated candidate with a 0.500 mm needle and 0.100 mm backing.

The master and the two simulated gel geometries differ in size. Casting from
the supplied positive master at its present scale would not reproduce either
simulated patch. The two gel models use the same 37-position row pattern and
6.600 mm square outline. The simulation rescales the spacing to 0.700 mm and
sets needle dimensions independently. The 0.200 mm backing is a separate
startup comparison. The two patch sheets show the 0.100 mm cases.

All geometry is nominal and in millimeters. Material grade, dimensional
tolerances, surface finish, mold compensation and swelling allowances are
unspecified. This package describes geometry for design review. Fabrication
requires a separate manufacturing specification.

STEP files contain the master and two reconstructed solids. DXF files have
1:1 main views in model space, a separate 5x profile detail, and an A3
plot layout. The enlarged detail dimensions report actual sizes.
The rear outlines coincide with the front in both elevations.

The array coordinate file measures X rightward and Y upward from the
lower-left corner of the plan. STEP uses X to the right, negative Z into
the plan and positive Y along the post. Root Y is the plate or backing
thickness. Positions are ordered from the bottom row up and left to right.

Sources in the local project
Model/simulation_references/pdms_master_mold.step
Model/simulation_code/array_geometry.py
Model/simulation_code/simulate_array_enzyme.py
Model/simulation_code/window.py
Model/simulation_code/candidate.py
Model/results/startup/cases.csv
Model/results/candidate/startup.csv
''')
(d/'Geometry_checks.json').write_text(json.dumps(dict(g,drawing_checks=out),indent=2)+'\n')
with zipfile.ZipFile(d.parent/'BioMEMS_Machine_Drawings.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
 for p in sorted(d.rglob('*')):
  if p.is_file() and not p.name.startswith('.'):z.write(p,p.relative_to(d.parent))
with zipfile.ZipFile(d.parent/'BioMEMS_Machine_Drawings.zip') as z:assert not z.testzip();print(len(z.namelist()),'files in archive')
