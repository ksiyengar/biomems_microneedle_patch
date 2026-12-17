from pathlib import Path
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k=Kokoro('.speech/kokoro-v1.0.onnx','.speech/voices-v1.0.bin')
s=[
(0.35,5.20,'The patch places tiny hydrogel needles against the skin.'),
(5.35,9.9,'A flat sensor sits on top, outside the body.'),
(10.30,14.85,'The gel absorbs water from the surrounding interstitial fluid.'),
(14.95,19.83,'Levodopa can then diffuse through the gel toward the sensor.')]
score,rate=sf.read('score.wav')
score=score[:rate*20].copy()
def stamp(o):
 v=round(o*1000)
 return f'00:00:{v//1000:02},{v%1000:03}'
cc=[]
for i,(start,end,txt) in enumerate(s):
 a,r=k.create(txt.replace('Levodopa','Levo-dopa'),voice='af_heart',speed=1.0,lang='en-us')
 p=np.where(abs(a)>.005)[0];a=a[max(0,p[0]-500):p[-1]+1600]
 print(i,len(a)/rate,end-start,flush=True)
 assert r==rate
 if len(a)/rate>end-start:a=np.interp(np.linspace(0,len(a)-1,int((end-start)*rate)),np.arange(len(a)),a)
 a*=.106/np.mean(a*a)**.5
 a[-215:]*=np.linspace(1,0,215)
 o=int((start+(end-start-len(a)/rate)*.46)*rate)
 score[o:o+len(a)]+=a[:,None]
 pos=min([j for j,l in enumerate(txt) if l==' '],key=lambda j:abs(j-len(txt)/2))
 cc.append(str(i+1)+'\n'+stamp(o/rate)+' --> '+stamp((o+len(a))/rate)+'\n'+txt[:pos]+'\n'+txt[pos+1:])
Path('../Higgsfield_Application_and_Uptake.srt').write_text('\n\n'.join(cc)+'\n')
score[-rate*2:]*=np.linspace(1,0,2*rate)[:,None]**.58
sf.write('20s.wav',np.tanh(score*1.16)*.94,rate)
