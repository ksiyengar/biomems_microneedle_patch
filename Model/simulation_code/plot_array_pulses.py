"""Plot the proposed array comparison from saved transient signals."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator

OUT=Path(__file__).resolve().parent.parent/'results'/'array_pulses'

def main():
    names={'proposal_w350_direct':'Direct coating','proposal_w350_planar_b200':'Planar electrode'}
    cols={key:[] for key in names}
    with (OUT/'location_traces.csv').open() as f:
        for row in csv.DictReader(f):
            if row['case'] in cols:
                cols[row['case']].append([float(row[k]) for k in [
                    'time_min','donor_uM','current_magnitude_nA','pct_steady_at_peak_input']])
    plt.rcParams.update({'font.size':10,'text.color':'#203549','axes.labelcolor':'#203549',
                         'xtick.color':'#435363','ytick.color':'#435363','axes.spines.top':False,
                         'axes.spines.left':False,'axes.spines.right':False,'axes.edgecolor':'#9ba9b2'})
    fig,axes=plt.subplots(2,1,figsize=(8.25,4.55),sharex=True)
    fig.subplots_adjust(left=.088,right=.972,top=.81,bottom=.117,hspace=.47)
    a,b=axes
    t,c,_,_=np.array(next(iter(cols.values()))).T
    a.plot(t,10*c,'--',color='#536878',lw=1.6,label='Dermal input')
    for i,(key,label) in enumerate(names.items()):
        t,c,current,pct=np.asarray(cols[key]).T
        color=['#135589','#BC501B'][i]
        a.plot(t,pct,color=color,lw=2.35,label=label)
        b.plot(t,current,color=color,lw=2.35)
        k=np.argmax(current[t<80])
        b.scatter([t[k]],[current[k]],s=27,color=color,zorder=4)
        b.annotate(f'{current[k]:.2f} nA',(t[k],current[k]),xytext=(7,2),textcoords='offset points',
                   color=color,fontsize=10,fontweight='bold')
    for ax in axes:
        ax.grid(axis='y',color='#d9e2e9',linewidth=.75)
        ax.set_axisbelow(True)
        ax.tick_params(axis='both',length=0,pad=5)
        ax.axvspan(75,80,color='#788F99',alpha=.16,lw=0)
        ax.set_xlim(0,200)
        ax.set_xticks(np.arange(0,201,20))
        ax.margins(y=.11)
    a.set_yticks([0,25,50,75,100],labels=['0','25','50','75','100%'])
    a.set_ylim(-1,105)
    a.set_title('Response relative to each sensor’s steady current at 10 µM',loc='left',fontsize=11.2,pad=9,fontweight='bold')
    a.text(77.5,94,'5 min gap',ha='center',va='top',fontsize=9,color='#52636F')
    b.set_title('Current magnitude at equal active area',loc='left',fontsize=11.2,pad=7,fontweight='bold')
    b.set_ylim(0,1.22*max(max(np.asarray(v)[:,2]) for v in cols.values()))
    b.yaxis.set_major_locator(MaxNLocator(nbins=4,integer=True))
    b.set_xlabel('Time (min)',fontsize=10)
    b.set_ylabel('nA',rotation=0,labelpad=12)
    fig.legend(*a.get_legend_handles_labels(),loc='upper center',ncol=3,frameon=False,
               bbox_to_anchor=(.505,1.006),fontsize=10,handlelength=3)
    fig.savefig(OUT/'sensor_comparison.png',dpi=220)
    plt.close(fig)
if __name__=='__main__':
    main()
