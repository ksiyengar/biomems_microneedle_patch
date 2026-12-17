"""Animate the paired-pulse experiment using reported samples and exact summary values."""
from PIL import Image,ImageDraw,ImageFont
import csv,numpy as np,subprocess as sp,sys,os
from pathlib import Path
from functools import lru_cache
path=Path(__file__).resolve().parent
os.chdir(path)
ffmpeg=os.environ.get('FFMPEG','ffmpeg')
def sample(file):
    with open('../../Model/results/candidate/'+file+'.csv') as f:
        return [r for r in csv.DictReader(f) if r['change']=='second dose 2 uM' and int(r['backing'])==100]
rows=sample('robustness_traces')
summary=sample('robustness')[0]
times,inp,out=np.array([[float(r[n]) for n in ('time_min','donor_uM','current_magnitude_nA')] for r in rows]).T
pk1=float(summary['peak1_nA']);pk2=float(summary['peak2_nA'])
pt1=30+float(summary['lag1_min']);pt2=110+float(summary['lag2_min'])
res=np.interp(80,times,out)
t0,y0=min(((t,y) for t,y in zip(times,out) if 80<=t<=110),key=lambda p:p[1])
assert abs(pk2-.5154)<.00005 and 0.4607<res<0.4609
assert 2.55<pk1<2.56 and np.max(inp)==10 and np.interp(110,times,inp)==2
S=2; W,H=1920,1080;FPS=30; N=450
violet='#54178C';teal='#006D6B';dark='#11243A';muted='#42586C';faint='#DFE7EF';paper='#FFFFFF'
@lru_cache(maxsize=None)
def font(size,index):
    return ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc',size*S,index=index)
def text(dr,x,y,msg,size=34,style=5,c=dark,anchor='lm'):
    dr.text((round(x*S),round(y*S)),msg,font=font(size,style),fill=c,anchor=anchor)
def line(dr,pts,col,width):
    dr.line([(round(x*S),round(y*S)) for x,y in pts],col,round(width*S),joint='curve')
def circle(dr,x,y,r,c):
    dr.ellipse(tuple(round(v*S) for v in (x-r,y-r,x+r,y+r)),fill=c)
def dim(im):return im.resize((W,H),Image.Resampling.LANCZOS)
X0=151;X1=1245
def xval(t):return X0+(X1-X0)*t/180
def yval(slot,v):return (504,850)[slot]-(21 if slot==0 else 78)*v
def heighten(t,stop):
    return np.interp(t,times,(inp,out)[stop])
def layout():
    canvas=Image.new('RGB',(W*S,H*S),paper)
    d=ImageDraw.Draw(canvas)
    text(d,100,95,'Can the patch resolve a smaller second pulse?',66,0)
    text(d,103,171,'Simulation of 37 hydrogel needles, 500 µm tall, with a 100 µm backing',35,5,muted)
    for k,(label,col,values) in enumerate([('Levodopa in dermal fluid (µM)',violet,[0,2,4,6,8,10]),('Electrode current (nA)',teal,[0,1,2,3])]):
        text(d,103,(238,561)[k],label,36,2,col)
        for n in values:
            y=yval(k,n)
            line(d,[(X0,y),(X1,y)],'#B7C6D4' if not n else faint,2 if n==0 else 1.5)
            text(d,X0-24,y,str(n),28,5,muted,'rm')
        for t in range(0,181,30):
            x=xval(t)
            line(d,[(x,yval(k,0)),(x,yval(k,values[-1]))],'#ECF1F6',1)
            if k==1:text(d,x,yval(k,0)+40,str(t),29,5,muted,'mm')
    text(d,(X0+X1)/2,955,'Simulated time (min)',33,2,muted,'mm')
    base=dim(canvas)
    for k,(col,shade) in enumerate([(violet,'#EFE7F7'),(teal,'#DBF1EF')]):
        pts=[(xval(t),yval(k,y)) for t,y in zip(times,(inp,out)[k]) if t<=180]
        d.polygon([(int(x*S),int(y*S)) for x,y in pts+[(X1,yval(k,0)),(X0,yval(k,0))]],fill=shade)
        line(d,pts,col,7)
    return base,dim(canvas)
