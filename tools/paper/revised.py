from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align,WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement as OX
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
import os
root=Path(__file__).resolve().parent;os.chdir(root)
doc=Document()
sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.left_margin=sec.right_margin=Inches(.9)
sec.top_margin=Inches(.80);sec.bottom_margin=Inches(.76)
sec.header_distance=sec.footer_distance=Inches(.37)
def style(name,face='Times New Roman',size=11.5,bold=False,lead=14.45,before=0,after=5.4,keep=False,color='000000'):
 s=doc.styles[name] if name in doc.styles else doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
 s.font.name=face;s.font.size=Pt(size);s.font.bold=bold;s.font.color.rgb=RGBColor.from_string(color);s.font.italic=False
 font=s._element.get_or_add_rPr().rFonts
 for x in ('asciiTheme','hAnsiTheme','cstheme','eastAsiaTheme'):font.attrib.pop(qn('w:'+x),None)
 sf=s.paragraph_format;sf.line_spacing=Pt(lead);sf.space_before=Pt(before);sf.space_after=Pt(after);sf.keep_with_next=keep;sf.widow_control=True
 for el in list(s._element.get_or_add_pPr()):
  if el.tag in [qn('w:pBdr'),qn('w:contextualSpacing')]:el.getparent().remove(el)
 return s
style('Normal',size=11.5,lead=14.65,after=5.8);style('Title',size=20.5,lead=23,after=6,bold=True,keep=True)
style('Author line',size=11.4,lead=14,after=9)
style('Heading 1',size=16,bold=True,lead=19,before=4,after=5,keep=True)
style('Heading 2',size=12.3,bold=True,lead=15,before=3,after=3,keep=True)
style('Caption text',size=10.2,lead=12.35,after=6)
style('Equation text',face='Cambria Math',size=11.4,lead=19,after=5)
style('Data',face='Arial',size=9.5,lead=12.25,after=0)
style('Running',face='Arial',size=8.4,lead=11,after=0,color='465469')
style('References',size=10.8,lead=13.4,after=6)
def run(p,t,b=False):r=p.add_run(t);r.bold=b;return r
def furniture(p,left,right,page=False):
 p.style='Running';p.paragraph_format.tab_stops.add_tab_stop(Inches(6.67),WD_TAB_ALIGNMENT.RIGHT)
 run(p,left,True);run(p,'\t'+right)
 if page:
  f=OX('w:fldSimple');f.set(qn('w:instr'),'PAGE');p._p.append(f)
furniture(sec.header.paragraphs[0],'NYU TANDON     /     BIOMEMS AND MICROFLUIDICS','BE-GY 6523     •     FALL 2026')
furniture(sec.footer.paragraphs[0],'OWEN-CESSNA, CHEN AND IYENGAR','LEVODOPA MONITORING     /     ',True)
def p(t,lead=None,st='Normal'):
 a=doc.add_paragraph(style=st)
 if lead:run(a,lead+'  ',True)
 import re
 for val in re.split(r'(_off|_on|_cat|_lag|_w|_b)',t):
  r=run(a,val.lstrip('_') if val in ('_off','_on','_cat','_lag','_w','_b') else val)
  if val in ('_off','_on','_cat','_lag','_w','_b'):r.font.subscript=True
 return a
def title(t):a=doc.add_paragraph(t,style='Title');a.alignment=Align.CENTER
def h(t,br=False):
 a=doc.add_paragraph(t,style='Heading 1');a.paragraph_format.page_break_before=br
 if br:a.paragraph_format.space_before=Pt(0)
def sub(t):doc.add_paragraph(t,style='Heading 2')
def eq(t):
 a=doc.add_paragraph(style='Equation text');a.alignment=Align.CENTER
 import re
 for val in re.split(r'(_off|_on|_cat|_lag|_w|_b)',t):
  r=a.add_run(val.lstrip('_'))
  if val.startswith('_'):r.font.subscript=True
def cap(head,body,keep=False):
 a=p(body,head,'Caption text');a.paragraph_format.keep_with_next=keep
def image(items):
 a=doc.add_paragraph();f=a.paragraph_format;f.line_spacing=1;f.space_before=Pt(2);f.space_after=Pt(3);f.keep_with_next=True;a.alignment=Align.CENTER
 for j,(name,w,alt) in enumerate(items):
  if j:a.add_run('   ')
  shape=a.add_run().add_picture(str(root/'art'/name),width=Inches(w));shape._inline.docPr.set('descr',alt)
