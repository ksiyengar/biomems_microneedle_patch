from pathlib import Path
import sys,math,json,csv,hashlib
from math import sqrt,cos,sin,pi
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A3,landscape
import ezdxf
from types import SimpleNamespace
from collections import Counter
from pypdf import PdfReader,PdfWriter
D=Path('../../Machine_Drawings')
for nm,file in [('A','Arial'),('B','Arial Bold'),('D','DIN Alternate Bold')]:
 pdfmetrics.registerFont(TTFont(nm,'/System/Library/Fonts/Supplemental/'+file+'.ttf'))
g=json.load(open('../cad3d/geometry_checks.json'))
assert g['status']=='PASS'
K='#112333';A='#005C70';L='#477482';G='#73919D';F='#EAF2F5';W='#FFFFFF';mute='#425B6B'
def ink(c):return HexColor(c)
def start(path,w,h,title):
 global C
 C=canvas.Canvas(str(path),pagesize=(w*mm,h*mm),pageCompression=1)
 C.setTitle(title);C.setAuthor('NYU Tandon | BioMEMS project');C.setSubject('37-position tooling and simulation geometry')
 C.scale(mm,mm);C.setLineCap(0);C.setLineJoin(0)
def ln(x,y,X,Y,w=.2,c=K,dash=None):
 if globals().get('brief',False): w=max(w,.34) if w>.22 else (.34 if c==A else w)
 C.saveState();C.setStrokeColor(ink(c));C.setLineWidth(w)
 if dash:C.setDash(dash)
 C.line(x,y,X,Y);C.restoreState()
def box(x,y,w,h,stroke=.3,c=K,f=None):
 C.saveState();C.setStrokeColor(ink(c));C.setLineWidth(stroke)
 if f:C.setFillColor(ink(f))
 C.rect(x,y,w,h,fill=int(bool(f)),stroke=int(stroke!=0));C.restoreState()
def circ(x,y,r,w=.28,c=K,f=None):
 C.saveState();C.setStrokeColor(ink(c));C.setLineWidth(w)
 if f:C.setFillColor(ink(f))
 C.circle(x,y,r,fill=int(bool(f)),stroke=1);C.restoreState()
def poly(pts,w=.32,c=K,f=None,close=True):
 C.saveState();C.setStrokeColor(ink(c));C.setLineWidth(w)
 if f:C.setFillColor(ink(f))
 p=C.beginPath();p.moveTo(*pts[0])
 for xy in pts[1:]:p.lineTo(*xy)
 if close:p.close()
 C.drawPath(p,fill=int(bool(f)),stroke=int(w>0));C.restoreState()
def txt(x,y,t,h=3.6,c=K,font='A',align='l',rot=0,cap=0):
 C.saveState();C.translate(x,y);C.rotate(rot);C.setFillColor(ink(c))
 tw=pdfmetrics.stringWidth(t,font,h)
 if cap:assert tw<cap,(t,tw,cap)
 C.setFont(font,h);C.drawString(-tw*{'l':0,'c':.5,'r':1}[align],-.34*h,t);C.restoreState()
def arrow(x,y,dx,dy,size=2.8,col=A):
 w=size*.16
 poly([(x,y),(x+dx*size-dy*w,y+dy*size+dx*w),(x+dx*size+dy*w,y+dy*size-dx*w)],0,col,col)
def hdim(x1,x2,y1,y2,Y,text,s=3.95,out=False,ext=1.35,lbl=0):
 for x,y in [(x1,y1),(x2,y2)]:
  d=1 if Y>y else -1;ln(x,y+ext*d,x,Y+1.55*d,.18,A)
 if out:
  ln(x1-7,Y,x2+lbl,Y,.21,A)
  arrow(x1,Y,-1,0);arrow(x2,Y,1,0)
  txt(x2+lbl/2+1,Y+s*.7,text,s,A,'B','c')
 else:
  ln(x1,Y,x2,Y,.2,A);arrow(x1,Y,1,0);arrow(x2,Y,-1,0);txt((x1+x2)/2,Y+s*.7,text,s,A,'B','c')
