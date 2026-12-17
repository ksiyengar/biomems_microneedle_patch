"""Earlier 18-case one-dimensional transport screen and pulse plot. Run with Python, NumPy and Matplotlib."""
import os, csv, math, numpy as np
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
mpl.rcParams.update({'font.size':10.5,'font.family':'DejaVu Sans','axes.spines.right':False,'axes.spines.top':False,'axes.edgecolor':'#5d6b75','axes.labelcolor':'#172636','text.color':'#172636','axes.titleweight':'bold','axes.titlelocation':'left','axes.titlesize':11,'xtick.color':'#283A49','ytick.color':'#283A49','savefig.dpi':300})
def write(name,rows):
    with open(name+'.csv','w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
D0=3e-10
def exact(um,d,t):
    if t<=0:return 0.
    m=np.arange(90)
    k=(m+.5)*np.pi
    return float(1-2*np.sum((-1.)**m/k*np.exp(-k*k*d*t/(um*1e-6)**2)))
def crossing(fun,hi=50000.):
    lo=0.
    assert fun(hi)>=0.9
    for _ in range(50):
        mid=.5*(lo+hi)
        if fun(mid)<.9:lo=mid
        else:hi=mid
    return .5*(lo+hi)
def response(n,um,d,dt):
    # Uniform cell-centered finite volumes for the residual 1-C/C0.
    # Left face fixed at zero residual over a half-cell. Right boundary insulated.
    diag=np.full(n,-2.);diag[0]=-3;diag[-1]=-1
    A=np.diag(diag)+np.diag(np.ones(n-1),1)+np.diag(np.ones(n-1),-1)
    w,v=np.linalg.eigh(A)
    lam=-np.log1p(-dt*d*w/(um*1e-6/n)**2)
    coeff=v[-1,:]*np.sum(v,axis=0)
    def at(t):
        j=int(t//dt);frac=t/dt-j
        return float(1-(coeff@np.exp(j*lam)*(1-frac)+coeff@np.exp((j+1)*lam)*frac))
    return at
rows=[];mesh=[];curves={};time=np.arange(0,90*60+1,15)
for h in (600,1000):
    for b in (0,100,200):
        for d in (1.5e-10,D0,6e-10):
            u=h+b
            analytical=crossing(lambda t:exact(u,d,t))
            model=response(80,u,d,1)
            t90=crossing(model)
            rows.append(dict(needle_um=h,extra_um=b,D_m2_s=d,minutes90=t90/60,exact_minutes90=analytical/60,scale_min=(u*1e-6)**2/d/60,step5=model(300),step10=model(600),step15=model(900),remaining_after10=1-model(600),D_required_for10min=d*analytical/600))
            if d==D0:
                curves[u]=np.array([model(t) for t in time])
                for n,dt in [(20,5),(40,2),(80,1),(160,.5)]:
                    num=crossing(response(n,u,d,dt))
                    mesh.append(dict(length_um=u,cells=n,step_seconds=dt,t90_s=num,exact_t90_s=analytical,abs_error_s=abs(num-analytical)))
assert max(abs(r['minutes90']-r['exact_minutes90']) for r in rows)<.05
write('screen',rows);write('slab_check',mesh)
write('steps',[{'time_min':t/60,**{f'fraction_{u}um':v[j] for u,v in curves.items()}} for j,t in enumerate(time)])
blue='#214d7c';teal='#00786A';rust='#b04920'
def plot(a,x,y,c,label,ls='-',marker=None):
    a.plot(x,y,color=c,lw=2,label=label,ls=ls,marker=marker,markersize=5)
    a.grid(axis='y',color='#e0e5e7',lw=.65);a.set_axisbelow(True)
def save(fig,name):
    fig.savefig(name+'.png',bbox_inches='tight',pad_inches=.06,facecolor='white')
    plt.close(fig)
def read(p):return list(csv.DictReader(open(p)))
a_rows=[r for r in read('../transient_enzyme/array/contrasts.csv') if r['input_uM']=='10' and r['tau0_s']=='10']
assert len(a_rows)==3
trace=read('../transient_enzyme/array/traces.csv')
fig,(a,b)=plt.subplots(1,2,figsize=(8.4,2.50),layout='constrained')
a.set_title('A   Absolute current',pad=8);b.set_title('B   Timing after normalization',pad=8)
for j,(case,c,lab,ls) in enumerate(zip(a_rows,[blue,teal,rust],['Direct','100 µm','200 µm'],['-','-','--'])):
    series=[r for r in trace if r['case']==case['case']]
    x,y,u=(np.array([float(r[k]) for r in series]) for k in ['time_min','current_magnitude_nA','donor_uM'])
    if j==0:plot(b,x,u*10,'#707981','Input',':')
    plot(a,x,y,c,lab,ls);plot(b,x,100*y/float(case['peak1_nA']),c,lab,ls)
for axis in [a,b]:
    axis.set(xlim=(0,190),xticks=[0,40,80,120,160],xlabel='Time (min)')
a.set(ylabel='Current (nA)',ylim=(0,6.2));b.set(ylabel='First peak (%)',ylim=(0,111))
fig.legend(*b.get_legend_handles_labels(),loc='outside lower center',frameon=False,ncol=4,fontsize=10)
save(fig,'array_pulses')
for r in rows:
    if r['D_m2_s']==D0:print(*(round(v,5) if v>1e-7 else v for v in r.values()))
