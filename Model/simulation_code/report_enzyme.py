"""Render the four-page Supplement A draft with ReportLab and project plots."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/'results'/'transient_enzyme'


def equations(folder):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.mathtext import math_to_image
    from matplotlib.font_manager import FontProperties
    matplotlib.rcParams['mathtext.fontset'] = 'stix'
    items = {
        'gel': r'\frac{\partial c}{\partial t}=D\frac{\partial^2c}{\partial x^2},\qquad c(0,t)=c_{\rm in}(t),\qquad c(L,t)=c_s(t)',
        'binding': r'\frac{db}{dt}=k_{\rm on}c_s(b_m-b)-(k_{\rm off}+k_{\rm cat})b',
        'surface': r'-D\left.\frac{\partial c}{\partial x}\right|_{L}=\frac{db}{dt}+k_{\rm cat}b,\qquad |I|=2F\eta A\,k_{\rm cat}b',
        'parameters': r'K_M=\frac{k_{\rm off}+k_{\rm cat}}{k_{\rm on}},\quad J_{\max}=k_{\rm cat} b_m,\quad \tau_0=\frac{1}{k_{\rm off}+k_{\rm cat}},\quad \alpha=k_{\rm cat}\tau_0',
        'rise': r'\frac{b(t)}{b_m}=\frac{c_0}{K_M+c_0}\left(1-e^{-t/\tau_E}\right),\qquad \tau_E=\frac{\tau_0}{1+c_0/K_M}',
        'centroid': r'\Delta\bar{t}=\frac{\tau_0(1+\mathrm{Da}/\alpha)+T(1/2+\mathrm{Da}/6)}{1+\mathrm{Da}},\qquad G(0)=\frac{J_{\max}/K_M}{1+\mathrm{Da}}',
        'transfer': r'G(s)=\frac{J_{\rm cat}(s)}{C_{\rm in}(s)}=\frac{J_{\max}/K_M}{(1+s\tau_0)\cosh z+\mathrm{Da}(1+s\tau_0/\alpha)\sinh(z)/z}'
    }
    for name, expr in items.items():
        math_to_image('$'+expr+'$',folder/(name+'.png'),prop=FontProperties(size=16),
                      dpi=360,format='png',color='#1b2439')


if __name__=='__main__' and len(sys.argv)>1 and sys.argv[1]=='--equations':
    equations(Path(sys.argv[2]))
    sys.exit(0)

from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph

ink,grey,pur,teal,pal,grid = '#1b2439','#43566A','#532484','#006F70','#EEF6F6','#D7E0E7'
out=BASE/'Supplement_A_Transient_Enzyme.pdf'


def rows(name):
    with (BASE/name).open() as f:
        return list(csv.DictReader(f))


def tx(x,y,txt,font='R',sz=10,color=ink,align='left'):
    c.setFillColor(HexColor(color))
    c.setFont(font,sz)
    getattr(c,dict(left='drawString',right='drawRightString',center='drawCentredString')[align])(x,792-y,txt)


def line(y):
    c.setStrokeColor(HexColor(grid))
    c.setLineWidth(.65)
    c.line(43,792-y,569,792-y)


def write(y,txt,*,end=743,sz=10.35,lh=14.1,col=ink,x=43,w=526):
    p=Paragraph(txt,ParagraphStyle('p',fontName='R',fontSize=sz,leading=lh,textColor=HexColor(col)))
    _,h=p.wrap(w,1200)
    if y+h>end: print('Verify paragraph ending at',y+h,'expected by',end,txt[:35])
    p.drawOn(c,x,792-y-h)


def pic(path,y,w,limit):
    with Image.open(path) as src: iw,ih=src.size
    h=ih*w/iw
    if y+h>limit: print('Verify image',path.name,y+h,'expected by',limit)
    c.drawImage(str(path),(612-w)/2,792-y-h,w,h,mask='auto')


def eq(n,y,w,limit):
    pic(W/(n+'.png'),y,w,limit)


def title(page,tag,heading):
    tx(43,36,'BIOMEMS AND MICROFLUIDICS', 'B',9,pur)
    tx(569,36,'SUPPLEMENT A   /   '+tag,'B',8.7,grey,'right')
    if pdfmetrics.stringWidth(heading,'G',21)>526: print('Title long',heading)
    tx(43,76,heading,'G',21,pur)
    line(748)
    tx(43,766,'Levodopa microneedle patch     /     Numerical study     /     Draft','R',9,grey)
    tx(569,766,str(page)+'   /   4','B',9,pur,'right')


def header(y,txt):
    tx(43,y,txt,'B',13,teal)


def note(y,txt,end=741):
    write(y,txt,sz=9.35,lh=12.5,col=grey,end=end)


def table(y,widths,data,rowh=22,sz=9.4):
    assert sum(widths)==526
    for n,row in enumerate(data):
        c.setFillColor(HexColor(pur if n==0 else pal if n%2 else '#F5F5FA'))
        c.rect(43,792-y-rowh,sum(widths),rowh,fill=1,stroke=0)
        x=43
        for j,(name,width) in enumerate(zip(row,widths)):
            f='B' if n==0 or j==0 else 'R'
            if pdfmetrics.stringWidth(name,f,sz)>width-11: print('Verify cell',name)
            tx(x+7 if j==0 else x+width-7,y+rowh/2+3.2,name,f,sz,'#FFFFFF' if not n else ink,'left' if j==0 else 'right')
            x+=width
        y+=rowh


def intro():
    title(1,'GOVERNING EQUATIONS','How does binding change the signal?')
    write(96,'The patch separates sampling from sensing. Levodopa crosses a hydrated needle and backing before it reaches a planar electrode. We use the transient enzyme balance from Lecture 13 to ask how much delay each stage adds.',sz=11.2,lh=15.2,end=144)
    header(166,'1     Diffusion supplies the electrode')
    write(177,'In the uniform reference path, x increases from the interstitial fluid (ISF) to the electrode at L. The gel starts free of levodopa. Its sides are sealed. The inlet follows the imposed concentration, while the surface concentration emerges from the coupled solution.',end=220)
    eq('gel',230,302,275)
    header(294,'2     Bound levodopa can dissociate or react')
    write(305,'Let b denote occupied sites per unit area and b<sub>m</sub> the total active sites, both in mol/m². Initially b = 0. Free substrate at the surface binds vacant sites, and each complex can release substrate or form product.',end=337)
    eq('binding',346,248,382)
    eq('surface',391,299,433)
    write(444,'The proposed tyrosinase film stores and converts levodopa. We count only conversion toward current and assume immediate two-electron collection per product. A is active area, F is the Faraday constant and η = 1 is assumed collection efficiency. We sum catalytic flow over all faces for the array.',end=490)
    header(512,'3     Hold the steady response fixed while changing the kinetics')
    eq('parameters',528,393,568)
    write(578,'The quasi-steady control (QSS) has no stored surface mass and uses J<sub>max</sub> c<sub>s</sub> / (K<sub>M</sub> + c<sub>s</sub>). All cases use K<sub>M</sub> = 20 µM and J<sub>max</sub> = 4 × 10<super>−7</super> mol/(m² s) per unit active area. The assumed washout constants are 1, 10 and 60 s. We use α = 0.5 as the catalytic fraction and vary it separately in the slab.',end=625)
    write(635,'<b>Interpretation.</b> These are hypothetical pairs of kinetic rates and site loadings. Holding the steady curve fixed requires changing active site density as turnover changes. No measured rate constants or MeHA:HA recipe assignments enter this comparison.',end=682)
    line(696)
    note(705,'Source    Yujing Song, BioMEMS and Microfluidics, Lecture 13, Molecular Binding Modeling, printed slide 22 (PDF page 13). Our coordinate points toward the electrode, which reverses the gradient sign relative to the slide.')
    c.showPage()


def verification():
    title(2,'ANALYTICAL VERIFICATION','Two independent checks of the solver')
    header(107,'1     Clamp the surface concentration and remove the gel')
    write(119,'For a step to a fixed c<sub>0</sub>, the binding equation becomes a linear first-order equation. During washout at zero free concentration, occupancy decays from its switching value as exp(−Δt / τ<sub>0</sub>).',end=150)
    eq('rise',158,310,204)
    pic(BASE/'electrode_check.png',209,526,377)
    a=next(r for r in rows('verification/fixed_surface.csv') if r['tau0_s']=='10' and r['surface_uM']=='10' and r['steps_per_tau0']=='400')
    note(383,'At 10 µM, τ<sub>0</sub> = 10 s, 1 mm² active area and a 0.025 s step, the exact and computed rise times to 90%% were %.2f and %.2f s. Washout to 10%% took %.2f and %.2f s. The largest error at 400 steps per τ<sub>0</sub> was 0.275%% of steady current or less across 2, 10, 20 and 100 µM.'%tuple(float(a[k]) for k in ['analytical_t90_s','numerical_t90_s','analytical_washout_to_10pct_s','numerical_washout_to_10pct_s']),426)
    header(451,'2     Predict the delay of a dilute pulse through the coupled path')
    write(463,'For c<sub>s</sub> much smaller than K<sub>M</sub>, linearize the surface balance and solve the diffusion equation in Laplace space. Set T = L²/D, z² = sT and Da = J<sub>max</sub> L / (K<sub>M</sub> D). Expanding the transfer function near s = 0 gives the output minus input centroid time, −G′(0)/G(0), and the ratio of integrated flux to integrated concentration.',end=509)
    eq('transfer',515,395,552)
    eq('centroid',561,351,600)
    rs=[r for r in rows('verification/dilute_pulse.csv') if r['tau0_s']=='60']
    table(608,[97,153,145,131],[['Cells','Exact centroid lag','Computed lag','Absolute error']]+
          [[r['cells']]+[f'{float(r[k]):.3f} s' for k in ['analytical_centroid_lag_s','numerical_centroid_lag_s','abs_error_s']] for r in rs],20.5)
    note(701,'The 0.001 µM test used L = 800 µm, D = 3 × 10<super>−10</super> m²/s, τ<sub>0</sub> = 60 s and a six-hour window. Centroid lag measures the shift in the pulse’s average time. The design study uses peak lag. Neither test establishes experimental accuracy.')
    c.showPage()


def array_page():
    title(3,'MATCHED ARRAY COMPARISON','How much delay does the gel add?')
    write(95,'The simulated 37-needle patch starts hydrated and free of levodopa. Two triangular ISF pulses reach 10 µM at minutes 30 and 110 and return to zero at 75 and 155. All three layouts use 5.30 mm² of active film and the illustrative 10 s washout constant.',sz=11.05,lh=15,end=142)
    pic(BASE/'array_response.png',151,526,350)
    note(356,'Each trace is divided by its own first peak to compare timing. The shaded interval is the five-minute blank before the second pulse. The table gives absolute currents and the residual fraction at minute 80.',385)
    selected=[r for r in rows('array/contrasts.csv') if r['input_uM']=='10' and r['tau0_s']=='10']
    entries=[]
    for name,r in zip(['Direct coating','100 µm backing','200 µm backing'],selected):
        entries.append([name]+[f'{float(r[k]):.2f}'+unit for k,unit in [('peak1_nA',' nA'),('lag1_min',' min'),('carryover_pct_peak1','%'),('recovery_after_155_min',' min')]])
    table(397,[132,82,93,102,117],[['Electrode layout','First peak','Peak lag','Carryover','Recovery']]+entries,23)
    note(498,'Peak lag starts at the first input peak. Recovery runs from minute 155 until the signal stays below 10% of the second peak. The direct coating reacts at the wetted needle surface and bypasses transport through the gel.',528)
    header(552,'A thinner backing helps, but the signal is still attenuated')
    write(564,'The 100 µm backing saved 2.17 minutes of lag and increased the first peak by 4.6% relative to 200 µm. Against the idealized direct coating, it added 5.33 minutes and delivered 22.3% of the peak current. The 2 to 10 µM peak slopes were 0.122, 0.117 and 0.549 nA/µM for 100 µm, 200 µm and direct sensing, respectively.',end=625)
    header(651,'One lag can have two explanations')
    write(663,'The 100 µm backing with a 60 s washout constant and the 200 µm backing with QSS kinetics both gave 15.0 minutes of lag and about 28.3% carryover. Timing alone cannot distinguish electrode kinetics from transport through the backing. An electrode-only measurement separates those contributions.',end=725)
    c.showPage()


def design():
    title(4,'DESIGN AND NUMERICAL LIMITS','What should we measure next?')
    write(94,'Start with an electrode-only step and washout. Then compare 100 and 200 µm backings with the same film and gel formulation. A matched control makes it easier to attribute a change in lag to the gel.',sz=11.1,lh=15.2,end=142)
    pic(BASE/'timing_sensitivity.png',147,526,328)
    note(333,'Both panels use 10 µM pulses. The uniform path in A has one diffusivity for the entire gel and no dermis. B includes tissue, needle and backing transport. QSS is the instantaneous kinetic limit. The points in B are separate scenarios.',363)
    header(382,'Inputs and numerical method')
    write(393,'The proposed array rescales the 37 master positions to 700 µm pitch. Each needle is 600 µm long with a 400 µm base, 10 µm flat tip diameter and 350 µm wetted length. The reference STEP file describes the mold master. The model preserves its backing footprint and spreads the planar film over 49 tiles.',end=439)
    write(447,'The inlet lies 300 µm below the tips. For dermis, needle and backing, D = (3, 3, 2) × 10<super>−10</super> m²/s. Water fractions are 0.7, 0.8 and 0.8, with partition factors of 1, 0.8 and 0.8. Tissue–gel transfer uses 2 µm/s. A 5 s backward Euler step couples the finite volumes to the surface balance.',end=504)
    write(509,'Doubling axial resolution in the 60 s cases changed peak current by up to 0.71% and lag by 5 s. Halving the time step changed peak current by less than 0.10%. The direct coating’s peak local occupancy shifted from 9.7% to 14.7%, so the spatial check supports total current more strongly than local maxima.',end=572)
    header(591,'Calibration sequence')
    write(603,'<b>Electrode.</b> Apply blank → 2 or 10 µM → blank with fast solution exchange. Record the exchange time and blank noise. Fit rise and decay, then measure film loading or turnover independently to constrain α.',end=635)
    write(642,'<b>Gel and patch.</b> For each blend and cure dose, measure swelling, partition, levodopa diffusivity and mechanical strength. Repeat both pulses on a hydrated phantom. Compare measured current, lag and recovery against predictions without refitting the electrode.',end=687)
    line(697)
    note(706,'Scope    Simulated one-pass current magnitude. Blood-to-ISF delay, redox recycling, oxygen limitation, interferents, noise and drift are outside the model. Clinical tracking accuracy and a preferred MeHA:HA blend remain open.')
    c.showPage()


if __name__=='__main__':
    fontpath=Path('/System/Library/Fonts/Supplemental')
    for k,v in [('R','Arial'),('B','Arial Bold'),('G','Georgia Bold')]:
        pdfmetrics.registerFont(TTFont(k,str(fontpath/(v+'.ttf'))))
    pdfmetrics.registerFontFamily('R',normal='R',bold='B')
    with tempfile.TemporaryDirectory() as d:
        W=Path(d)
        python=HERE/'.venv/bin/python'
        subprocess.run([str(python if python.exists() else sys.executable),__file__,'--equations',d],check=True)
        c=canvas.Canvas(str(out),pagesize=(612,792))
        c.setTitle('Supplement A | Transient binding and levodopa transport')
        c.setAuthor('BioMEMS project team')
        intro()
        verification()
        array_page()
        design()
        c.save()
        print(out)
