from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_TAB_ALIGNMENT, WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from timing import slides,clock
from pathlib import Path
doc=Document()
sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.left_margin=Inches(.82);sec.right_margin=Inches(.82);sec.top_margin=Inches(.8);sec.bottom_margin=Inches(.78)
sec.header_distance=Inches(.39);sec.footer_distance=Inches(.4)
W=6.86
c1='471577';c2='006A62';dark='142637';mute='485D71';black='101920'
def col(s):return RGBColor.from_string(s)
def style(n,sz,ld,above=0,below=0,clr=black,bold=False,italic=False):
 st=doc.styles[n] if n in doc.styles else doc.styles.add_style(n,WD_STYLE_TYPE.PARAGRAPH)
 st.font.name='Arial';st.font.size=Pt(sz);st.font.bold=bold;st.font.italic=italic;st.font.color.rgb=col(clr)
 pf=st.paragraph_format;pf.line_spacing=Pt(ld);pf.space_before=Pt(above);pf.space_after=Pt(below);pf.widow_control=True
 pf.keep_with_next=n in ['Title','Heading 1','Heading 2','Eyebrow','Cue']
 pp=st.element.get_or_add_pPr()
 for i in list(pp):
  if i.tag in [qn('w:pBdr')]:pp.remove(i)
 return st
style('Normal',13,17.2,0,5)
style('Title',26,31,0,10,'000000',True)
style('Heading 1',22,27,0,4,'121C2E',True)
style('Heading 2',15.4,19,9,3,c1,True)
style('Eyebrow',10.5,14,0,5,c2,True)
style('Cue',11.3,14.2,0,5,c2,False,True)
style('Navigation',9.3,11.8,0,0,mute,True)
style('Guide',12.4,16.2,0,5,black)
style('Schedule',10.9,15,0,0,black)
style('ShortAnswer',12.2,16.1,0,4,black)
style('Closer',11,15.1,8,0,mute)
def put(p,t,b=False,c=None,size=None):
 r=p.add_run(t);r.bold=b
 if c:r.font.color.rgb=col(c)
 if size:r.font.size=Pt(size)
 return r
def fld(p,name):
 x=OxmlElement('w:fldSimple');x.set(qn('w:instr'),name);p._p.append(x)
def tabs(p):p.paragraph_format.tab_stops.add_tab_stop(Inches(W),WD_TAB_ALIGNMENT.RIGHT)
ph=sec.header.paragraphs[0];ph.style='Navigation';tabs(ph)
put(ph,'NYU TANDON     /     BioMEMS AND MICROFLUIDICS',True,c1)
put(ph,'\tLEVODOPA PATCH     /     SPEAKING SCRIPT',True,mute)
ft=sec.footer.paragraphs[0];ft.style='Navigation';tabs(ft)
put(ft,'DYLAN   0:00          ASHLEY   6:00          KASTURIRANGAN   12:30',True,mute);put(ft,'\t',False);fld(ft,'PAGE');put(ft,'   /   ',True);fld(ft,'NUMPAGES')
def p(t,st='Normal'):return doc.add_paragraph(t,st)
def h(t):return p(t,'Heading 2')
def line(k,s,st='Guide'):
 q=p('',st);put(q,k+'   ',True,c1);put(q,s);return q
def newpage(n,m):
 a=p('','Eyebrow');a.paragraph_format.page_break_before=True;tabs(a);put(a,n,True);put(a,'\t'+m,True)
