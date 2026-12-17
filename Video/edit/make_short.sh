set -eu
cd "$(dirname "$0")"
BIN=$(dirname "$(command -v ffmpeg)")
F=$BIN/ffmpeg
python -B - <<'PY'
import re
from pathlib import Path
import numpy as np, soundfile as sf
def shift(m):
 t=int(m[1])*60+int(m[2])-15
 return '00:00:%02d,'%t
subs=Path('../Tracking_Levodopa.srt').read_text().strip().split('\n\n')[4:13]
short='\n\n'.join(str(i+1)+'\n'+re.sub('00:(\\d+):(\\d+),',shift,c.split('\n',1)[1]) for i,c in enumerate(subs))
Path('../Application_and_Absorption.srt').write_text(short+'\n')
audio,sr=sf.read('mix.wav')
x=audio[sr*15:sr*41].copy()
for i,k in [(0,.45),(1,1.17)]:
 n=int(k*sr)
 fade=np.sin(np.linspace(0,np.pi/2,n))[:,None]**2
 if i==0:x[:n]*=fade
 else:x[-n:]*=fade[::-1]
sf.write('short.wav',x,sr)
PY
printf "file '%s'\n" application.mp4 ../insertion/insertion.mp4 part2.mp4 > cut_short.txt
"$F" -hide_banner -v error -y -f concat -safe 0 -i cut_short.txt -i short.wav -i ../Application_and_Absorption.srt -f ffmetadata -i closeup.ini -map_chapters 3 -map 0:v -map 1:a -map 2:s -c:v copy -c:a aac -ar 48000 -b:a 192k -c:s mov_text -metadata:s:s:0 language=eng -disposition:s:0 0 -metadata title="Patch application and interstitial fluid absorption" -metadata comment="Higgsfield illustration, 37-needle model and synthetic narration" -movflags +faststart ../Application_and_Absorption.mp4
"$F" -v error -i ../Application_and_Absorption.mp4 -f null -
"$BIN/ffprobe" -v error -show_entries stream=codec_name,duration,nb_frames,width,height,avg_frame_rate -of csv ../Application_and_Absorption.mp4