def table(data,widths,left=1,parent=doc,highlight=None):
 t=parent.add_table(rows=len(data),cols=len(widths));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
 for j,n in enumerate(widths):t.columns[j].width=Inches(n)
 props=t._tbl.tblPr
 bord=OX('w:tblBorders')
 for edge in ['top','left','bottom','right','insideH','insideV']:
  e=OX('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'5');e.set(qn('w:color'),'D9D9D9');bord.append(e)
 props.append(bord);mar=OX('w:tblCellMar')
 for ed,w in [('top',61),('bottom',61),('left',90),('right',90)]:
  e=OX('w:'+ed);e.set(qn('w:w'),str(w));e.set(qn('w:type'),'dxa');mar.append(e)
 props.append(mar)
 for i,row in enumerate(data):
  prop=t.rows[i]._tr.get_or_add_trPr();prop.append(OX('w:cantSplit'))
  if not i:prop.append(OX('w:tblHeader'))
  for j,v in enumerate(row):
   c=t.cell(i,j);c.width=Inches(widths[j]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   sh=OX('w:shd');sh.set(qn('w:fill'),'40235E' if i==0 else ('F1F5F8' if i%2==0 else 'FFFFFF'));
   if highlight and (i,j) in highlight:sh.set(qn('w:fill'),'D6EEEA')
   c._tc.get_or_add_tcPr().append(sh)
   pa=c.paragraphs[0];pa.style='Data';pa.alignment=Align.LEFT if j<left else Align.CENTER
   r=run(pa,v,not i or (highlight and (i,j) in highlight) or False);r.font.color.rgb=RGBColor.from_string('FFFFFF' if not i else '13293B')
def after(t,lead=None):
 a=p(t,lead);a.paragraph_format.space_before=Pt(6)
import subprocess,io,zipfile
from lxml import etree as ET
def eq(t):
 res=subprocess.run(['pandoc','-f','markdown','-t','docx'],input=('$$'+t+'$$').encode(),capture_output=True,check=True)
 with zipfile.ZipFile(io.BytesIO(res.stdout)) as z:
  m=ET.fromstring(z.read('word/document.xml')).find('.//{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath')
 assert m is not None, t
 a=doc.add_paragraph(style='Equation text');a.alignment=Align.CENTER;a.paragraph_format.line_spacing=1.07
 a._p.append(m)
def basic(t):
 a=p(t);a.alignment=Align.CENTER
def captable(label,body,rows,width,left=1,highlight=None):
 cap(label,body,True);table(rows,width,left=left,highlight=highlight)
def layout():
 t=doc.add_table(rows=1,cols=2);t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
 for j,w in enumerate([2.87,3.80]):
  t.columns[j].width=Inches(w);t.cell(0,j).width=Inches(w)
  t.cell(0,j).vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
 margins=OX('w:tblCellMar')
 for ed in ('top','bottom','left','right'):
  e=OX('w:'+ed);e.set(qn('w:w'),'30');e.set(qn('w:type'),'dxa');margins.append(e)
 t._tbl.tblPr.append(margins)
 a=t.cell(0,0).paragraphs[0];a.alignment=Align.CENTER;a.paragraph_format.line_spacing=1;a.paragraph_format.space_after=Pt(1)
 f=a.add_run().add_picture('art/cad.png',width=Inches(2.76))
 f._inline.docPr.set('descr','Positive mold master BM-01. Plan, elevation and dimensioned post detail from the project STEP model, in millimeters.')
 cell=t.cell(0,1);p0=cell.paragraphs[0];p0._p.getparent().remove(p0._p)
 table([['Feature (µm)','BM-01','BM-02','BM-03'],['Spacing','900','700','700'],['Height','1,000','600','500'],['Base diameter','600','400','400'],['Tip diameter','10','10','20'],['Plate or backing','500','100','100']],[1.45,.76,.76,.76],parent=cell)
 z=cell.paragraphs[-1];z.paragraph_format.space_after=Pt(0);z.paragraph_format.line_spacing=Pt(1)
title('Hydrogel Microneedles for Continuous Levodopa Monitoring in Interstitial Fluid')
a=doc.add_paragraph('Dylan Owen-Cessna, Ashley Chen and Kasturirangan Iyengar',style='Author line');a.alignment=Align.CENTER
p('Can a flat electrode behind 37 hydrogel microneedles follow levodopa as its concentration falls? In our simulation, the baseline patch retained 22.3% of a direct sensor’s peak current and took 12.83 min to recover. Shorter needles, wider tips and a twofold increase in assumed drug diffusivity raised the retained peak to 38.0% and cut recovery to 9.81 min. The candidate cleared our 10 min goal by just 12 s. We propose testing whether a gel that withstands insertion can also deliver this response.','Abstract')
h('Significance')
p('The benefit of a levodopa dose can vary as people with Parkinson’s disease absorb and clear the drug [1]. A single concentration could occur on either side of a peak. A wearable sensor could distinguish those two moments between blood draws, provided its own signal falls promptly when the drug level drops.')
p('In a five-participant pilot, the plasma and skin sensor profiles differed in timing by roughly 10 to 40 min [3]. The reported plasma peaks span approximately 0.2 to 6 µM in Figure 5 of Reynoso et al. [3]. We therefore test 0.2 to 10 µM, using 10 µM as an upper challenge. The clinical offset includes both blood-to-tissue transport and sensor delay. Our simulations start in dermal interstitial fluid (ISF), the liquid between skin cells, and estimate only the response from that boundary onward.')
captable('Table 1.','Published evidence behind the design. The last column identifies the question each study leaves for this patch.',[
['Study','What the authors demonstrated','Question for this design'],
['Goud et al. [2]','Electrodes on needles detected levodopa in a skin-like gel.','How much signal would a separate electrode lose?'],
['Reynoso et al. [3]','Microneedles tracked changes in five people with Parkinson’s disease.','How much extra delay would a gel layer add?'],
['Park et al. [4]','Swollen gel needles enabled detection of 1 µM levodopa after 3 min in pig skin.','Can the same gel clear one pulse and resolve the next?'],
['Zheng et al. [5]','Gel needles supplied a separate sensor for kidney disease markers.','Can this arrangement follow levodopa over time?'],
['Chew et al. [6]','Short cures weakened tips. Longer exposure reduced swelling.','Which gel stays strong and still admits enough fluid?']],[1.30,3.02,2.35],left=3)
sub('Central hypothesis and specific aims')
p('An intermediate blend of methacrylated hyaluronic acid (MeHA) and unmodified hyaluronic acid (HA) may retain enough dry strength for insertion while allowing rapid drug exchange after hydration.')
p('Measure how composition and ultraviolet curing change failure force, penetration, water uptake and loss of soluble HA.','Aim 1   Strength and swelling.')
p('Test how needle length, backing thickness and measured drug diffusivity affect current, delay and recovery against a direct sensor.','Aim 2   Transport and sensing.')
h('Innovation',True)
p('We separate the part that penetrates skin from the part that detects levodopa. The gel needles collect ISF while a flat, or planar, electrode sits on a thin gel backing outside the skin. This arrangement could let us inspect each molded array and calibrate each electrode before bonding them. It also keeps the enzyme coating away from the forces of insertion.')
image([('device.png',4.35,'Levodopa in dermal fluid crosses the exposed portion of the gel needle, then passes through the backing to tyrosinase on the flat carbon electrode.')])
cap('Figure 1. Proposed patch in cross section.','Three of 37 needles appear here. Blue dots represent levodopa. The arrow follows one possible path to the electrode. The reference and counter electrodes sit beside the working electrode, outside this schematic section.')
sub('How the patch produces a signal')
p('Water enters the dry gel. Dissolved levodopa then diffuses through the needles and backing to tyrosinase, an enzyme that converts levodopa to dopaquinone in the presence of oxygen. Reduction of dopaquinone at the carbon electrode transfers two electrons per molecule [2, 3]. A potentiostat measures the resulting current. We report its magnitude, so taller peaks mean a stronger signal.')
captable('Table 2.','The four models and their outputs. M1 screens dry geometry separately. M2 supplies hydration to M3 during startup. M3 and M4 exchange surface concentration and reaction flux.',[
['Model','Engineering question','Calculated output'],
['M1   Needle strength','How much force can a dry needle bear before it bends sideways?','Buckling force divided by the applied force per needle'],
['M2   Water uptake','How quickly does fluid fill the patch?','Time to half its water capacity'],
['M3   Drug diffusion','How easily can levodopa move into and out of the wet gel?','Drug concentration at the electrode over time'],
['M4   Enzyme response','How does drug at the surface produce an electrical reading?','Occupied enzyme sites and current over time']],[1.81,2.62,2.24],left=3)
sub('The cost of separating the two interfaces')
p('A flat sensor adds a bond that can fail and a path that can delay or weaken the signal. We compare each patch with a simulated direct coating on needles of the same geometry. We hold active area, skin input and enzyme properties constant within each pair.')
p('We would measure fabrication yield, cost per usable assembly and calibration drift after insertion for both designs. These tests would show whether simpler electrode fabrication offsets the loss in signal.')
h('Approach',True)
sub('Aim 1   Geometry and fabrication')
p('The CAD master has 37 posts in seven rows on a 6.6 mm square. We preserved that pattern and footprint. The baseline uses the height and base diameter of a published sampler [4]. Each patch requires new tooling because its spacing and dimensions differ from the master.')
layout()
cap('Figure 2 and Table 3. Master and simulated geometries.','The drawing shows the BM-01 master in millimeters. The table compares it with the baseline (BM-02) and candidate (BM-03) in micrometers. The master has a support plate. The devices have gel backings. We also tested a 200 µm backing in simulation.')
p('Pattern silicon by photolithography. Use deep reactive ion etching to form pillars, then an isotropic wet etch to sharpen them [7, 11]. Measure tip radius, height loss, pitch and roughness at the center and perimeter. Use etch coupons to adjust the mask and compensate for shrinkage. Compare dimensional variation and intact replica yield with a printed master.','Silicon master.')
image([('fab.png',4.68,'Fabrication sequence from the positive silicon pattern to a negative silicone mold, a filled mold and the released gel patch.')])
cap('Figure 3. Proposed replica molding sequence.','Cast degassed polydimethylsiloxane (PDMS) on a release-treated master. Peel and invert the cured mold, vacuum-fill it and meter the overfill with spacers to set the backing thickness. Dry and release the patch before ultraviolet (UV) curing.')
sub('Formulation and electrode integration')
p('At 50 mg/mL total polymer, test pure MeHA and MeHA to HA dry mass ratios of 4:1, 2:1 and 3:2. The 2:1 recipe contains 33.3 mg/mL MeHA and 16.7 mg/mL HA. Hold molecular weight and degree of methacrylation fixed. Add 0.5 mg/mL Irgacure 2959 and expose at 360 nm and 17 mW/cm² for 5 or 10 min (5.1 or 10.2 J/cm²) [6]. Four blends, two exposure times, two backings and three independent casts give 48 patches per geometry.')
p('Print carbon working and counter electrodes and a silver/silver chloride reference on an insulating support. Immobilize tyrosinase after UV curing. Seal the perimeter, keep the sensor face in contact with wet gel and inspect for trapped air or separation.')
h('Mechanical strength and molecular transport',True)
sub('M1   Strength during insertion')
p('We modeled each dry needle as a tapered elastic column fixed at the base. A total force of 1.85 N shared equally across 37 needles gives 50 mN per tip. We require a predicted buckling force at least twice that load. Published single-needle insertion tests motivate the force sweep [8]. The actual force for dry MeHA depends on tip shape and must be measured.')
eq(r'M=\frac{P_{\mathrm{cr}}}{F_{\mathrm{tip}}},\qquad P_{\mathrm{cr}}=E I_b\left(\frac{\rho\beta}{H}\right)^2')
p('Here E is dry stiffness, H is height, I_b describes resistance to bending at the base, ρ is the tip-to-base diameter ratio and β follows from the taper (Supplement A8). We evaluated 6,480 combinations of geometry, stiffness and loading.')
captable('Table 4.','M1 predictions for a 400 µm base and 50 mN per tip. Force and margin assume E = 1 GPa. We round the required stiffness up to the next 0.001 GPa.',[
['Height (µm)','Tip (µm)','Buckling force (mN)','Margin','Minimum E (GPa)'],
['600','10','20.47','0.41','4.885'],['500','10','29.48','0.59','3.393'],['600','20','77.79','1.56','1.286'],['500','20','112.02','2.24','0.893']],[1.16,.95,1.83,.98,1.75],highlight={(4,j)for j in range(5)})
after('Only the final row passes. If a wider tip needs 75 mN, its margin falls to 1.49. We would measure force, depth and fracture together. At fixed 700 µm spacing, neighboring bases touch if their diameter increases by a factor of 1.75.')
sub('Aim 2   Water uptake and levodopa diffusion with M2 and M3')
p('In a uniform region, Fick’s second law describes how water fraction u and levodopa concentration C change with position x and time t. The diffusivities D_w and D describe how easily each moves.')
eq(r'\frac{\partial u}{\partial t}=D_w\frac{\partial^2 u}{\partial x^2},\qquad \frac{\partial C}{\partial t}=D\frac{\partial^2 C}{\partial x^2},\qquad t_D\sim\frac{L^2}{D}')
p('Doubling a uniform path length L roughly quadruples the diffusion time. Our numerical model also accounts for changing needle area, uptake along the distal 350 µm of each shaft, resistance at the skin surface and lateral exchange in the dermis and backing (Supplement A1).')
sub('M4   Enzyme binding and current')
p('Let B count occupied sites per unit area and Cₛ denote surface concentration. Binding fills free sites. Release and conversion empty them. Only conversion produces a current.')
eq(r'\frac{dB}{dt}=k_1 C_s(B_{\max}-B)-(k_2+k_3)B,\qquad |I|=2F\eta\sum_i A_i k_3 B_i')
p('The rates k₁, k₂ and k₃ govern binding, release and conversion. We sum the signal over active areas Aᵢ, using the Faraday constant F and ideal collection efficiency η = 1. Startup uses a steady reaction law. Wet pulse tests track B over time (Supplement A3).')
h('Preliminary numerical results',True)
sub('Dry startup and repeated sensing measure different delays')
p('We first held the dermal boundary at 10 µM while a drug-free dry patch absorbed water. M2 predicts half water capacity at 11.78 min for the 100 µm backing and 22.50 min for the 200 µm backing. M2 through M4 predict half the final current at 12.26 and 24.75 min, respectively. Only the thinner backing meets both 15 min goals. At 10 min the thicker patch actually holds more water (2.36 versus 1.95 µL). Total uptake alone would favor the slower sensor.')
p('In the second test, all regions start wet and drug-free. We raise the skin fluid level to 10 µM at minutes 30 and 110 and return it to zero at minutes 75 and 155. M3 and M4 then predict the electrode response without an initial wait for water uptake.')
image([('response.png',6.6,'Left, the thin backing reaches half its steady signal earlier. Right, the baseline planar electrode peaks later and lower than the direct control.')])
cap('Figure 4. Predicted current with 600 µm needles.','Both panels show minutes along the horizontal axis. A. Dots mark half of each patch’s own steady current. B. Height shows current in nanoamps during two equal pulses. The planar backing is 100 µm thick. Active area is 5.30 mm² for each sensor.')
sub('Delay and recovery at the planar electrode')
p('The five-minute sampling interval in the clinical pilot [3] motivates our engineering goals. We allow at most 5 min of added peak delay versus the direct sensor and 10 min to recover after the final pulse. Recovery ends when current reaches 10% of its second peak and stays below that threshold. These are engineering targets.')
captable('Table 5.','Wet M3 and M4 simulations for two equal pulses. Lag starts at the first skin fluid peak. The extra lag compares each planar design with its own direct control, using unrounded values.',[
['Geometry and sensor','First peak (nA)','Lag (min)','Extra lag (min)','Recovery (min)'],
['Baseline direct','5.488','7.83','Reference','5.59'],['Baseline planar, 100 µm','1.222','13.17','5.33','12.83'],['Baseline planar, 200 µm','1.169','15.33','7.50','15.35'],['Candidate direct','6.730','7.25','Reference','4.67'],['Candidate planar, 100 µm','2.558','10.92','3.67','9.81']],[2.08,1.18,.94,1.22,1.25])
after('The baseline planar patch retains 1.222/5.488 = 22.3% of its direct peak and misses both timing goals. The candidate retains 2.558/6.730 = 38.0%. Its 3.67 min extra delay is the penalty for the gel path. Its total lag from the skin peak is 10.92 min. Neither value measures elapsed time from an oral dose.')
h('Design choice and experimental validation',True)
p('M3 and M4 compared heights of 450 to 600 µm at 1, 1.5, 2 and 2.5 times the baseline gel diffusivities. With a 100 µm backing and 10 µm tips, five of 16 designs met both timing goals (Table A4). All failed the M1 strength criterion. A 450 µm needle would need fluid contact along 78% of its length to maintain the assumed 350 µm wet depth.')
p('We therefore simulated a separate 500 µm design with 20 µm tips. We doubled the drug diffusivities to 6 × 10⁻¹⁰ m²/s in the needles and 4 × 10⁻¹⁰ m²/s in the backing. This combination cleared all five calculated criteria below. These changes affect both drug travel distance and exposed area. We cannot attribute the improvement to a specific gel recipe.')
captable('Table 6.','Predicted performance of the 37-needle patch. Both designs use a 100 µm backing and the same assumed load. Times are in minutes. Each row identifies the model that produced the prediction.',[
['Prediction and model','Baseline','Candidate','Goal'],
['M1   Dry strength margin','0.41','2.24','≥ 2'],
['M2   Time to half water capacity','11.78','8.65','≤ 15'],
['M2 to M4   Time to half steady current','12.26','6.22','≤ 15'],
['M3 and M4   Added peak delay','5.33','3.67','≤ 5'],
['M3 and M4   Recovery time','12.83','9.81','≤ 10']],[3.55,1,1.12,1],highlight={(i,2) for i in range(1,6)})
after('Recovery takes 9.807 min, leaving about 12 s. Lowering both gel diffusivities by 10% gives 10.02 min, a borderline result given a 3 s change on grid refinement. Slower enzyme clearance extends recovery to 11.86 min (Table A3).','Sensitivity to material properties.')
p('When a smaller 2 µM pulse follows a 10 µM pulse, the candidate still reads 0.461 nA at minute 80, or 18.0% of the first peak. Current falls to 0.174 nA near minute 92 and rises to 0.515 nA near minute 121. The dip and rise distinguish the second exposure in the simulated trace. A single reading could confuse it with residual signal (Figure A1).','Carryover in the wet patch.')
sub('Experiments that would decide whether to proceed')
p('Compare dry compression with insertion into layered film at a fixed speed. Measure penetration depth in a sectioned skin surrogate and reject any broken tips. Weigh blotted patches over time and correct for soluble HA loss. Measure drug passage through separate films and use each batch’s properties to predict the response of an independent array.')
p('Perfuse agarose with equal and unequal pulses. Measure the drug level near the tips independently. Compare the bare sensor, the sensor behind a gel film and the complete patch. Measure rising and falling responses at the same concentration to detect retention. Test dopamine, ascorbate, urate and carbidopa with enzyme-free and oxygen controls [3]. The predicted 51.2 pA peak at 0.2 µM requires blank noise below about 17 pA (Supplement A9).')
p('We would fabricate BM-02 alongside BM-03. The 2:1 recipe remains a hypothesis. Advance a blend only if matched casts pass insertion, uptake, recovery and noise tests. If the electrode responds slowly without gel, adjust the enzyme coating. If only the assembled device fails, check the backing thickness and gel contact first.','Design recommendation.')

h('Supplement A   Numerical modeling and validation',True)
sub('A1   M2 and M3 geometry and conservation laws')
p('The BM-01 master supplies the 37-post pattern. We use the dimensions of BM-02 or BM-03 in Table 3, with separate tapered needle columns and laterally connected dermis and backing layers. The 7 by 7 tile grid covers 43.56 mm², including spaces between needles. The remote boundary is 300 µm deeper than the tips. The standard case exposes the distal 350 µm to the dermis. Only the submerged surfaces exchange fluid. Other external faces are sealed except at the donor and working electrode.')
p('Let u denote local fractional hydration and φ the accessible water fraction at saturation. We solve for water first. Define v = max(u, 0.02). The partition coefficient K converts the equivalent aqueous concentration a to the dissolved concentration C = Ka. A small floor avoids singular storage in dry cells. The assumed local diffusivity is Dv².')
eq(r'\frac{\partial(\phi u)}{\partial t}=\nabla\cdot(\phi D_w\nabla u),\qquad \frac{\partial(\phi vKa)}{\partial t}=\nabla\cdot(\phi K D v^3\nabla a)')
p('Water flux is continuous with no extra interfacial resistance. Levodopa flux across dermis and gel is h times the difference in a across the interface. We add this resistance to those of neighboring half cells. The gel backing and needle share a and conserve flux at their junction. A homogeneous, fully wet region reduces to Fick’s second law.')
captable('Table A1.','Working assumptions for the simulations. The candidate changes the two gel diffusivities. All water diffusivities stay fixed. Material-specific values require measurements.',[
['Parameter','Dermis','Needle','Backing'],
['Water fraction φ','0.70','0.80','0.80'],['Partition K','1.00','0.80','0.80'],['Water D (10⁻⁹ m²/s)','0.872','2.30','0.80'],['Baseline drug D (10⁻¹⁰ m²/s)','3','3','2'],['Candidate drug D (10⁻¹⁰ m²/s)','3','6','4']],[2.96,1.21,1.25,1.25])
after('The baseline gel values are about 35% and 24% of the aqueous infinite-dilution estimate of 8.47 × 10⁻¹⁰ m²/s at 37 °C [9]. We vary these assumed values independently of polymer ratio. Swelling alone cannot determine a drug diffusivity. We set h = 2 µm/s. No pressure-driven flow or changing shape enters the calculation.')
sub('A2   Initial and boundary conditions')
p('Startup uses initially wet dermis equilibrated at 10 µM, a water boundary of u = 1 and solute-free dry gel. The hydrated control starts with u = 1 everywhere and solute-free gel. A steady enzyme law consumes substrate at the surface. In the separate pulse study, all regions start wet and free of drug, with empty enzyme sites. Linear interpolation joins donor levels of 0, 1, 0, 0, 1, 0 and 0 times the peak at minutes 0, 30, 75, 80, 110, 155 and 215. For the unequal pair the multiplier at minute 110 is 0.2.')
p('For each recipe we would measure D in a hydrated film of thickness L between a constant donor and a sink. For an ideal uniform slab, the late cumulative permeation line intersects the time axis at t_lag = L²/(6D). Measure K independently from the equilibrium gel-to-fluid concentration ratio. Use these estimates to rerun the full array model.','Testing the transport inputs.')
h('Supplement A   Sensing and numerical methods',True)
sub('A3   M4 enzyme binding and current')
p('Let B denote occupied sites per active area and Cₛ the free concentration at the reacting face. We add catalytic conversion to the reversible binding equation from Lecture 13 [11]. The rate constants k_on, k_off and k_cat correspond to k₁, k₂ and k₃, respectively. Positive flux enters the sensor. Bound substrate contributes to storage, whereas catalytic turnover contributes to current.')
eq(r'\frac{dB}{dt}=k_{\mathrm{on}}C_s(B_{\max}-B)-(k_{\mathrm{off}}+k_{\mathrm{cat}})B')
eq(r'J_{\mathrm{in}}=\frac{dB}{dt}+k_{\mathrm{cat}}B,\qquad |I|=2F\eta\sum_i A_i k_{\mathrm{cat}} B_i')
p('The reaction face concentration follows from the concentration drop across the terminal half cell. The dry startup study uses the quasi-steady limit J = Jₘₐₓ Cₛ/(Kₘ + Cₛ). Here Kₘ is the ratio of the combined off and catalytic rates to the association rate. The assumed 20 µM value is comparable in scale to 24.5 µM reported for a different tyrosinase electrode [10]. This comparison cannot calibrate the proposed coating.')
captable('Table A2.','Nominal reaction parameters. Values are assumptions unless defined as constants.',[
['Quantity','Value','Role'],
['Association rate','5 m³ mol⁻¹ s⁻¹','Binding from solution'],
['Release and turnover rates','0.05 s⁻¹ each','10 s washout constant'],
['Maximum site density','8 µmol/m²','Per active area'],
['Maximum flux','0.4 µmol/(m² s)','Site density × turnover rate'],
['Faraday constant F','96,485 C/mol','Charge per mole of electrons'],
['Collection efficiency η','1','Ideal one-pass collection']],[2.25,1.85,2.57])
after('We assume adequate oxygen and one two-electron reduction per catalytic event. Product recycling, oxygen depletion, interferents and incomplete charge collection can change the observed gain. Set the operating potential by voltammetry against the Ag/AgCl reference and test for reference drift during swelling.')
sub('A4   Matched area and numerical solution')
p('The baseline direct coating covers 5.297 mm² of wetted shafts and tips and consumes drug directly from the dermis. The planar control uses the same effective area, 12.16% of the 43.56 mm² footprint. Shorter needles retain that active area by reducing direct coverage. Where less surface is available we limit both sensors to the smaller area. This idealization does not resolve individual electrode traces.')
p('The baseline planar grid has 2,998 bulk cells including 36 axial cells per needle and eight layers through the backing. Backward Euler steps of 5 s conserve old solute mass during water uptake. A sparse solve updates the network. In the pulse solver, implicit binding and film transport give a local quadratic. We use its positive root and iterate to a relative network residual of 10⁻¹³.')
h('Supplement A   Independent analytical checks',True)
sub('A5   M4 binding at constant concentration')
p('With Cₛ clamped and an initially empty film, the site balance is a linear differential equation for occupancy θ = B/Bₘₐₓ. Define τ₀ as the inverse of the sum of release and turnover rates. Integration gives')
eq(r'\theta(t)=\frac{C_s}{K_m+C_s}\left[1-\exp\left(-\frac{(1+C_s/K_m)t}{\tau_0}\right)\right]')
p('At 10 µM with τ₀ = 10 s, occupancy tends to one third. Reaching 90% of that plateau means filling 30% of all sites. The formula gives 15.351 s and the numerical solver with a 0.025 s step gives 15.379 s, a difference of 0.029 s using full precision. When we remove drug at 60 s, the two times to 10% of the switch value are 23.026 and 23.055 s (Figure A2A). These checks isolate binding from gel transport.')
sub('A6   M3 and M4 diffusion with a reactive boundary')
p('As an independent reduction, take a fully hydrated slab of length L with constant D, no dermis and a dilute prescribed inlet. Write r = Jₘₐₓ/Kₘ, T = L²/D, Da = rL/D and α = k_cat τ₀. Solving the transformed diffusion equation with zero initial concentration gives a transfer function from inlet concentration to catalytic flux. For Laplace variable s and z² = sT,')
eq(r'G(s)=\frac{r}{(1+s\tau_0)\cosh z+\mathrm{Da}(1+s\tau_0/\alpha)\sinh(z)/z}')
p('Expanding the hyperbolic functions at zero gives the integrated pulse gain G(0) = r/(1 + Da). The output centroid minus the input centroid equals the negative logarithmic derivative at zero.')
eq(r'\Delta t_{\mathrm{centroid}}=\frac{\tau_0(1+\mathrm{Da}/\alpha)+T(1/2+\mathrm{Da}/6)}{1+\mathrm{Da}}')
p('For L = 800 µm, D = 3 × 10⁻¹⁰ m²/s, α = 0.5 and τ₀ = 10 s, Da = 53.33. The analytical centroid delay is 388.459 s. The 64-cell solver gave 388.502 s for a 0.001 µM pulse. Both gains round to 3.681 × 10⁻⁷ m/s. Centroid and peak delays measure different features of a waveform.')
sub('A7   Resolution and conservation')
p('Doubling the axial cell count and halving the step to 2.5 s changed the candidate peak from 2.558 to 2.570 nA and recovery from 9.807 to 9.755 minutes. The lateral grid stayed fixed. Across the 24 original pulse cases, maximum relative imbalance in supplied, stored and converted drug was below 1.4 × 10⁻¹¹. These checks test implementation and resolution. They cannot establish the physical validity of the assumed coefficients.')
p('In the startup calculation, reducing the step from 5 to 2.5 s changed interpolated threshold times by at most 3.8 s. Because the candidate with 10% lower drug diffusivity misses the recovery cutoff by less than one second, that case warrants additional refinement before classification.','Time step sensitivity.')
p('The binding and slab checks isolate individual parts of the calculation. Changing the assumed wetted length also changes the active area and the distance through gel. Physical measurements of insertion depth, contact area and binding speed are necessary to separate those effects.','Scope of verification.')
h('Supplement A   Mechanical screening and uncertainty',True)
sub('A8   M1 tapered needle calculation')
p('Let H, b and d denote dry height, base diameter and flat tip diameter. Set ρ = d/b, and let ξ run from zero at the bonded base to one at the free tip. A linear taper has diameter fraction q = 1 − (1 − ρ)ξ. Its area moment scales as q⁴. Under an axial dead load P, the lateral distance y to the tip load line satisfies the following moment balance.')
eq(r'y^{\prime\prime}+\frac{PH^2}{E I_b q^4}y=0,\quad y^\prime(0)=0,\quad y(1)=0,\quad I_b=\frac{\pi b^4}{64}')
p('A solution proportional to q sin[k(1/ρ − 1/q)] satisfies the tip condition, with k = H√(P/EI_b)/(1 − ρ). Primes denote derivatives with respect to ξ. Setting β = k(1/ρ − 1), the clamp condition gives the first root and load.')
eq(r'\beta+\tan^{-1}\left(\frac{\beta\rho}{1-\rho}\right)=\pi,\qquad P_{\mathrm{cr}}=E I_b\left(\frac{\rho\beta}{H}\right)^2')
p('The cylindrical limit is π²EI_b/(4H²). Independent numerical integration of the tapered equation with 4,096 intervals reproduced the 600 µm reference value of 20.4711 mN to within 10⁻⁸ relative error. The low aspect ratio and high local stress limit beam theory. Fracture, tip crushing, load redistribution and supported insertion require separate tests.')
sub('A9   M3 and M4 sensitivity to model assumptions')
captable('Table A3.','One change at a time for 500 µm needles with 20 µm tips, 100 µm backing and 10 µM pulses. The timing tests use added lag of at most 5 min and recovery of at most 10 min.',[
['Changed assumption','Peak (nA)','Added lag (min)','Recovery (min)'],
['Candidate','2.558','3.67','9.81'],['Both gel D values lower by 10%','2.435','3.83','10.02'],['Gel partition K = 0.60','2.201','3.75','10.07'],['Gel partition K = 1.00','2.838','3.58','9.61'],['Enzyme time τ₀ = 60 s','2.534','3.67','11.86'],['Wetted length = 250 µm','1.590','3.25','6.94']],[2.62,1.07,1.49,1.49])
after('For the enzyme sweep we held Kₘ and maximum flux constant. Changing τ₀ therefore also changes the implied site density. Less wetted area changes both available active area and dermal geometry. Its shorter recovery comes with a 38% fall in peak current. A fast response alone would favor weak signals.')
p('For the low-concentration check, M3 and M4 predict 51.2 pA at 0.2 µM. Our criterion is peak current greater than three times the standard deviation of blank current. This sets a noise budget of 51.2/3 ≈ 17 pA before drift or interference. The experimental detection limit remains unknown.')
p('For inputs of 0.2, 0.5, 1, 2, 5 and 10 µM, the approximate first-peak sensitivities are 0.122 nA/µM for the baseline planar sensor, 0.256 for the candidate and 0.549 for the baseline direct coating (Figure A2B). At 0.2 µM the two planar designs give 24.5 and 51.2 pA, respectively.')
h('Supplement A   Design comparisons and test inputs',True)
sub('A10   Timing screen for a wet patch')
import json
d=json.loads(Path('data.json').read_text())
screen=[['Height','1× D','1.5× D','2× D','2.5× D']];marks=set()
for i,H in enumerate([450,500,550,600],1):
 scale,rec,lag,peak=d[f'd{H}']; assert scale==[1,1.5,2,2.5]
 screen.append([f'{H} µm']+[f'{v:.2f}' for v in rec])
 marks.update((i,j+1)for j,v in enumerate(rec) if v<=10 and lag[j]<=5)
assert len(marks)==5
captable('Table A4.','Recovery in minutes for M3 and M4. Each row fixes needle height. Each column scales drug diffusivity in the needle and backing together. Bold cells pass both timing goals. All tips are 10 µm wide.',screen,[1.43,1.31,1.31,1.31,1.31],highlight=marks)
after('For the 500 µm needle at 2× D, widening the tip from 10 to 20 µm changes recovery from 9.86 to 9.81 min and the M1 margin from 0.59 to 2.24. The larger strength margin drove this choice.')
image([('unequal.png',6.59,'Imposed skin concentration pulses at 30 and 110 minutes, followed by a comparison between the unequal input and predicted current on a relative scale.')])
cap('Figure A1. Prescribed inputs and predicted carryover.','A. The first pulse peaks at 10 µM in both tests. The second reaches either 10 or 2 µM. B. The dashed input and solid M3 and M4 current each use their own first peak as 100% (10 µM and 2.558 nA). The dot marks the current at minute 80, when the second pulse starts.')
sub('A11   Binding verification and signal sensitivity')
image([('verification.png',6.59,'Analytical and numerical estimates of enzyme occupancy match closely. First peak current increases with peak skin concentration for the direct and planar designs.')])
cap('Figure A2. Isolated and coupled sensor predictions.','A. The percentage of occupied sites falls when surface concentration drops from 10 µM to zero at 60 s. B. Each point pairs the peak skin fluid level with the first peak current. The direct coating uses baseline geometry.')
h('Supplement B   Individual contributions and AI use',True)
sub('Planned presentation roles for team review')
p('These assignments cover the presentation. The authors have yet to confirm their individual contributions to the underlying research, simulations, design and writing.')
sub('Dylan Owen-Cessna')
p('Dylan’s proposed section covers the clinical motivation, prior research, the device concept and the four model questions. It distinguishes first use of a dry patch from continuous tracking after hydration.')
sub('Ashley Chen')
p('Ashley’s proposed section covers fabrication, the master and patch dimensions, the mechanical and transport equations, enzyme sensing and the comparison of dry startup times.')
sub('Kasturirangan Iyengar')
p('Kasturirangan’s proposed section compares the two sensor architectures and presents the design screen, the response to a smaller second pulse, the numerical checks and the proposed validation experiments.')
sub('Use of generative AI')
p('We used ChatGPT and Codex to organize literature and course materials, develop the mathematical models, write and run Python code, examine analytical limits and prepare the manuscript, figures, slides and speaking notes. We used Higgsfield for conceptual video scenes in the presentation.')
p('Figures 1 and 3 are AI-assisted illustrations of the proposed device and molding sequence. Figure 2 uses the geometry of the project STEP master. Figures 4, A1 and A2 plot model inputs, calculated solutions and simulation results. The clinical observations in Table 1 come from the cited studies. The project reports no new human measurements, physical insertion tests or fabricated sensor performance.')
sub('Model files and numerical checks')
p('The M1 force estimates use the tapered-column calculation in mechanics.py. The dry M2 through M4 comparison uses startup.py. The wet M3 and M4 calculations use simulate_array_enzyme.py, window.py, candidate.py and robustness.py. The analytical comparisons in A5, A6 and A8 use the same model limits and outputs as the corresponding numerical tests.')
p('All authors must review the individual statements, technical assumptions, citations and numerical comparisons before approving the final submission.')

h('References',True)
refs=[
('Bloem BR, Okun MS, Klein C. Parkinson’s disease. Lancet. 2021. 397, 2284–2303.','10.1016/S0140-6736(21)00218-X'),
('Goud KY et al. Wearable electrochemical microneedle sensor for continuous monitoring of levodopa: Toward Parkinson management. ACS Sensors. 2019. 4, 2196–2204.','10.1021/acssensors.9b01127'),
('Reynoso M et al. Microneedle-based continuous levodopa monitoring in patients with Parkinson’s disease. ACS Sensors. 2026. 11, 7517–7530. Figures 2 and 5.','10.1021/acssensors.6c02083'),
('Park S et al. Highly-sensitive single-step sensing of levodopa by swellable microneedle-mounted nanogap sensors. Biosensors and Bioelectronics. 2023. 220, 114912.','10.1016/j.bios.2022.114912'),
('Zheng L et al. Microneedle coupled epidermal sensor for multiplexed electrochemical detection of kidney disease biomarkers. Biosensors and Bioelectronics. 2023. 237, 115506.','10.1016/j.bios.2023.115506'),
('Chew SWT et al. A self-adhesive microneedle patch with drug loading capability through swelling effect. Bioengineering and Translational Medicine. 2020. 5, e10157.','10.1002/btm2.10157'),
('Li Y et al. Fabrication of sharp silicon hollow microneedles by deep-reactive ion etching towards minimally invasive diagnostics. Microsystems and Nanoengineering. 2019. 5, 41. Figure 5.','10.1038/s41378-019-0077-y'),
('Römgens AM et al. Monitoring the penetration process of single microneedles with varying tip diameters. Journal of the Mechanical Behavior of Biomedical Materials. 2014. 40, 397–405.','10.1016/j.jmbbm.2014.09.015'),
('Barros MCF et al. Mass transport techniques as a tool for a better understanding of the structure of L-Dopa in aqueous solutions. International Journal of Pharmaceutics. 2013. Table 3.','10.1016/j.ijpharm.2013.02.049'),
('Aliya et al. Sulfonated starch-graft-polyaniline@graphene electrically conductive nanocomposite: Application for tyrosinase immobilization. Biosensors. 2022. 12, 939. Section 3.2.3.','10.3390/bios12110939'),
('Song Y. BioMEMS and Microfluidics. NYU Tandon School of Engineering, Fall 2026. Lectures 3 and 4 on etching and replica molding, Lecture 6 on diffusion, Lecture 8 on numerical simulation, and Lecture 13 on molecular binding modeling, printed slide 22.','')]
for i,(descr,doi) in enumerate(refs,1):
 a=p(descr,'['+str(i)+']','References');a.paragraph_format.left_indent=Inches(.33);a.paragraph_format.first_line_indent=Inches(-.33);a.paragraph_format.keep_together=True
 if doi:
  a.add_run(' ');url='https://doi.org/'+doi;link=OX('w:hyperlink');link.set(qn('r:id'),a.part.relate_to(url,RT.HYPERLINK,is_external=True))
  r=run(a,url);r.font.size=Pt(10.3);r.font.color.rgb=RGBColor.from_string('245275');link.append(r._r);a._p.append(link)
doc.core_properties.title='Hydrogel microneedles for continuous levodopa monitoring in interstitial fluid'
doc.core_properties.author='Dylan Owen-Cessna, Ashley Chen and Kasturirangan Iyengar'
doc.save('BioMEMS_Levodopa_Proposal.docx')