def vdim(y1,y2,x1,x2,X,text,s=4,out=False):
 for x,y in [(x1,y1),(x2,y2)]:
  d=1 if X>x else -1;ln(x+1.2*d,y,X+1.55*d,y,.18,A)
 if out:
  ln(X,y1-5.5,X,y2+16,.19,A);arrow(X,y1,0,-1);arrow(X,y2,0,1)
  txt(X-.7*s,y2+9.5,text,s,A,'B','c',90)
 else:
  ln(X,y1,X,y2,.19,A);arrow(X,y1,0,1);arrow(X,y2,0,-1)
  txt(X-.7*s,(y1+y2)/2,text,s,A,'B','c',90)
def model(i):
 spec=g['parts'][i];d=SimpleNamespace(**spec['nominal_dimensions_mm']);d.name=Path(spec['filename']).stem
 assert hashlib.sha256((D/'STEP'/spec['filename']).read_bytes()).hexdigest()==spec['sha256']
 d.num=i+1;d.id=d.name[:5];d.root=d.base_diameter;d.tip=d.tip_diameter;d.t=d.backing;d.h=d.height;d.p=d.pitch;d.off=d.width/2-3*d.p
 d.title=['Positive mold master','Baseline hydrogel patch','Candidate hydrogel patch'][i]
 d.src=['pdms_master_mold.step','simulate_array_enzyme.py','candidate.py'][i]
 d.kind='post' if not i else 'needle'
 d.angle=math.degrees(2*math.atan((d.root-d.tip)/(2*d.h)))
 doc=ezdxf.readfile(D/'DXF'/(d.name+'.dxf'))
 assert doc.units==4 and not doc.audit().errors
 m=doc.modelspace()
 d.pts=sorted([(round(e.dxf.center.x,6),round(e.dxf.center.y,6)) for e in m.query('CIRCLE') if abs(e.dxf.radius-d.root/2)<1e-9],key=lambda z:(z[1],z[0]))
 assert len(d.pts)==37
 d.xs=sorted(set(x for x,y in d.pts));d.ys=sorted(set(y for x,y in d.pts))
 assert d.xs==d.ys and len(d.xs)==7
 assert [sum(y==v for x,y in d.pts) for v in d.ys]==[3,5,7,7,7,5,3]
 assert abs(d.xs[0]-d.off)<1e-8
 for s,t in zip(d.xs,d.xs[1:]):assert abs(t-s-d.p)<1e-8
 return d
def plan(d,X,Y,S,P=False):
 T=X+S*d.width;U=Y+S*d.depth
 box(X,Y,S*d.width,S*d.depth,.47 if not P else .64)
 for a,b in d.pts:
  x=X+a*S;y=Y+b*S;r=d.root*S/2;rt=d.tip*S/2
  circ(x,y,r,.38 if not P else .49)
  circ(x,y,rt,.13 if not P else .19)
  for u,v in [(0,1),(0,-1),(1,0),(-1,0)]:
   for m,n in [(rt+.18,.58*r),(.78*r,r+1.2)]:
    ln(x+u*m,y+v*m,x+u*n,y+v*n,.15 if not P else .23,L)
 ex=X+d.xs[0]*S;ey=Y+d.ys[0]*S
 fs=4 if not P else 6.15
 hdim(X,T,U,U,U+(30 if not P else 14.5),'6.600',fs)
 vdim(Y,U,X,X,X-(31 if not P else 14.5),'6.600',fs)
 if not P:
  hdim(X,ex,U,Y+d.ys[4]*S,U+14,f'{d.off:.3f}')
  vdim(Y,ey,X,X+d.xs[2]*S,X-15,f'{d.off:.3f}')
  hdim(X+d.xs[2]*S,X+d.xs[3]*S,Y+d.ys[-1]*S,Y+d.ys[-1]*S,U+14,f'{d.p:.3f}')
  vdim(Y+d.ys[3]*S,Y+d.ys[4]*S,ex,ex,X-15,f'{d.p:.3f}')
def elev(d,x,y,S,side=False,P=False):
 yb=y+S*d.t;yt=yb+S*d.h;xr=x+S*d.width
 box(x,y,xr-x,yb-y,.45 if not P else .62,K,F)
 for u in d.xs:
  a=x+S*u;r=d.root*S/2;rt=d.tip*S/2
  poly([(a-r,yb),(a-rt,yt),(a+rt,yt),(a+r,yb)],.4 if not P else .58,K,None,False)
  ln(a,yb-.75,a,yt+1.9,.14 if not P else .2,L,[3,1,.45,1])
 if side:vdim(y,yb,xr,xr,xr+15,f'{d.t:.3f}',4,True)
 else:
  vdim(y,yt,x,x+d.off*S-d.tip*S/2,x-15,f'({d.t+d.h:.3f})',4 if not P else 5.6)
  if not P:
   vdim(yb,yt,xr,xr-d.off*S+d.tip*S/2,xr+15,f'{d.h:.3f}',4)
  else:
   vdim(y,yb,xr,xr,xr+11,f'{d.t:.3f}',5.6,True)
