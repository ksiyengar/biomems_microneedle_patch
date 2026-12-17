from pathlib import Path
s=Path('film.py').read_text().replace('1424,802','1326,746').replace('536+round(99*s/7),149','527+round(115*s/7),167').replace('tt=600*smooth(s/9.35)','tt=60+540*smooth(s/9.35)').replace("title(im,'What happens as the patch hydrates?'", "title(im,'How does levodopa reach the electrode?'")
Path('film.py').write_text(s)
p=Path('finish.sh')
p.write_text(Path('prev80/finish.sh').read_text().replace('part1.mp4 part2.mp4','part1.mp4 application.mp4 ../insertion/insertion.mp4 part2.mp4').replace('Higgsfield concept footage in opening only','Higgsfield concept footage at 0 and 15 seconds').replace('tile=4x5','tile=4x6').replace('fps=1/4,scale=480:270','fps=1/4,scale=384:216'))
chapters=['Tracking levodopa','The 37-needle design','Applying the patch','Insertion and fluid uptake','Levodopa diffusion','From levodopa to current','Planar versus direct sensing','Geometry and gel diffusivity','The smaller second pulse','Recovery and experimental validation plan']
bounds=[0,7,15,23,31,41,50,59,68,83,96]
def save(fn,keys,bl):
 Path(fn).write_text(';FFMETADATA1\n'+''.join('[CHAPTER]\nTIMEBASE=1/1000\nSTART=%d\nEND=%d\ntitle=%s\n'%(a*1000,b*1000,title) for a,b,title in zip(bl,bl[1:],keys)))
save('chapters.ini',chapters,bounds)
save('closeup.ini',chapters[2:5],[0,8,16,26])
