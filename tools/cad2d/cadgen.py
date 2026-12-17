from __future__ import annotations
import math, re, sys, hashlib, json
from pathlib import Path
import ezdxf
from ezdxf import units, bbox
from ezdxf.enums import TextEntityAlignment as TA
from ezdxf.addons.drawing import config, matplotlib
import matplotlib as mpl
mpl.use('Agg')
from PIL import Image
from dataclasses import dataclass

STEP=Path('../../Model/simulation_references/pdms_master_mold.step')
assert hashlib.sha256(STEP.read_bytes()).hexdigest()=='535473448be9ad3ee3b8f98f4b889b157bd687d07c884fa58619f7e63fdc7a43'
es={int(i):v for i,v in re.findall(r'#(\d+)=(.*?);',STEP.read_text(),re.S)}
def ref(txt):return list(map(int,re.findall(r'#(\d+)',txt)))
def xyz(txt):return tuple(map(float,re.findall(r'\(([^\(\)]+)\)\)',txt)[0].split(',')))
def centers(r):
    return [tuple(round(a,8) for a in xyz(es[ref(es[ref(e)[0]])[0]])) for e in es.values() if e.startswith('CIRCLE(') and float(e.split(',')[-1].strip(')'))==r]
C0=centers(.3);C1=centers(.005)
assert (len(C0),len(C1))==(37,37)
assert set((x,-z) for x,y,z in C0 if y==.5)==set((x,-z) for x,y,z in C1 if y==1.5)
IND=sorted([(round((x-3.3)/.9),round((-z-3.3)/.9)) for x,y,z in C0])
assert len(set(IND))==37
@dataclass
class Design:
    code:str;label:str;title:str;pitch:float;thick:float;ht:float;root:float;tip:float
DS=[Design('BM-01','Master','Positive mold master',.9,.5,1.,.6,.01),
    Design('BM-02','Baseline','Hydrogel patch - baseline',.7,.1,.6,.4,.01),
    Design('BM-03','Candidate','Hydrogel patch - candidate',.7,.1,.5,.4,.02)]
X=53.; Y=110.; S=20.; H=6.6; R=236.
def V(x,y):
    return (round((x-X)/S,9),round((y-Y)/S,9))
def proj(x,y):
    return (X+x*S,Y+y*S)