def profile(d,x,y,S,P=False):
 H=d.h*S;r=d.root*S/2;rt=d.tip*S/2
 ln(x,y-5,x,y+H+5,.2 if not P else .26,L,[7.,1.6,1,1.6])
 poly([(x-r,y),(x-rt,y+H),(x+rt,y+H),(x+r,y)],.55 if not P else .72,K)
 sz=4.3 if not P else 6.0
 hdim(x-r,x+r,y,y,y-12,'Ø'+f'{d.root:.3f}',sz)
 hdim(x-rt,x+rt,y+H,y+H,y+H+12,'Ø'+f'{d.tip:.3f}',sz,True,lbl=23 if not P else 26)
 vdim(y,y+H,x+r,x+rt,x+r+(11 if not P else 9),f'{d.h:.3f}',sz)
def iso(d,x,y,sc):
 # Parallel projection. The cone silhouette touches both projected circular rims.
 k=sqrt(.5);j=1/sqrt(6);v=sqrt(2/3)
 def proj(a,b,h):return x+sc*k*(a-b),y+sc*((a+b)*j+h*v)
 def plate(a,b,h):return proj(d.width*a,d.depth*b,h)
 q=lambda a,b:plate(a,b,d.t)
 poly([plate(0,1,0),plate(0,0,0),q(0,0),q(0,1)],.25,K,'#C2D6DB')
 poly([plate(1,0,0),plate(0,0,0),q(0,0),q(1,0)],.25,K,'#ACC4CC')
 poly([q(0,0),q(1,0),q(1,1),q(0,1)],.25,K,'#F3F7F8')
 R=d.root*.5*sc;T=d.tip*.5*sc;g0=1/sqrt(3)
 phi=math.asin((R-T)*g0/(sc*d.h*v))
 for a,b in sorted(d.pts,key=lambda t:-sum(t)):
  X,Y=proj(a,b,d.t);hh=sc*d.h*v
  def pt(th,r):return (X+(R+(T-R)*r)*cos(th),Y+hh*r+(R+(T-R)*r)*g0*sin(th))
  th=[pi-phi+(pi+2*phi)*p/48 for p in range(49)]
  poly([pt(u,0) for u in th]+[pt(u,1) for u in th[::-1]],.2,K,'#F6FBFC')
  poly([pt(u,0) for u in th[25:]]+[pt(u,1) for u in th[25:][::-1]],0,K,'#CEE3E9')
  poly([pt(u,0) for u in th]+[pt(u,1) for u in th[::-1]],.2,K)
  C.setFillColor(ink(W));C.setStrokeColor(ink(K));C.setLineWidth(.12);C.ellipse(X-T,Y+hh-T*g0,X+T,Y+hh+T*g0,stroke=1,fill=1)
def schedule(d):
 x=206;y=266;xs=[206,224,245,266,282];rh=8.6
 txt(x,278,'ARRAY COORDINATES',4.6,K,'D')
 txt(x,271.7,'From the lower left of the plan, in mm',3.38,mute)
 box(x,y-rh,76,rh,0,K,F)
 box(x,y-rh*8,76,rh*8,.25)
 for w in xs[1:-1]:ln(w,y,w,y-rh*8,.16,G)
 for row in range(8):
  if row:
   ln(x,y-rh*row,x+76,y-rh*row,.17,G)
   yv=d.ys[-row];v=[p for p,q in d.pts if q==yv]
   data=[f'{yv:.3f}',f'{min(v):.3f}',f'{max(v):.3f}',str(len(v))]
  else:data=['Y','First X','Last X','Qty']
  for z,t in enumerate(data):txt((xs[z]+xs[z+1])/2,y-rh*(row+.5),t,3.62,A if not row else K,'B' if not row else 'A','c')
 txt(206,190,'37 centers on a square grid',3.65,K,'B')
 txt(206,183.6,f'Pitch in X and Y   {d.p:.3f} mm',3.55,mute)
