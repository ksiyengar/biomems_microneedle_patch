"""Independent Fourier-series comparison to the archived 1D ideal-sink pulse study.

Run with the project Python environment from any directory. Only NumPy is
needed beyond the standard library. No finite volume solver is imported.
"""
import csv
import json
import itertools
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT/'results'/'fabrication_diffusion'
OUT = ROOT/'results'/'model_validation'
F = 96485.33212   # C/mol, rounded independently from the numerical solver
NMODES = 128


def kernels(age, diffusion_time, n_modes):
    """Unit step and unit ramp responses of outlet flux divided by D/L.

    For an initially empty slab with a unit step at x=0 and zero at x=L,
    subtract 1-x/L, expand the remainder in sin(n*pi*x/L), then evaluate
    minus the dimensionless concentration gradient at x=L. Integration over
    time gives the ramp response. Sum the constant tail exactly using
    2 sum((-1)^n/(n*pi)^2) = -1/6. Both kernels vanish for nonpositive ages.
    """
    step, ramp = np.zeros_like(age), np.zeros_like(age)
    live = age > 0
    t = age[live]
    n = np.arange(1, n_modes+1)
    rates = (n*np.pi)**2/diffusion_time
    coeff = 2*(-1.)**n
    modes = np.exp(-t[:,None]*rates) * coeff
    step[live] = 1 + modes.sum(axis=1)
    ramp[live] = t - diffusion_time/6 - (modes/rates).sum(axis=1)
    return step, ramp


def prediction(t, row, conf, n_modes):
    length = float(row['length_um'])*1e-6
    D = float(row['diffusivity_m2_s'])
    tw = float(row['wetting_delay_s'])
    td = length**2/D
    clock, level = np.array(conf['source_profile_min_uM'], dtype=float).T
    clock *= 60.0
    level *= 1e-3   # micromolar to mol/m^3
    # When the gel opens, the actual inlet may already be nonzero.
    active = np.r_[tw,clock[clock>tw]]
    values = np.interp(active,clock,level)
    slopes = np.diff(values)/np.diff(active)
    changes = np.diff(np.r_[0.,slopes,0.])
    result = np.zeros_like(t)
    for k,(start,change) in enumerate(zip(active,changes)):
        if start>=t[-1]:
            continue
        s,r = kernels(t-start,td,n_modes)
        if k==0:
            result += values[0]*s
        result += change*r
    el = conf['electrode']
    factor = el['electrons']*F*el['active_area_mm2']*1e-6*el['faradaic_efficiency']*1e9*D/length
    return factor*result, td


def verify():
    settings = json.loads((SOURCE/'run.json').read_text())
    conf = settings['inputs']
    refid = settings['baseline']['case_id']
    with (SOURCE/'cases.csv').open() as f:
        specs = {row['case_id']: row for row in csv.DictReader(f)}
    rows, example = [], None
    with (SOURCE/'time_series.csv').open() as f:
        for cid,group in itertools.groupby(csv.DictReader(f),key=lambda r:r['case_id']):
            row = specs[cid]
            t,x,i = np.array([(float(r['time_s']),float(r['skin_levodopa_uM']),
                            float(r['ideal_sink_current_nA'])) for r in group]).T
            kt,kv = np.array(conf['source_profile_min_uM']).T
            assert np.allclose(np.interp(t,60*kt,kv),x)
            assert np.isclose(max(i),float(row['peak_current_nA']),rtol=1e-10)
            a,td = prediction(t,row,conf,NMODES)
            b,_ = prediction(t,row,conf,NMODES*2)
            refpeak = float(max(a))
            assert refpeak>0 and np.min(a)>-1e-10 and np.isfinite(a).all()
            metric = dict(case_id=cid,path_um=float(row['length_um']),D_m2_s=float(row['diffusivity_m2_s']),
                          wetting_s=float(row['wetting_delay_s']),diffusion_scale_s=td,
                          first_mode_s=td/np.pi**2,analytical_peak_nA=refpeak,numerical_peak_nA=float(max(i)),
                          peak_error_pct=100*abs(float(max(i))-refpeak)/refpeak,
                          analytical_lag_s=float(t[a.argmax()]-t[x.argmax()]),
                          numerical_lag_s=float(t[i.argmax()]-t[x.argmax()]),
                          abs_lag_difference_s=float(abs(t[a.argmax()]-t[i.argmax()])),
                          max_abs_trace_error_pct_peak=100*float(max(abs(a-i)))/refpeak,
                          max_abs_mode_doubling_change_nA=float(max(abs(a-b))))
            rows.append(metric)
            if cid==refid:
                example = np.column_stack([t,x,a,i,i-a])
    assert len(rows)==len(specs)==len(set(r['case_id'] for r in rows)) and example is not None
    stats = {k:max(q[k] for q in rows) for k in ('peak_error_pct','abs_lag_difference_s',
             'max_abs_trace_error_pct_peak','max_abs_mode_doubling_change_nA')}
    assert stats['max_abs_mode_doubling_change_nA'] < 1e-8
    summary = dict(case_count=len(rows),modes=NMODES,comparison_modes=NMODES*2,
                   baseline=next(q for q in rows if q['case_id']==refid),maxima=stats,
                   source='fabrication_diffusion/time_series.csv',sample_s=conf['run']['sample_s'],
                   scope='Independent analytical check of 1D ideal-sink transient diffusion only. No measurements or enzyme fit.')
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/'analytical_comparison.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    np.savetxt(OUT/'reference_trace.csv',example,delimiter=',',comments='',
               header='time_s,skin_uM,analytical_nA,numerical_nA,numerical_minus_analytical_nA',fmt='%.12g')
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    verify()
