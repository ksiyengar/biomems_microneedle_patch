from cadgen import DS,IND,STEP
from pathlib import Path
import ezdxf
for part in DS:
   f=next(Path('DXF').glob(part.code+'*.dxf'))
   doc=ezdxf.readfile(f);m=doc.modelspace()
   cs={(round(3.3+part.pitch*i,5),round(3.3+part.pitch*j,5)) for i,j in IND}
   plan=m.query('CIRCLE');P=part.pitch
   for r in [part.tip/2,part.root/2]:
       assert {(round(c.dxf.center.x,5),round(c.dxf.center.y,5)) for c in plan if abs(c.dxf.radius-r)<1e-9}==cs
   dims=m.query('DIMENSION');v=[float(i.get_measurement())*doc.dimstyles.get(i.dxf.dimstyle).dxf.dimlfac for i in dims]
   expected=[6.6,6.6,3.3-3*P,P,3.3-3*P,P,part.thick+part.ht,part.ht,part.thick,part.root,part.tip,part.ht]
   assert max(abs(i-j) for i,j in zip(v,expected))<1e-9
   for name in ['02-FRONT','03-RIGHT']:
       lines=[s for s in m.query('LWPOLYLINE') if s.dxf.layer==name]
       assert len(lines)==8
       for i,line in enumerate(lines):
           x,y=zip(*line.get_points('xy'))
           assert abs((max(x)-min(x))-(part.root if i else 6.6))<1e-9
           assert abs((max(y)-min(y))-(part.ht if i else part.thick))<1e-9
           if i: assert abs(abs(x[1]-x[2])-part.tip)<1e-9
   print('Verified',f, '37 centers, all diameters, heights, extents and dimensions')
