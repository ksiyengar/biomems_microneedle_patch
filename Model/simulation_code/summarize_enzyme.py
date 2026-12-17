"""Compute matched contrasts and render plots from saved numerical results."""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parent.parent/'results'/'transient_enzyme'
INK, GREY, PURPLE, TEAL, RUST, GRID = '#1b2439','#43566A','#532484','#006F70','#AE4F21','#D7E0E7'
LABELS = {0:'Direct coating',100:'100 µm backing',200:'200 µm backing'}
COLORS = {0:PURPLE,100:TEAL,200:RUST}
matplotlib.rcParams.update({'font.family':'DejaVu Sans','font.size':11.5,'axes.titlesize':13.5,
    'axes.titleweight':'bold','axes.spines.top':False,'axes.spines.right':False,
    'axes.edgecolor':GRID,'xtick.color':GREY,'ytick.color':GREY,'axes.labelcolor':INK,
    'text.color':INK,'axes.titlecolor':INK,'axes.axisbelow':True,
    'legend.frameon':False,'legend.fontsize':11.2,'lines.linewidth':2.3})


def rows(name):
    with (BASE/name).open() as src:
        return list(csv.DictReader(src))


def save_csv(file, data):
    with (BASE/file).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=data[0].keys())
        w.writeheader()
        w.writerows(data)


def contrasts():
    cases = rows('array/cases.csv')
    lookup = {(int(r['backing_um']),int(r['peak_input_uM']),int(r['tau0_s'])):r for r in cases}
    comparison = []
    for (b,peak,tau), row in lookup.items():
        direct, qss = lookup[0,peak,tau], lookup[b,peak,0]
        value=lambda r,k:float(r[k])
        vals={k:value(row,k) for k in ['lag1_min','peak1_nA','carryover_pct_peak1','recovery_after_155_min']}
        comparison.append(dict(case=row['case'],backing_um=b, input_uM=peak, tau0_s=tau, **vals,
            lag_vs_direct_min=vals['lag1_min']-value(direct,'lag1_min'),
            peak_pct_of_direct=100*vals['peak1_nA']/value(direct,'peak1_nA'),
            lag_vs_qss_min=vals['lag1_min']-value(qss,'lag1_min'),
            carryover_vs_qss_pp=vals['carryover_pct_peak1']-value(qss,'carryover_pct_peak1'),
            recovery_vs_qss_min=vals['recovery_after_155_min']-value(qss,'recovery_after_155_min'),
            dynamic_secant_nA_per_uM=(value(lookup[b,10,tau],'peak1_nA')-value(lookup[b,2,tau],'peak1_nA'))/8))
    save_csv('array/contrasts.csv',comparison)
    matches=[]
    for peak in (2,10):
        for tau in (0,1,10,60):
            get=lambda b,k:float(lookup[b,peak,tau][k])
            matches.append(dict(input_uM=peak,tau0_s=tau,
              peak_gain_pct=100*(get(100,'peak1_nA')/get(200,'peak1_nA')-1),
              lag_saved_min=get(200,'lag1_min')-get(100,'lag1_min'),
              carryover_reduction_pp=get(200,'carryover_pct_peak1')-get(100,'carryover_pct_peak1'),
              recovery_saved_min=get(200,'recovery_after_155_min')-get(100,'recovery_after_155_min')))
    save_csv('array/thinner_backing.csv',matches)
    return lookup


def finish(fig,name):
    fig.savefig(BASE/name,dpi=235,facecolor='white')
    plt.close(fig)


def axes_style(ax):
    ax.grid(which='major',axis='y',lw=.8,color=GRID)
    ax.tick_params(length=0,pad=6)


def clamp_plot():
    a = np.genfromtxt(BASE/'verification/fixed_surface_trace.csv',names=True,delimiter=',')
    t = a['time_s']
    fig,(ax,err)=plt.subplots(1,2,figsize=(11,3.48))
    fig.subplots_adjust(left=.076,bottom=.205,top=.80,right=.978,wspace=.34)
    for p in [ax,err]:
        p.axvspan(60,120,color='#EFF4F8',zorder=-3)
        p.axvline(60,color=GREY,lw=1,ls='--')
        p.set_xlim(0,120)
        p.set_xticks([0,30,60,90,120])
        p.set_xlabel('Time (s)',labelpad=5)
        axes_style(p)
    ax.set_title('A    Step to 10 µM, then washout',loc='left',pad=12)
    ax.plot(t,a['exact_nA'],color=TEAL,label='Analytical')
    ax.plot(t[::180],a['numerical_nA'][::180],'o',markerfacecolor='white',markeredgecolor=PURPLE,
            markeredgewidth=1.6,ms=5,label='Numerical')
    ax.set_ylim(0,30)
    ax.set_ylabel('Current (nA)')
    ax.legend(loc='upper right',bbox_to_anchor=(1.02,.94),handlelength=1.4)
    err.set_title('B    Numerical error changes sign',loc='left',pad=12)
    err.plot(t,1e3*(a['numerical_nA']-a['exact_nA']),color=PURPLE)
    err.axhline(0,color=GREY,lw=.9)
    err.set_ylabel('Numerical − exact (pA)')
    err.set_ylim(-21,16)
    err.set_yticks([-20,-10,0,10])
    finish(fig,'electrode_check.png')


