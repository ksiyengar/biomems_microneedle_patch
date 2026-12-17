from film import Image, ImageDraw, sp, np, ff, label, white, mint, smooth, Path
W=1280;H=720
matte=Image.new('RGB',(W,H),'#071A2E')
m=(1-(1-np.cos(np.pi*np.clip((np.arange(H)-488)/216,0,1)))/2*.99)
mask=Image.fromarray(np.repeat((255*m).astype(np.uint8)[:,None],W,axis=1))
dst=sp.Popen([ff,'-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','rgb24','-s','1280x720','-framerate','24','-i','pipe:0','-i','20s.wav','-i','../Higgsfield_Application_and_Uptake.srt','-map','0:v','-map','1:a','-map','2:s','-vf','scale=out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','4','-preset','fast','-crf','15','-c:a','aac','-b:a','192k','-ar','48000','-c:s','mov_text','-metadata:s:s:0','language=eng','-disposition:s:0','0','-metadata','title=Microneedle patch application and fluid uptake','-metadata','comment=AI-generated concept footage from Higgsfield. Synthetic English narration. Color illustrates hydration.','-movflags','+faststart','../Higgsfield_Application_and_Uptake.mp4'],stdin=sp.PIPE)
for j,fn in enumerate(['Application','Absorption']):
 process=sp.Popen([ff,'-nostdin','-v','error','-i','../Higgsfield_'+fn+'.mp4','-vf','scale=1280:724:flags=lanczos,crop=1280:720','-an','-frames:v','240','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
 for k in range(240):
  v=Image.frombytes('RGB',(W,H),process.stdout.read(W*H*3))
  v=Image.composite(v,matte,mask)
  label(v,60,608,['Applying the patch','Interstitial fluid uptake'][j],47,white,0)
  label(v,62,666,['Gel needles face the skin. The electrode stays above it.','Teal shows the gel absorbing water.'][j],25,mint,2)
  label(v,1221,668,'AI illustration at enlarged scale',21,'#D4DFEA',5,'rm')
  t=min(1,(k+1)/7 if j else (k+4)/11,(240-k)/7 if not j else (240-k)/14)
  if t<1:v=Image.blend(matte,v,smooth(t))
  if k in (162,218):v.resize((768,432),Image.Resampling.LANCZOS).save(f'view{j}_{k}.png')
  dst.stdin.write(v.tobytes())
 assert process.wait()==0
dst.stdin.close();assert dst.wait()==0