def style(layer):return {'layer':layer}
def build(a:Design):
    doc=ezdxf.new('R2013',units=units.MM);m=doc.modelspace()
    tool=a.code=='BM-01';noun='post' if tool else 'needle';P=a.pitch;rad=a.root/2;rt=a.tip/2
    for key,value in {'$MEASUREMENT':1,'$LUNITS':2,'$LUPREC':3,'$AUNITS':0,'$AUPREC':2,'$LWDISPLAY':1,'$PDMODE':0,'$INSUNITS':4,'$PSLTSCALE':0,'$DIMASSOC':1}.items():
        try:doc.header[key]=value
        except ezdxf.DXFError:pass
    doc.styles.add('ENG',font='arial.ttf');doc.styles.add('ENG_BOLD',font='arialbd.ttf')
    lay={'01-PLAN':40,'02-FRONT':40,'03-RIGHT':40,'04-FLAT-TIPS':13,'05-CENTRES':13,'06-DIMENSIONS':18,'07-NOTES':18,'08-SCHEDULE':18,'09-TITLE':25,'10-FRAME':50,'11-DETAIL-5X':40,'12-DETAIL-DIMS':18,'13-DETAIL-CENTRE':13,'14-VPORT':13}
    for lname,weight in lay.items():
        doc.layers.add(lname,color=7,lineweight=weight,plot=int(lname!='14-VPORT'))
    common={'dimtxt':2.7/S,'dimlfac':1.0,'dimgap':.85/S,'dimtad':1,'dimexe':1.65/S,'dimexo':1.35/S,'dimdle':0.0,'dimtix':0,'dimtih':0,'dimtoh':0,'dimzin':0,'dimdec':3,'dimtmove':2,'dimtxsty':'ENG','dimdsep':46,'dimblk':'','dimasz':2.55/S,'dimscale':1.0,'dimlwd':18,'dimlwe':18}
    doc.dimstyles.new('METRIC',dxfattribs=common)
    doc.dimstyles.new('DETAIL_100',dxfattribs={**common,'dimlfac':.2,'dimtxt':.15})
    doc.dimstyles.new('DETAIL_DIA',dxfattribs={**common,'dimlfac':.2,'dimtxt':.15,'dimpost':'%%c<>'})
    def seg(x1,y1,x2,y2,layer='08-SCHEDULE'):
        return m.add_line(V(x1,y1),V(x2,y2),dxfattribs=style(layer))
    def chain(pts,layer,closed=False):
        return m.add_lwpolyline([V(*v) for v in pts],close=closed,dxfattribs=style(layer))
    def frame(x1,y1,x2,y2,layer='08-SCHEDULE'):
        return chain([(x1,y1),(x2,y1),(x2,y2),(x1,y2)],layer,True)
    def txt(t,x,y,sz=2.7,bold=False,c='L',layer='07-NOTES'):
        t0=m.add_text(t,dxfattribs={'layer':layer,'style':'ENG_BOLD' if bold else 'ENG','height':sz/S})
        t0.set_placement(V(x,y),align={'L':TA.MIDDLE_LEFT,'M':TA.MIDDLE_CENTER,'R':TA.MIDDLE_RIGHT}[c])
        return t0
    def dim(x0,y0,x1,y1,off,vert=False,det=False,dia=False,where=None,label=None):
        s='DETAIL_DIA' if dia else ('DETAIL_100' if det else 'METRIC')
        l='12-DETAIL-DIMS' if det else '06-DIMENSIONS'
        ov={'dimtix':1} if where is None else {}
        dm=m.add_linear_dim(V(off,y0) if vert else V(x0,off),V(x0,y0),V(x1,y1),angle=90 if vert else 0,
             dimstyle=s,location=V(*where) if where else None,dxfattribs=style(l),override=ov,text=label or '<>')
        dm.render()
        return dm
    def dashax(x,y0,y1,detail=False):
        start=y0;stop=y1;step=12 if detail else 5
        ln='13-DETAIL-CENTRE' if detail else '05-CENTRES'
        while start<stop-.56:
            seg(x,start,x,min(start+step*.61,stop),ln)
            if start+step*.76<stop-.18:seg(x,start+step*.76,x,min(start+step*.85,stop),ln)
            start+=step
    # Top projection. Centre marks are split to leave the tiny flat intact.
    frame(X,Y,X+132,Y+132,'01-PLAN')
    ctrs=[(round(3.3+i*P,6),round(3.3+j*P,6)) for i,j in IND]
    for x,y in ctrs:
        m.add_circle((x,y),rad,dxfattribs=style('01-PLAN'))
        m.add_circle((x,y),rt,dxfattribs=style('04-FLAT-TIPS'))
        u,v=proj(x,y);c=rad*S+1.5
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            for i0,i1 in ((rt*S+.24,c*.47),(c*.62,c)):
                seg(u+i0*dx,v+i0*dy,u+i1*dx,v+i1*dy,'05-CENTRES')
    dim(X,Y+132,X+132,Y+132,272)
    dim(X,Y,X,Y+132,20,True)
    ex=X+66-3*P*S;ey=Y+66-3*P*S
    # Outer row/column offset and adjacent orthogonal centre pitch.
    dim(X,Y+132,ex,Y+66+P*S,256)
    dim(X+66-P*S,Y+66+3*P*S,X+66,Y+66+3*P*S,256)
    dim(X,Y,X+66-P*S,ey,36,True)
    dim(ex,Y+66,ex,Y+66+P*S,36,True)
    txt('PLAN   /   TIP SIDE',119,101,3.15,True,'M')
    # End elevations. Every rear profile is coincident with a visible profile.
    y0=57.;yb=y0+S*a.thick;yt=yb+S*a.ht
    for x0,layer in [(X,'02-FRONT'),(R,'03-RIGHT')]:
        frame(x0,y0,x0+132,yb,layer)
        for j in range(-3,4):
            x=x0+66+P*j*S
            chain([(x-rad*S,yb),(x-rt*S,yt),(x+rt*S,yt),(x+rad*S,yb)],layer)
            dashax(x,yb-.9,yt+2.4)
        txt('FRONT' if x0==X else 'RIGHT SIDE',x0+66,46,3.15,True,'M')
    dim(X,y0,ex-rt*S,yt,34,True)
    dim(X+132,yb,X+132-(ex-X)+rt*S,yt,200,True)
    dim(R+132,y0,R+132,yb,384,True,where=(381.7,yb+10))
    # Support exterior text with a continuous shelf extending from the arrow.
    seg(384,yb+(0 if tool else 2*2.55),384,yb+16.5,'06-DIMENSIONS')
    # Centre coordinates provide a full, non-redundant layout in millimetres.
    txt('37 CENTRE POSITIONS',204,276,3.25,True)
    txt('Origin at the lower left of the plan.',204,266,2.55)
    txt('X to the right and Y upwards.',204,259,2.55)
    xl=[204,224,245,266,283];yr=251;sp=9.55
    frame(xl[0],yr-8*sp,xl[-1],yr)
    for x in xl[1:-1]:seg(x,yr-8*sp,x,yr)
    for j in range(1,8):seg(xl[0],yr-j*sp,xl[-1],yr-j*sp)
    for i,k in enumerate(['Y','First X','Last X','Qty']):
        txt(k,(xl[i]+xl[i+1])/2,yr-sp/2,2.45,True,'M')
    for j,y in enumerate(sorted({y for x,y in ctrs},reverse=True)):
        row=sorted(x for x,q in ctrs if q==y)
        for i,k in enumerate([f'{y:.3f}',f'{row[0]:.3f}',f'{row[-1]:.3f}',str(len(row))]):
            txt(k,(xl[i]+xl[i+1])/2,yr-sp*(j+1.5),2.5,False,'M')
    txt(f'Pitch in both axes is {P:.3f} mm.',204,166,2.6)
    txt('Space centres equally in each row.',204,159,2.6)
    txt('GEOMETRY NOTES',204,145,3.0,True)
    for k,t in enumerate([
        'All 37 '+noun+'s have flat tips.',
        'The taper is straight and circular.',
        'Rear profiles coincide in elevation.',
        'No tolerances or finish specified.',
        'All dimensions are nominal.']):
        txt(t,204,135-k*7.0,2.45)
    # A single true-size frustum in a referenced block, enlarged only by block insertion.
    dx=348.;dy=139.+(100.-a.ht*100.)/2;A=dx-a.root*50;B=dx+a.root*50;top=dy+a.ht*100.;ta=dx-a.tip*50;tb=dx+a.tip*50
    txt(noun.upper()+' PROFILE   /   37 PLACES',350,276,3.4,True,'M')
    txt('Enlarged 5x relative to plan and elevations',350,267,2.65,False,'M')
    blk=doc.blocks.new('DETAIL_PROFILE_TRUE_MM')
    blk.add_lwpolyline([(-rad,0),(-rt,a.ht),(rt,a.ht),(rad,0)],close=True,dxfattribs={'layer':'0','lineweight':-2})
    m.add_blockref('DETAIL_PROFILE_TRUE_MM',V(dx,dy),dxfattribs={'layer':'11-DETAIL-5X','xscale':5.,'yscale':5.,'zscale':5.})
    dashax(dx,dy-4,top+4,True)
    # This is an enlarged view; DIMLFAC restores true size, all other geometry is 1:1.
    dim(A,dy,B,dy,dy-14,det=True,dia=True)
    dim(ta,top,tb,top,top+13,det=True,dia=True,where=(dx+16.0,top+15.45))
    seg(tb+2*2.55,top+13,dx+24.8,top+13,'12-DETAIL-DIMS')
    dim(B,dy,tb,top,396,True,det=True)
    txt('Detail scale 100:1 on A3',350,108,2.85,False,'M')
    # Title, identification and plotting information.
    frame(10,10,410,287,'10-FRAME');seg(10,38,410,38,'09-TITLE')
    for x in [110,242,294,354]:seg(x,10,x,38,'09-TITLE')
    txt('BIOMEMS     /     NYU TANDON',16,30.2,3.1,True,'L','09-TITLE')
    txt('37-position microneedle array',16,18.5,2.85,False,'L','09-TITLE')
    txt(a.title,116,29.3,4.5,True,'L','09-TITLE')
    src='pdms_master_mold.step' if tool else ('simulate_array_enzyme.py' if a.code=='BM-02' else 'candidate.py')
    txt('Source   '+src,116,17.7,2.9,False,'L','09-TITLE')
    txt('MAIN VIEWS',248,30.5,2.6,True,'L','09-TITLE')
    txt('20:1 on A3',248,23,2.7,False,'L','09-TITLE')
    txt('1:1 in CAD',248,15.7,2.7,False,'L','09-TITLE')
    txt('UNITS     mm',300,30.5,2.7,True,'L','09-TITLE')
    txt('Third-angle',300,23,2.7,False,'L','09-TITLE')
    txt('projection',300,15.7,2.7,False,'L','09-TITLE')
    txt(a.code,382,28.5,5.2,True,'M','09-TITLE')
    txt('REFERENCE ONLY',382,17.5,2.8,True,'M','09-TITLE')
    doc.set_modelspace_vport(height=15.8,center=V(210,148.5))
    m.dxf_layout.dxf.extmin=(*V(10,10),0)
    m.dxf_layout.dxf.extmax=(*V(410,287),0)
    doc.header['$LIMMIN']=V(0,0);doc.header['$LIMMAX']=V(420,297)
    ps=doc.layout();ps.page_setup(size=(420,297),margins=(0,0,0,0),units='mm',scale=(1,1),name='A3')
    vp=ps.add_viewport(center=(210,148.5),size=(416,293),view_center_point=V(210,148.5),view_height=293/S,dxfattribs={'layer':'14-VPORT'})
    vp.dxf.flags = vp.dxf.flags|16384
    doc.layouts.rename('Layout1','A3 20-1')
    name='DXF/'+a.code+'_'+a.label+'.dxf'
    doc.saveas(name)
    return name

