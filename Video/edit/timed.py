from pathlib import Path
import json,shutil
p=Path('speak.py')
s=Path('prev80/speak.py').read_text()
t=json.loads(Path('prev80/script.json').read_text())
first=t[:2]
new=[[15.18,22.75,'In this concept, the patch sits flat against the skin, with the gel tips underneath and the sensor on top.'],[23.20,30.76,'We assume three hundred fifty micrometers of contact. The tips absorb water from interstitial fluid first.'],[31.16,40.77,'The first minute has passed. Watch levodopa diffuse through the hydrated gel and across the backing, toward the flat electrode.']]
t=first+new+[[round(a+16,2),round(b+16,2),c] for (a,b,c) in t[3:]]
for k in range(5,len(t)):shutil.copy2('prev80/narr%d.wav'%(k-2),'narr%d.wav'%k)
Path('script.json').write_text(json.dumps(t,indent=2))
p.write_text(s[:s.index('script=[')]+'script='+json.dumps(t,indent=2)+s[s.index("\nPath('script.json')"):].replace(" voice='af_heart'"," if __import__('sys').argv[1:] and str(ix) not in __import__('sys').argv[1:]:continue\n voice='af_heart'"))
s=Path('prev80/mix.py').read_text().replace('duration=80','duration=96').replace('range(20)','range(24)').replace("['As the gel','and across']","['flat against','and the sensor'],['micrometers','The tips'],['Watch levodopa','and across']")
Path('mix.py').write_text(s)
