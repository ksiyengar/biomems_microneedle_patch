import film as f,sys
from film import *
os.chdir(Path(__file__).parent)
def application(im,s,video):
 title(im,'Applying the patch','The sensor stays above the skin. Only the gel tips enter the tissue.')
 Y=232
 im.paste(video,(664,Y))
 d=ImageDraw.Draw(im)
 t=smooth((s-2.16)/1.64)
 h=round(391+169*t)
 # Schematic to the same aspect ratios as a 500 micrometer needle
 d.rectangle((104,630,565,724),fill='#F9DFD2')
 d.rectangle((104,630,565,642),fill='#F0BEA7')
 for j in range(3):
  x=159+174*j
  d.polygon([(x-50,h+32),(x+50,h+32),(x+3,h+157),(x-3,h+157)],fill='#69C5BF')
  link(im,[(x-50,h+32),(x-3,h+157),(x+3,h+157),(x+50,h+32)],teal,3)
 d.rectangle((104,h+7,565,h+32),fill='#69C5BF')
 d.rectangle((104,h-9,565,h+7),fill=dark)
 label(im,104,307,'Planar electrode',36,dark,2)
 link(im,[(173,348),(173,h-1)],dark,3)
 circ(im,173,h-1,6,'#F4CC78')
 label(im,104,807,'Hydrogel needles',36,teal,2)
 link(im,[(300,763),(300,735),(333,h+92)],teal,3)
 circ(im,333,h+92,6,teal)
 label(im,103,985,'Concept illustration',32,dark,2)
 label(im,665,950,'AI video by Higgsfield. Patch shown enlarged.',30,muted)
 return im
def generate():
 src=sp.Popen([ff,'-nostdin','-v','error','-i','../Higgsfield_Application.mp4','-an','-vf','scale=1152:648:flags=lanczos','-frames:v','240','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=sp.PIPE)
 enc=sp.Popen([ff,'-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-framerate','30','-i','pipe:0','-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-video_track_timescale','15360','application.mp4'],stdin=sp.PIPE)
 for k in range(240):
  buf=src.stdout.read(1152*648*3)
  im=application(base(),k/30,Image.frombytes('RGB',(1152,648),buf))
  if k in (45,162,222):im.resize((960,540),Image.Resampling.LANCZOS).save('app%d.png'%k)
  enc.stdin.write(im.tobytes())
 enc.stdin.close()
 assert src.wait()==enc.wait()==0
if __name__=='__main__':generate()
