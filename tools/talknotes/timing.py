from pathlib import Path
def clock(t):return f'{t//60}:{t%60:02d}'
slides={}
t=0
for l in Path('lines.txt').read_text().splitlines():
 if '|' in l:
  n,h,tim,c=l.split('|');n=int(n);tim=int(tim);slides[n]=dict(n=n,head=h,cue=c,sec=tim,at=clock(t),end=clock(t+tim),paras=[]);t+=tim
 elif l.strip():slides[n]['paras'].append(l)
if __name__=='__main__':
 for i,s in slides.items():
  k=len(' '.join(s['paras']).split());print(i,s['at'],s['sec'],k,round(60*k/(s['sec']-{6:20,25:23}.get(i,0))))
 for a,b in [(1,9),(10,17),(18,27)]:
  print(a,b,sum(len(' '.join(s['paras']).split()) for i,s in slides.items()if a<=i<=b))