def titleblock(d):
 box(9,9,402,279,.45)
 for x in [85,217,299,353]:ln(x,9,x,39,.27)
 ln(9,39,411,39,.42)
 txt(14,31,'NYU TANDON',5.3,K,'B')
 txt(14,22,'BioMEMS and Microfluidics',3.55,K)
 txt(14,15,'Levodopa monitoring patch',3.38,mute)
 txt(90,32,'37-POSITION ARRAY',3.4,A,'B')
 txt(90,23.5,d.title,6.7,K,'D',cap=125)
 txt(90,15,'Source    '+d.src,3.6,mute)
 txt(222,32,'DESIGN REVIEW ONLY',3.5,A,'B')
 txt(222,23.5,'Tolerances and surface finish',3.5)
 txt(222,16,'remain unspecified.',3.5)
 txt(304,32,'A3   /   mm   /   20:1',3.7,A,'B')
 txt(304,23.5,'Third-angle projection',3.6)
 txt(304,16,'Do not scale for sizes.',3.45)
 txt(358,30,d.id,7.2,K,'D')
 txt(405,30,'REV  A',3.55,A,'B','r')
 txt(358,16,'SHEET  '+str(d.num)+'  OF  3',3.5,K,'B')
def sheet(d):
 file=D/(d.name+'.pdf');start(file,420,297,d.id+'  |  '+d.title)
 titleblock(d);plan(d,53,110,20);elev(d,53,57,20);elev(d,236,57,20,True);schedule(d)
 for x,y,t in [(119,102,'PLAN FROM TIP SIDE'),(119,47,'FRONT VIEW'),(302,47,'RIGHT SIDE VIEW')]:txt(x,y,t,3.8,K,'D','c')
 txt(350,278,d.kind.upper()+' PROFILE   /   37 PLACES',4.6,K,'D','c')
 txt(350,271.7,'Enlarged detail at 100:1',3.4,mute,'A','c')
 profile(d,346,190-50*d.h,100)
 txt(350,117,f'Included angle  ({d.angle:.2f}°)',3.7,A,'B','c')
 txt(350,109,'All tips end in a circular flat.',3.48,K,'A','c')
 txt(350,101,'Parentheses indicate reference values.',3.35,mute,'A','c')
 iso(d,244,116,8)
 txt(244,108,'ISOMETRIC PROJECTION',3.8,K,'D','c')
 txt(244,101,'For orientation only',3.35,mute,'A','c')
 C.showPage();C.save();return file
models=[model(i) for i in range(3)]
w=PdfWriter()
for d in models:
 file=sheet(d);w.append(str(file),outline_item=d.id+'   '+d.title)
w.add_metadata({'/Title':'BioMEMS | Dimensioned machine drawings','/Author':'BioMEMS project team'})
w.write(str(D/'BioMEMS_Machine_Drawings.pdf'))
with open(D/'Array_centers_mm.csv','w',newline='') as f:
 out=csv.writer(f);out.writerow(['drawing','row_from_bottom','position_from_left','plan_X_mm','plan_Y_mm','STEP_X_mm','STEP_Y_at_root_mm','STEP_Z_mm'])
 for d in models:
  for j,y in enumerate(d.ys):
   row=[x for x,yy in d.pts if y==yy]
   for z,x in enumerate(row):out.writerow([d.id,j+1,z+1,*[f'{val:.3f}' for val in [x,y,x,d.t,-y]]])
# Presentation extract. Keep equal X and Y scale inside each projection, with an enlarged typical profile.
m=models[0]
brief=True
start('Master_views.pdf',225,161,'BM-01 | Positive master, dimensions in mm')
plan(m,22,46,14,True)
elev(m,22,9,14,False,True)
# The profile projects the true STEP top and base radii.
profile(m,175,49,74,True)
txt(175,151,'POST DETAIL  (37×)',5.5,K,'B','c')

# Dimension the pitch between the two top post axes without crossing the overall size.
xx=22+(m.xs[3]+m.xs[4])*7; yy=46+m.ys[-1]*14
hdim(22+m.xs[3]*14,22+m.xs[4]*14,yy,yy,141.25,'0.900',5.65)
txt(174,23,'MOLD MASTER',5.1,mute,'B','c')
txt(174,15,'Dimensions in mm',5.1,K,'A','c')
C.showPage();C.save()