def array_plot(lookup):
    ids={lookup[b,10,10]['case']:b for b in LABELS}
    paths={b:[] for b in LABELS}
    with (BASE/'array/traces.csv').open() as src:
        for row in csv.DictReader(src):
            if row['case'] in ids:
                paths[ids[row['case']]].append([float(row[k]) for k in ('time_min','donor_uM','current_magnitude_nA')])
    fig, (ax,zoom)=plt.subplots(1,2,figsize=(11,4.10),gridspec_kw={'width_ratios':[1.48,1]})
    fig.subplots_adjust(left=.071,right=.975,top=.74,bottom=.185,wspace=.26)
    for b in LABELS:
        t,u,i=np.array(paths[b]).T
        if b==0:
            line=ax.plot(t,10*u,ls=(0,(4,3)),color=GREY,lw=1.7,label='ISF input')[0]
        norm=100*i/float(lookup[b,10,10]['peak1_nA'])
        ax.plot(t,norm,color=COLORS[b],label=LABELS[b],lw=2.25)
        zoom.plot(t,norm,color=COLORS[b],lw=2.5)
        p=np.searchsorted(t,80.)
        y=norm[p]
        zoom.scatter([80],[y],color=COLORS[b],s=43,edgecolors='white',zorder=5)
        zoom.text(80.8,y+1.25,f'{y:.1f}%',color=COLORS[b],weight='bold',fontsize=11,
                  bbox=dict(facecolor='white',edgecolor='none',alpha=.90,pad=1.2))
    for p in [ax,zoom]:
        axes_style(p)
        p.set_xlabel('Time (min)',labelpad=6)
        p.axvspan(75,80,color='#EAF1F5',zorder=-1)
        p.axvline(80,color=GREY,lw=1,ls=':')
    ax.set_xlim(0,205)
    ax.set_ylim(0,109)
    ax.set_yticks([0,25,50,75,100])
    ax.set_xticks([0,30,55,80,110,135,155,180,205])
    ax.set_ylabel('Fraction of first peak (%)')
    ax.set_title('A    Tracking both pulses',loc='left',pad=12)
    zoom.set_title('B    Residual current at 80 min',loc='left',pad=12)
    zoom.set_xlim(70,90)
    zoom.set_ylim(0,58)
    zoom.set_yticks([0,10,20,30,40,50])
    zoom.set_xticks([70,75,80,85,90])
    zoom.text(77.5,52,'Blank',ha='center',color=GREY,fontsize=10)
    fig.legend(*ax.get_legend_handles_labels(),ncol=4,loc='upper center',bbox_to_anchor=(.5,1),columnspacing=2)
    finish(fig,'array_response.png')


def timing_plot(lookup):
    fig,(ax,timing)=plt.subplots(1,2,figsize=(11,3.75))
    fig.subplots_adjust(left=.071,right=.98,bottom=.18,top=.70,wspace=.24)
    slab=rows('slab/cases.csv')
    for b in LABELS:
        if b:
            sel=[r for r in slab if int(r['peak_input_uM'])==10 and int(r['tau0_s'])==10 and
                 float(r['alpha'])==.5 and int(r['backing_um'])==b]
            ax.plot([float(r['D_m2_s'])*1e10 for r in sel],[float(r['lag1_min']) for r in sel],
                    marker='o',ms=6,color=COLORS[b])
        tau=[0,1,10,60]
        timing.plot(range(4),[float(lookup[b,10,x]['lag1_min']) for x in tau],label=LABELS[b],
                    marker='o',ms=6,color=COLORS[b])
    for p in [ax,timing]:
        axes_style(p)
        p.set_ylim(0,20)
        p.set_yticks([0,5,10,15,20])
    ax.set_xticks([1,3,6])
    ax.set_xlim(.65,6.35)
    ax.set_ylabel('First peak lag (min)')
    ax.set_xlabel('Gel diffusivity (10⁻¹⁰ m²/s)')
    ax.set_title('A    Uniform gel path at τ₀ = 10 s',loc='left',pad=12)
    timing.set_xticks(range(4),['QSS','1 s','10 s','60 s'])
    timing.set_xlabel('Enzyme response scenario')
    timing.set_title('B    Matched 37-needle arrays',loc='left',pad=12)
    fig.legend(*timing.get_legend_handles_labels(),ncol=3,loc='upper center',bbox_to_anchor=(.5,1))
    finish(fig,'timing_sensitivity.png')


if __name__=='__main__':
    lookup=contrasts()
    clamp_plot()
    array_plot(lookup)
    timing_plot(lookup)
