from PIL import Image,ImageDraw,ImageFont,ImageFilter
from functools import lru_cache
from pathlib import Path
import os, csv,json, math, sys,subprocess as sp
import numpy as np
os.chdir(Path(__file__).parent)
W,H,F=1920,1080,30
ff='ffmpeg'
white='#FFFFFF';muted='#42586C';dark='#11243A';teal='#006D6B';violet='#54178C';mint='#69EDDB';lilac='#C8B0FF';slate='#AABFD2'
def rgb(co):return tuple(bytes.fromhex(co.lstrip('#')))
def mix(a,b,p):return tuple(round(u*(1-p)+v*p) for u,v in zip(rgb(a),rgb(b)))
@lru_cache(None)
def font(z,i):return ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc',z,index=i)
def label(img,x,y,words,z=42,co=dark,i=5,anchor='lm',maxw=1820):
 d=ImageDraw.Draw(img)
 while font(z,i).getlength(words)>maxw:z-=1
 d.text((x,y),words,fill=co,font=font(z,i),anchor=anchor)
def smooth(p):
 p=min(1,max(0,p));return .5-.5*math.cos(math.pi*p)
def show(p,x,y,t,z=42,c=dark,i=5,delay=0,bg=white,mw=1820):
 f=smooth((p[1]-delay)/.54)
 if f:label(p[0],x,y+round((1-f)*18),t,z,mix(bg,c,f),i,maxw=mw)
def link(im,pts,co,width=2):
 ImageDraw.Draw(im).line(pts,co,width,joint='curve')
def circ(im,x,y,r,co):
 ImageDraw.Draw(im).ellipse((x-r,y-r,x+r,y+r),fill=co)
def base():return Image.new('RGB',(W,H),white)
def title(im,a,b):
 label(im,100,95,a,66,dark,0,maxw=1725)
 label(im,103,171,b,35,muted,5,maxw=1714)
def csvget(n):return list(csv.DictReader(open('../../Model/results/'+n+'.csv')))
D=json.load(open('../../tools/paper/data.json'))
u=np.load('startup.npz');field={i:u[i] for i in u.files}
def shade():
 y,x=np.indices((270,480));g=np.exp(-((x-365)**2+(y-24)**2)/34000)
 c=np.stack((12+19*g,26+6*g,47+36*g),axis=2).astype('uint8')
 return Image.fromarray(c).resize((W,H),Image.Resampling.BICUBIC)
background=shade()
@lru_cache(None)
def tint():
 y,x=np.indices((H,W))
 r=np.clip((x-762)/236,0,1)*np.clip((488-np.abs(y-H/2))/196,0,1)
 return Image.fromarray(np.round(255*(1-(1-np.cos(r*np.pi))/2)).astype('uint8'))
def opener(s,im):
 matte=Image.new('RGB',(W,H),'#091B30')
 frame=matte.copy()
 frame.paste(im.resize((1326,746),Image.Resampling.LANCZOS),(527+round(115*s/7),167))
 im=Image.composite(matte,frame,tint())
 ov=Image.new('RGBA',(W,H))
 def caption(x,y,t,z,c,face,delay):
  alpha=smooth((s-delay)/.7)
  if alpha>0:label(ov,x,y+round((1-alpha)*18),t,z,(*rgb(c),round(255*alpha)),face)
 caption(104,122,'BIOMEMS AND MICROFLUIDICS',29,mint,2,-1)
 caption(94,341,'Tracking',138,white,0,-.42)
 caption(96,488,'levodopa',138,white,0,-.26)
 pct=smooth((s-.33)/.98)
 if pct>0:link(ov,[(106,610),(106+round(138*pct),610)],mint,5)
 caption(104,704,'Can a patch follow a rise and fall',44,white,5,.72)
 caption(104,765,'in drug levels between doses?',44,white,5,.89)
 caption(105,975,'AI concept visualization by Higgsfield',28,'#CEDCEA',5,-1)
 im.paste(ov,mask=ov.getchannel('A'))
 if s>6.68:im=Image.blend(im,base(),smooth((s-6.68)/.32))
 return im

