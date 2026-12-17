from pathlib import Path
import matplotlib as mpl, numpy as np, json
mpl.use('Agg')
import matplotlib.pyplot as plt
d=json.loads(Path('data.json').read_text())
purple='#542286'; teal='#006F67'; orange='#AF471D'; ink='#1B344C'; grey='#586777'
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':8.6,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#8BA0AF','axes.labelcolor':ink,'xtick.color':'#37495E','ytick.color':'#37495E','axes.titleweight':'bold','axes.titlecolor':ink,'lines.linewidth':1.9,'xtick.labelsize':8.2,'ytick.labelsize':8.2,'axes.labelsize':9.0,'legend.fontsize':8.15,'legend.handlelength':1.55,'legend.handletextpad':.5,'legend.columnspacing':1.25,'legend.frameon':False,'axes.titlepad':8,'axes.titlelocation':'left','axes.titlesize':9.6})
def pair(height):
 fig,ax=plt.subplots(1,2,figsize=(7.78,height),layout='constrained')
 for a in ax:
  a.grid(axis='y',lw=.65,color='#D9E2E9');a.set_axisbelow(True);a.tick_params(length=3)
 return fig,*ax
fig,a,b=pair(2.68)
for k,c,l,sty in [('h100',teal,'100 µm','-'),('h200',orange,'200 µm','--')]:
 a.plot(d[k][0],d[k][1],color=c,ls=sty,label=l)
a.axhline(50,lw=.95,color=grey,ls=':')
a.scatter([12.25982293,24.749744],[50,50],s=24,c=[teal,orange],zorder=4)
a.set(xlim=(0,60),ylim=(0,102),xticks=range(0,61,10),yticks=[0,25,50,75,100],xlabel='Minutes after insertion',ylabel='Current (% of final value)',title='A   Dry start with two backing thicknesses')
a.legend(loc='lower right')
for k,c,l,sty in [('direct',purple,'Direct','--'),('thin',teal,'Planar','-')]:b.plot(d[k][0],d[k][1],color=c,ls=sty,label=l)
b.set(xlim=(0,210),ylim=(0,7.3),xticks=range(0,211,30),yticks=[0,2,4,6],xlabel='Minutes since the first pulse began',ylabel='Current magnitude (nA)',title='B   Wet patch with equal drug pulses')
b.legend(loc='upper center',ncol=2,borderaxespad=.12)
fig.savefig('art/response.png',dpi=360);plt.close(fig)
fig,a,b=pair(2.5)
for k,c,l,sty in [('thin',purple,'10 then 10 µM','-'),('low',teal,'10 then 2 µM','--')]:
 x,_,y=d[k][:3];a.plot(x,y,c=c,ls=sty,label=l)
a.set(xlim=(0,180),ylim=(0,13.5),xticks=[0,30,75,110,155,180],yticks=[0,2,4,6,8,10],xlabel='Time (min)',ylabel='Skin fluid level (µM)',title='A   Drug levels imposed at the boundary')
a.legend(loc='upper center',ncol=2,borderaxespad=.05)
x,y,z=map(np.array,d['low']);b.plot(x,z*10,c=purple,ls='--',label='Skin level');b.plot(x,y/2.5583698506665766*100,c=teal,label='Current');b.scatter([80],[18.0111],color=teal,s=22,zorder=4)
b.set(xlim=(0,180),ylim=(0,137),xticks=[0,30,80,110,155,180],yticks=[0,25,50,75,100],xlabel='Time (min)',ylabel='Share of first peak (%)',title='B   Candidate with a smaller second pulse')
b.legend(loc='upper center',ncol=2,borderaxespad=.05)
fig.savefig('art/unequal.png',dpi=360);plt.close(fig)
fig,a,b=pair(2.5)
x,y,z=map(np.array,d['cal'])
a.plot(x,100*y,c=purple,label='Analytical');a.plot(x[::4],100*z[::4],ls='none',marker='o',mec=teal,mfc='white',markersize=3.1,label='Numerical')
a.set(xlim=(0,120),ylim=(0,45),xticks=[0,20,40,60,80,100,120],yticks=[0,10,20,30,40],xlabel='Time since exposure (s)',ylabel='Occupied sites (%)',title='A   M4 binding at a fixed surface level')
a.legend(loc='upper center',ncol=2,borderaxespad=.1)
for k,c,l,sty,m in [('base0',purple,'Direct, baseline','--','o'),('cand100',teal,'Planar, candidate','-','s'),('base100',orange,'Planar, baseline',':','^')]:
 b.plot(*d[k],color=c,label=l,marker=m,ms=3.45,ls=sty)
b.set(xlim=(-.16,10.22),ylim=(0,6),xticks=range(0,11,2),yticks=[0,2,4,6],xlabel='Peak skin fluid level (µM)',ylabel='First peak current (nA)',title='B   M3 and M4 sensitivity after hydration')
b.legend(loc='upper left',borderaxespad=.15,labelspacing=.23)
fig.savefig('art/verification.png',dpi=360);plt.close(fig)