def qa(dfile):
    doc=ezdxf.readfile(dfile)
    audit=doc.audit();assert not audit.errors and not audit.fixes,(audit.errors,audit.fixes)
    m=doc.modelspace()
    assert len(m.query('CIRCLE'))==74
    assert len(m.query('DIMENSION'))==12
    assert sum(1 for e in m if e.dxf.layer=='01-PLAN' and e.dxftype()=='CIRCLE')==37
    print(dfile,len(m),len(m.query('DIMENSION')),doc.units,len(audit.errors),len(audit.fixes))
    for e in m.query('DIMENSION'):
        vals=[(r.plain_text(),[round(x,3) for x in proj(*tuple(r.dxf.insert)[:2])]) for r in e.virtual_entities() if r.dxftype()=='MTEXT']
        print(e.dxf.dimstyle,round(e.get_measurement(),6),vals)
    config1=config.Configuration(lineweight_scaling=72/25.4,min_lineweight=.31,max_flattening_distance=0.0003,color_policy=config.ColorPolicy.BLACK)
    base=Path(dfile).stem
    matplotlib.qsave(m,base+'.png',bg='#ffffff',fg='#000000',dpi=230,config=config1,size_inches=(400/25.4,277/25.4))
    im=Image.open(base+'.png');im.thumbnail((1610,1300));im.save(base+'_thumb.png')
if __name__=='__main__':
    for a in DS:
        if len(sys.argv)==1 or a.code in sys.argv[1:]:
            qa(build(a))
