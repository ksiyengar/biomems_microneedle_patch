import numpy as np,soundfile as sf,math,json,textwrap
from pathlib import Path
rate=24000;duration=96;N=duration*rate
sound=np.zeros((N,2),dtype=float)
def place(start,v,pan):
 i=int(start*rate);n=min(len(v),len(sound)-i)
 if n<=0:return
 sound[i:i+n]+=v[:n,None]*np.sqrt([1-pan,1+pan])
def freq(m):return 440*2**((m-69)/12)
def note(m,start,L,vol,pan,pad=False):
 x=np.arange(int(rate*L))/rate
 v=freq(m);fade=np.minimum(1,np.maximum(0,(L-x)/.5))
 if pad:
  wave=(np.sin(2*np.pi*x*v+.22*np.sin(4*x))+.32*np.sin(2*np.pi*x*(2*v+.32))+.19*np.sin(2*np.pi*x*(3*v-.23)))
  env=np.sin(np.pi*x/L)**2
 else:
  wave=(np.sin(2*np.pi*x*v)+.41*np.exp(-2.1*x)*np.sin(2*np.pi*x*(v*2.003))+.18*np.exp(-4.3*x)*np.sin(2*np.pi*x*v*3.99))
  env=(1-np.exp(-x/.02))*np.exp(-1.16*x)
 place(start,wave*env*fade*vol,pan)
# Quiet, original electric-piano motif and slow suspended chords.
chords=[[38,50,57,61,64],[33,49,56,59,64],[35,50,54,57,61],[31,50,54,57,59]]
for k in range(24):
 st=k*4.1
 ch=chords[k%4]
 for j,m in enumerate(ch):
  note(m,st+.06*j,6.8,.0064,[0,-.41,.28,.53,-.21][j],True)
 for j,di in enumerate([1,3,2,4]):
  if j==1 and k%3==1:continue
  note(ch[di]+(12 if j>0 else 0),st+.25+[0,.76875,2.05,3.075][j],3.6,.0135 if j!=0 else .017,(-1)**j*.24)
  if j in (0,3):note(ch[di]+(12 if j>0 else 0),st+.65+[0,.76875,2.05,3.075][j],2.9,.0028,(-1)**(j+1)*.5)
sound*=np.minimum(1,np.maximum(0,(duration-.12-np.arange(N)/rate)/3.55))[:,None]
sf.write('score.wav',sound,rate)
def wrap_cc(t):
 if len(t)<=42:return t
 pts=[i for i,c in enumerate(t) if c==' ' and max(i,len(t)-i-1)<=42]
 best=min(pts,key=lambda i:abs(len(t)-2*i)+(15 if t[:i].split()[-1] in ('a','the','of','at','for','and','to','with') else 0))
 return t[:best]+'\n'+t[best+1:]
def stamp(v):
 v=round(v*1000);return f'00:{v//60000:02}:{v//1000%60:02},{v%1000:03}'
cc=[];transcript=[]
segments=json.loads(Path("script.json").read_text())
for i,(start,lim,words) in enumerate(segments):
 a,r=sf.read('narr%d.wav'%i)
 assert r==rate
 rms=(np.mean(a*a))**.5;a=.108*a/rms
 start+=max(0,(lim-start-len(a)/rate)*.43);end=start+len(a)/rate
 assert end<lim+.05
 a[:125]*=np.linspace(0,1,125);a[-180:]*=np.linspace(1,0,180)
 place(start,a,0)
 transcript.append(f'{stamp(start)[:8]}  {words}')
 cuts=[['as it rises'],['A separate'],['flat against','and the sensor'],['micrometers','The tips'],['Watch levodopa','and across'],['into dopaquinone','The flat electrode'],['the flat sensor','of the peak'],['and twice','the flat sensor','of its matched'],['almost eleven'],['but current'],['with the smaller'],['the model','in just'],['a two-to-one','without losing']][i]
 split=[0]+[words.index(k) for k in cuts]+[len(words)]
 for j,(a,b) in enumerate(zip(split,split[1:])):
  cc.append(str(len(cc)+1)+'\n'+stamp(start+a/len(words)*(end-start))+' --> '+stamp(start+b/len(words)*(end-start)-.016)+'\n'+wrap_cc(words[a:b].strip()))
Path('../Tracking_Levodopa.srt').write_text('\n\n'.join(cc)+'\n')
Path('../Narration.txt').write_text('Tracking levodopa\n\n'+'\n\n'.join(transcript)+'\n')
sound=np.tanh(sound*1.16)*.94
sf.write('mix.wav',sound,rate)
