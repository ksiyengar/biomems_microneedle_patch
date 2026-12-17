from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import ctypes as ct, os,sys,subprocess,math
f=np.load('../edit/startup.npz')
e=f['e']; be=f['be']
depth=np.r_[.5*(be[:-1]+be[1:]),.5*(e[:-1]+e[1:])]
ids=np.concatenate((f['bi'][23:26],f['ni'][17:20]),axis=1)
assert np.allclose(f['tiles'][23:26], f['x'][17:20])
u=f['u'][:13,ids]
assert np.array_equal(f['t'][:13], np.arange(13)*5)
render=ct.CDLL('./layers.dylib').frame
render.argtypes=[ct.c_void_p,ct.c_float,ct.c_float,ct.c_void_p]; render.restype=None
dark='#11243A'; muted='#42586C'; teal='#006D6B'; violet='#54178C'
@lru_cache(None)
def font(z,i): return ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc',z,index=i)
def smooth(p):return .5-.5*math.cos(math.pi*max(0,min(1,p)))
def frame(fr):
 sec=fr/30
 s=smooth(sec/5)
 rootZ=-604+454*smooth((sec-.25)/2.55)
 tt=60*min(1.,max(0.,(sec-3)/4.65))
 n=min(11,int(tt/5)); alpha=tt/5-n
 a=u[n]*(1-alpha)+u[n+1]*alpha
 water=np.ascontiguousarray([np.interp(np.arange(-100,501),depth,row) for row in a],dtype='f4')
 buf=np.full((1080,1920,3),255,np.uint8)
 render(buf.ctypes.data,s,rootZ,water.ctypes.data)
 img=Image.fromarray(buf)
 d=ImageDraw.Draw(img)
 def label(x,y,t,z=36,c=dark,i=5,align='lm'):d.text((x,y),t,fill=c,font=font(z,i),anchor=align)
 label(100,95,'Insertion and interstitial fluid uptake',66,dark,0)
 label(103,171,'Three of 37 needles in section. The insertion motion is illustrative.',35,muted)
 X=1412
 if sec<3:
  label(X,309,'Needle length',36,muted)
  label(X,383,'500 µm',76,dark,0)
  label(X,536,'Insertion depth',36,muted)
  label(X,610,f'{max(0,round(rootZ+500))} µm',76,teal,0)
  label(X,769,'Target contact',36,muted)
  label(X,843,'350 µm',76,dark,0)
 else:
  label(X,309,'Simulated time',36,muted)
  label(X,383,f'{round(tt)} s',76,dark,0)
  label(X,536,'Near the base',36,muted)
  label(X,610,f'{a[1,8]:.0%}',76,teal,0)
  label(X,769,'Near the tip',36,muted)
  label(X,843,f'{a[1,-1]:.0%}',76,teal,0)
  label(155,331,'Planar electrode',31,dark,0)
  d.line([(168,363),(168,427),(232,523)],fill=muted,width=3)
  d.ellipse((225,516,239,530),fill='#EBCA7A')
  label(708,331,'Hydrogel backing',31,teal,0)
  d.line([(720,363),(720,446),(806,563)],fill=teal,width=3)
  d.ellipse((799,556,813,570),fill=teal)
  label(103,1014,'Simulated local hydration',31,dark,0)
  label(565,1014,'0%',30,muted)
  for k in range(480):
   c=tuple(round(a+(b-a)*k/479) for a,b in zip((224,245,245),(0,105,112)))
   d.line((638+k,1002,638+k,1026),fill=c)
  label(1138,1014,'100%',30,muted)
 return img
if len(sys.argv)>1:
 for n in (0,75,230):
  im=frame(n); im.resize((1152,648),Image.Resampling.LANCZOS).save('sample%d.png'%n)
else:
 args='ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -an -c:v libx264 -preset fast -crf 15 -vf scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -video_track_timescale 15360 -movflags +faststart insertion.mp4'.split()
 p=subprocess.Popen(args,stdin=subprocess.PIPE)
 with ThreadPoolExecutor(max_workers=5) as ex:
  for i in range(0,240,10):
   for img in ex.map(frame,range(i,i+10)):p.stdin.write(img.tobytes())
   if i%30==0:print('frames',i,flush=True)
 p.stdin.close();sys.exit(p.wait())