def intro(s):
 im=background.copy();p=im,s
 f=smooth((s+.35)/.9)
 label(im,102,109,'BIOMEMS AND MICROFLUIDICS',30,mix('#10203B',mint,f),2)
 show(p,95,265,'Tracking levodopa',128,white,0,-.18,'#10203B')
 show(p,103,402,'Can a microneedle patch follow a falling drug level?',56,white,5,.4,'#10203B')
 show(p,105,495,'A proposed sensor for Parkinson’s disease',40,'#B7CBD9',5,1,'#10203B')
 T,I,C,_=D['test'];tt=190*smooth((s-.35)/5.9)
 for j,(vals,col,w) in enumerate([(C,lilac,5),(I,mint,7)]):
  ts=np.linspace(0,tt,800);x=np.round(105+ts*9).astype(int);y=913-np.interp(ts,T,vals)/max(vals)*275
  points=list(zip(x.tolist(),np.round(y).astype(int).tolist()))
  link(im,points,col,w);circ(im,*points[-1],10,col)
 for x,t,c in [(110,'Dermal levodopa',lilac),(561,'Electrode current',mint)]:
  circ(im,x+5,997,9,c);label(im,x+34,997,t,32,c,2)
 label(im,1815,997,'Simulated traces, each scaled to its peak',29,slate,5,'rm')
 return im
def design(s,im):
 p=im,s
 show(p,95,146,'37 needles',92,teal,0,-.17)
 show(p,96,244,'One flat sensor',79,dark,0,.32,mw=630)
 show(p,100,365,'Candidate geometry',40,violet,2,.98)
 for i,(k,v) in enumerate([('Needle height','500 µm'),('Tip diameter','20 µm'),('Base diameter','400 µm'),('Pitch','700 µm'),('Backing','100 µm')]):
  t=smooth((s-1.46-i*.49)/.55)
  if not t:continue
  yy=478+i*78
  label(im,103,yy,k,37,mix(white,muted,t));label(im,664,yy,v,40,mix(white,dark,t),2,'rm')
 show(p,102,980,'3D model of the proposed hydrogel array',32,muted,5,3.8)
 return im
def scale(im,X,Y,k):
 c=teal if k==0 else violet;low='#EBF6F5' if k==0 else '#F1ECFA'
 for j in range(443):
  link(im,[(X+j,Y),(X+j,Y+20)],mix(low,c,j/442),1)
 label(im,X-19,Y+10,'0',29,muted,5,'rm')
 label(im,X+464,Y+10,'100%' if k==0 else '8 µM',29,muted)
@lru_cache(None)
def heatbase():
 im=base();title(im,'How does levodopa reach the electrode?','Central section of the candidate array in a 10 µM dermal reservoir')
 for j,x in enumerate((103,1001)):
  label(im,x,283,('Water uptake','Levodopa in the gel')[j],43,[teal,violet][j],0)
  ImageDraw.Draw(im).rectangle((x,557,x+812,747),fill='#FAE7DE')
  label(im,x+406,717,'Dermis',26,'#854A39',5,'mm')
  ImageDraw.Draw(im).rectangle((x,420,x+812,439),fill=dark)
  label(im,x+406,385,'Planar electrode',29,muted,5,'mm')
  scale(im,x+146,795,j)
 return im
def heat(s):
 im=heatbase().copy();d=ImageDraw.Draw(im)
 tt=60+540*smooth(s/9.35);n=min(int(tt/5),119);z=tt/5-n
 for j,x in enumerate((103,1001)):
  a=field[('u','c')[j]];v=(a[n]*(1-z)+a[n+1]*z)/(8 if j else 1)
  c=[teal,violet][j];lo=['#EBF6F5','#F1ECFA'][j]
  for l in range(3):
   mid=x+135+l*271
   for i,k in enumerate(field['bi'][23+l]):
    ya=479+field['be'][i]*.385;yb=479+field['be'][i+1]*.385
    d.rectangle((mid-135,round(ya),mid+135,round(yb)),fill=mix(lo,c,min(1,v[k])))
   for i,k in enumerate(field['ni'][17+l]):
    a,b=field['e'][i:i+2];ya=479+a*.385;yb=479+b*.385
    ra=(200-.38*a)*.385;rb=(200-.38*b)*.385
    d.polygon([(mid-ra,ya),(mid+ra,ya),(mid+rb,yb+1),(mid-rb,yb+1)],fill=mix(lo,c,min(1,v[k])))
   link(im,[(mid-77,479),(mid-4,672),(mid+4,672),(mid+77,479)],c,2)
  link(im,[(x,479),(x,440),(x+812,440),(x+812,479)],c,2)
  for a,b in [(0,58),(212,329),(483,600),(754,812)]:link(im,[(x+a,479),(x+b,479)],c,2)
 label(im,104,949,'Elapsed time',33,muted,2);label(im,349,949,f'{tt/60:.1f} min',51,dark,0)
 I=np.interp(tt,field['t'],field['I']);label(im,1000,949,'Predicted current',33,muted,2);label(im,1335,949,f'{I:.2f} nA',51,dark,0)
 return im