base,full=layout()
notes=[
  ('First pulse','10 µM',violet,['The input peaks at','minute 30. The current','peaks almost 11','minutes later.']),
  ('Residual current',f'{res:.3f} nA',teal,['At minute 80, the input','has been zero for five','minutes. The patch still','carries a signal.']),
  ('Second peak',f'{pk2:.3f} nA',teal,[f'Current dips to {y0:.2f} nA,','then rises again as the','patch responds to the','smaller 2 µM pulse.'])]
def side(idx):
    im=Image.new('RGB',(562*S,540*S),paper); d=ImageDraw.Draw(im)
    title,stat,col,body=notes[idx]
    text(d,22,57,title,40,2,muted)
    text(d,18,158,stat,83,0,col)
    for i,l in enumerate(body):
        assert font(36,5).getlength(l)/S<505
        text(d,22,276+50*i,l,36,5,dark)
    return im.resize((562,540),Image.Resampling.LANCZOS)
sides=[side(i) for i in range(3)]
def marker(d,x,y,color,r):
    for q,c in [(r+4,paper),(r,color),(r*.45,paper)]:
        d.ellipse((x-q,y-q,x+q,y+q),fill=c)
def smooth(t):
    t=min(1,max(0,t));return t*t*(3-2*t)
def where(t):
    return float(np.interp(t,[0,0.25,5.15,7.15,9.95,10.65,13.6,15],[0,0,80,80,pt2,pt2,180,180]))
def frame(n):
    s=n/FPS
    t=where(s)
    x=xval(t)
    pic=base.copy()
    pic.paste(full.crop((X0-5,276,round(x)+1,861)),(X0-5,276))
    idx=0 if s<5.05 else 1 if s<9.8 else 2
    if idx:
        f=smooth((s-(5.05 if idx==1 else 9.8))/.36)
        sidebar=Image.blend(sides[idx-1],sides[idx],f)
    else:sidebar=sides[0]
    pic.paste(sidebar,(1322,281))
    d=ImageDraw.Draw(pic)
    if s<13.6:
        for k,col in enumerate([violet,teal]):
            yy=yval(k,heighten(t,k))
            d.line((round(x),round(yval(k,(10,3)[k])),round(x),yval(k,0)),fill='#8BA0B5',width=2)
            marker(d,x,yy,col,9)
    # Anchor visual labels on the reported extrema, including the full-step times.
    for at,val,k,label,xx,yy,appear,co in [
        (30,10,0,'10 µM',xval(30)+103,291,2.09,violet),
        (pt1,pk1,1,f'{pk1:.3f} nA',xval(pt1)+68,611,2.80,teal),
        (80,res,1,f'{res:.3f} nA',xval(80),705,5.15,teal),
        (110,2,0,'2 µM',xval(110),395,9.21,violet),
        (pt2,pk2,1,f'{pk2:.3f} nA',xval(pt2)+27,705,9.95,teal)]:
        if s<appear:continue
        opacity=smooth((s-appear)/.2)
        xx=int(xx);yy=int(yy)
        x1=xval(at); y1=yval(k,val)
        if at==80:
            d.text((xx,yy-40),'80 min',font=font(14,5),fill=muted,anchor='mm',stroke_width=4,stroke_fill=paper)
        if at==80 or at==110 or at==pt2:
            d.line([(xx,yy+25),(round(x1),round(y1)-4)],fill='#88A0B5',width=2)
        r=10+5*max(0,1-(s-appear)/.36)
        marker(d,x1,y1,co,r)
        labelsize=30
        d.text((xx,yy+round((1-opacity)*6)),label,font=font(labelsize//2,2),fill=co,anchor='mm',stroke_width=4,stroke_fill=paper)
    return pic
if __name__=='__main__':
    if '--preview' in sys.argv:
        for i in [104,175,330,446]:
            frame(i).resize((1024,576),Image.Resampling.LANCZOS).save('preview'+str(i)+'.png')
    else:
        cmd=[ffmpeg,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-an','-c:v','libx264','-preset','fast','-crf','15','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart','candidate_pulses.mp4']
        p=sp.Popen(cmd,stdin=sp.PIPE)
        for n in range(N):p.stdin.write(frame(n).tobytes())
        p.stdin.close(); assert p.wait()==0