def block(k,ans):h(k);p(ans,'ShortAnswer')
p('Levodopa patch presentation script','Title')
p('Can a patch tell when a medicine level is falling? Our simulation suggests it can, but the signal lingers. The proposed design clears the recovery goal by only twelve seconds. Testing the gel and sensor together is the next step.','Guide')
h('The 20 minute plan')
t=doc.add_table(rows=4,cols=4);t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
cs=[2.65,1.23,1.84,1.14]
for c,w in zip(t.columns,cs):c.width=Inches(w)
for i,row in enumerate([['Presenter','Slides','Talk clock','Pages'],['Dylan Owen-Cessna','1 to 9','0:00 to 6:00','2 to 4'],['Ashley Chen','10 to 17','6:00 to 12:30','5 to 7'],['Kasturirangan Iyengar','18 to 27','12:30 to 19:00','8 to 10']]):
 for j,s in enumerate(row):
  c=t.cell(i,j);c.width=Inches(cs[j]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
  x=OxmlElement('w:shd');x.set(qn('w:fill'),c1 if not i else ('F2EFF8' if i%2 else 'F6F8FA'));c._tc.get_or_add_tcPr().append(x)
  q=c.paragraphs[0];q.style='Schedule';q.paragraph_format.space_before=Pt(5);q.paragraph_format.space_after=Pt(5)
  put(q,s,i==0 or j==0,'FFFFFF' if not i else dark)
q=p('Finish at 19:00. Keep one minute for pauses or switching speakers. Use page 11 only for questions.','Closer')
h('How to rehearse')
p('Read the black paragraphs aloud. The green lines are silent cues. Each purple heading shows when to begin that slide on a single running clock. Aim for about 110 to 115 spoken words a minute. Practice the two handoffs without resetting the timer.','Guide')
h('Set up the two videos')
line('Slide 6','Open Higgsfield_Application_and_Uptake.mp4 at 0:00. Play all 20 seconds after Dylan introduces it.')
line('Slide 25','Open Tracking_Levodopa.mp4 at 1:13. Play through 1:36. This excerpt covers the second rise, recovery and the proposed gel test.')
p('Both cues use the files in the project’s Video folder. Test the sound before presenting. If a clip does not play, use the alternate line on that slide’s script page and move on.','Guide')
h('Names and units to practice')
line('Levodopa','lee-voh-DOH-puh. Tyrosinase sounds like tie-ROH-sih-nays.','Guide')
line('Reading the symbols','Say “micrometers” for µm, “micromolar” for µM and “nanoamps” for nA. Read M1 as “model one.”','Guide')
pages=[
('Dylan Owen-Cessna','The question behind the patch',1,3),
('Dylan Owen-Cessna','How the patch would work',4,6),
('Dylan Owen-Cessna','Four models and two tests',7,9),
('Ashley Chen','From a mold to a patch',10,12),
('Ashley Chen','Strength and diffusion',13,14),
('Ashley Chen','From a molecule to a signal',15,17),
('Kasturirangan Iyengar','Comparing the two designs',18,20),
('Kasturirangan Iyengar','What happens when the level falls',21,23),
('Kasturirangan Iyengar','The experiment and the conclusion',24,27)]
for person,title,a,b in pages:
 newpage(person.upper()+'     /     SLIDES '+str(a)+' TO '+str(b),slides[a]['at']+'  to  '+slides[b]['end'])
 p(title,'Heading 1')
 for i in range(a,b+1):
  s=slides[i];q=p('','Heading 2');tabs(q)
  put(q,f"{i:02d}    {s['head']}",True,c1);put(q,'\t'+s['at'],True,c1,13)
  p(s['cue'],'Cue')
  for para in s['paras']:p(para)
  if i==6:line('If the video fails','“The tips enter the skin, the gel soaks up fluid and the medicine travels toward the flat sensor on top.”','Closer')
  if i==25:line('If the video fails','“The reading falls, then turns back up with the smaller pulse. A physical test will tell us if that rise is easy to see.”','Closer')
newpage('ALL PRESENTERS     /     SLIDES 28 TO 33','AFTER THE TALK')
p('Answers for likely questions','Heading 1')
p('Slides 28 and 29 list the papers. Slide 30 opens the backup section. Use only the answer you need.','Cue')
block('Why put the sensor behind the gel','We could make the flat sensor separately and test it before attaching it to the gel. That could save work if a part fails. We would have to measure cost and reliability to see whether the benefit is worth the weaker signal.')
block('How long after a dose would someone see a reading','Our clock starts in the skin fluid. The new design peaks about 10.9 minutes after the skin peak. Its direct comparison peaks about 7.3 minutes after it. The extra delay is about 3.7 minutes. We did not model the time from swallowing a pill to its arrival in skin fluid.')
block('Why does half the signal arrive before half the water','Some paths through the gel can carry drug while the rest of the gel is still filling. One measure tracks all the water in the patch. The other tracks the current at the electrode. They can reach halfway at different times.')
block('Slide 31    Which gel recipe won','We still need to measure each recipe. Two parts modified HA to one part regular HA is one option. We would compare it with three other recipes. We need the same batch to stay firm when dry and let the drug move quickly when wet.')
block('Slide 32    Does the wider tip really enter skin','The strength model checks bending. A wider tip may need a harder push. At 50 millinewtons per needle, the margin is 2.24. At 75 it drops to about 1.49. We would measure insertion force, depth and tip damage together.')
block('Slide 33    How small a change could we see','Across is the highest skin drug level. Up is the strongest first signal. The new design gives about twice the original signal for each extra unit of drug. At 0.2 micromolar we predict 51 picoamps. Our three-to-one goal requires the normal variation in a drug-free reading to stay below about 17 picoamps. We still have to measure that noise.')
doc.core_properties.title='Levodopa patch presentation script'
doc.core_properties.subject='Three presenters and a 20 minute BioMEMS talk'
doc.core_properties.author='BioMEMS project team'
doc.save('BioMEMS Levodopa Presentation Script.docx')