def enzyme(s):
 im=base();p=im,s
 title(im,'How does levodopa produce a current?','We model binding and conversion at a tyrosinase film on a carbon electrode.')
 for i,(hd,body) in enumerate([('Levodopa binds to the enzyme.','The reaction forms dopaquinone.'),('The electrode reduces the product.','Each reduction transfers two electrons.'),('The current reflects turnover.','We assume full charge collection.')]):
  show(p,103,333+i*210,hd,43,[teal,violet,dark][i],0,i*2.55,mw=828)
  show(p,103,407+i*210,body,35,muted,5,i*2.55+.4,mw=811)
 label(im,1037,294,'Occupied enzyme sites',36,dark,2)
 x0,y0=1091,806
 t,b,_=D['cal']
 for fr in [0,10,20,30,40]:
  y=int(y0-fr*10)
  link(im,[(x0,y),(1800,y)],'#DEE7EB',2);label(im,x0-14,y,f'{fr}%',26,muted,5,'rm')
 for sec in [0,30,60,90,120]:
  x=x0+int(sec/120*700)
  label(im,x,y0+46,str(sec),28,muted,5,'mm')
 label(im,1442,916,'Time (s)',32,muted,5,'mm')
 T=120*min(1,max(0,s/8.4));x=np.linspace(0,T,450)
 pts=list(zip((x*700/120+x0).astype(int).tolist(),(y0-np.interp(x,t,b)*1000).astype(int).tolist()))
 link(im,pts,teal,7);circ(im,*pts[-1],10,teal)
 if T>=60:
  for yy in range(377,807,17): link(im,[(1441,yy),(1441,yy+8)],violet,2)
  label(im,1441,352,'Levodopa removed',28,violet,2,'mm')
 label(im,102,991,'Isolated enzyme test with 10 µM at the surface for 60 seconds, followed by a blank.',32,muted)
 return im
def compare(s):
 im=base();p=im,s;title(im,'Moving the electrode reduces peak current','Both simulations use 600 µm needles, a 10 µM input and 5.30 mm² of active area.')
 for j,(hd,c,pk) in enumerate([('Coating on the needles',violet,5.488),('Planar electrode behind a 100 µm backing',teal,1.222)]):
  y=306+j*218;label(im,103,y,hd,41,dark,2)
  w=1360*pk/5.488*smooth((s-.42-2*j)/1.31)
  if w>0:
   ImageDraw.Draw(im).rectangle((105,y+60,105+w,y+136),fill=c)
   label(im,142+w,y+99,f'{pk:.3f} nA',44,c,0)
 show(p,94,832,'22.3%',106,teal,0,4.42)
 show(p,483,811,'of the coated needles’ peak current.',48,dark,2,4.55,mw=1318)
 show(p,485,895,'The peak also arrived 5.33 minutes later.',41,muted,5,5.94)
 return im
def conclusion(s):
 im=background.copy();p=im,s
 label(im,103,104,'THE NEXT EXPERIMENT',32,mint,2)
 show(p,95,253,'9.81 minutes',115,white,0,0,'#10203B')
 show(p,103,392,'to fall below 10% of the second peak after the input returns to zero',52,white,5,.55,'#10203B',1712)
 show(p,103,501,'Two equal pulses, 500 µm needles and twice the baseline gel diffusivities',35,'#C7D5E2',5,1.6,'#10203B')
 show(p,102,673,'Will a 2:1 MeHA to HA blend meet that target?',57,mint,0,5.9,'#10203B')
 show(p,104,770,'Measure insertion strength and levodopa transport on the same batches.',40,white,5,7.24,'#10203B')
 show(p,104,981,'Dylan Owen-Cessna, Ashley Chen and Kasturirangan Iyengar',31,'#C7D5E2',5,8.11,'#10203B')
 return im
@lru_cache(None)
def pairs():
 a={r['case']:r for r in csvget('transient_enzyme/array/cases')}
 b={r['back_um']:r for r in csvget('candidate/pulses') if r['grid']=='1' and r['peak_uM']=='10' and r['wetted_um']=='350' and r['tip_d_um']=='20' and r['height_um']=='500' and r['back_um'] in ('0','100') and float(r['factor'])== (1 if r['back_um']=='0' else 2)}
 return [(100*float(d['peak1_nA'])/float(c['peak1_nA']),float(d['lag1_min'])-float(c['lag1_min'])) for c,d in ((a['proposal_w350_direct_c10_tau10'],a['proposal_w350_planar_b100_c10_tau10']),(b['0'],b['100']))]
def revised(s):
 im=base();p=im,s;d=ImageDraw.Draw(im)
 title(im,'Can the flat sensor retain more of the signal?','We compare each flat sensor with a coating on needles of the same size and shape.')
 cols=[slate,teal]
 for j,xc in enumerate([289,702]):
  col=[muted,teal][j];hi=[600,500][j];tip=[10,20][j];t=smooth((s-.36)/1.5) if j else 1
  label(im,xc,292,['Baseline','Revised'][j],42,col,0,'mm')
  a=132;bt=420+int(.66*(600-100*t if j else hi));r=round(.33*(10+10*t if j else 10))
  d.rectangle((xc-152,354,xc+152,420),fill=['#DCE5EC','#B7EBE3'][j])
  pts=[(xc-a,420),(xc-r,bt),(xc+r,bt),(xc+a,420)]
  d.polygon(pts,fill=['#DCE5EC','#B7EBE3'][j]);link(im,[(xc-152,420)]+pts+[(xc+152,420)],col,4)
  link(im,[(xc-152,420),(xc-152,354),(xc+152,354),(xc+152,420)],col,4)
  label(im,xc,876,str(hi)+' µm tall',35,col,2,'mm')
  label(im,xc,931,str(tip)+' µm tip diameter',30,muted,5,'mm')
 label(im,1001,296,'Peak current relative to direct coating',39,dark,0,maxw=822)
 for j,(ratio,lag) in enumerate(pairs()):
  y=426+j*252;col=[muted,teal][j];st=[0,3.15][j]
  show(p,1001,y-61,['Baseline','Revised'][j],36,col,2,st)
  length=ratio*15*smooth((s-st-.2)/1.23)
  if length>1:d.rectangle((1004,y,1004+round(length),y+69),fill=col)
  show(p,1026+round(ratio*15),y+31,'%.1f%%'%ratio,52,col,0,st+1.18)
  show(p,1000,y+120,'Peak arrived %.2f minutes later'%lag,32,muted,5,st+1.55)
 show(p,1000,879,'The revised design assumes double the',35,dark,2,1.85)
 show(p,1000,931,'levodopa diffusivity in both gel layers.',35,dark,2,2.11)
 return im

times=[7,8,10,9,9,15,13,9]
def movie(idx,preview=False):
 target=Path('part'+str(idx)+'.mp4')
 if idx==5:return
 useclip=idx==0 and Path('../Higgsfield_Concept.mp4').is_file()
 if useclip:
  ar=sp.Popen([ff,'-nostdin','-v','error','-i','../Higgsfield_Concept.mp4','-an','-vf','setpts=PTS-STARTPTS,fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,tpad=stop_mode=clone:stop_duration=0.25','-frames:v','210','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=sp.PIPE)
 if idx==1:
  ar=sp.Popen([ff,'-v','error','-i','../array/array.mp4','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=sp.PIPE)
 if not preview:
  dst=sp.Popen([ff,'-nostdin','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-s','1920x1080','-framerate','30','-i','pipe:0','-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-video_track_timescale','15360',str(target)],stdin=sp.PIPE)
 for k in range(times[idx]*F):
  if idx==1 or useclip: buf=ar.stdout.read(W*H*3)
  if preview and k!=int((times[idx]-.6)*F):continue
  s=k/F
  if useclip:im=opener(s,Image.frombytes('RGB',(W,H),buf))
  elif idx==1:im=design(s,Image.frombytes('RGB',(W,H),buf))
  else:im=[intro,None,heat,enzyme,compare,None,conclusion,revised][idx](s)
  if preview:im.resize((960,540),Image.Resampling.LANCZOS).save('test%d.png'%idx)
  else:dst.stdin.write(im.tobytes())
 if idx==1 or useclip:assert ar.wait()==0
 if not preview:dst.stdin.close();assert dst.wait()==0
if __name__=='__main__':
 for i in sys.argv[2:]:movie(int(i),sys.argv[1]=='preview')
