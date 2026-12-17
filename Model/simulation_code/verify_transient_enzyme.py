"""Analytical benchmarks for the enzyme update and the coupled 1D slab.

The continuum expressions below are independent of the numerical flux
implementation. See results/transient_enzyme/README.md for the derivation.
"""
import json
from math import log
import numpy as np
from scipy.optimize import brentq

from transient_enzyme import simulate
from simulate_transient_enzyme import (sensor, OUT, L_REF, D_REF, DT, N,
                                      run_pulses, metrics, write_table)

CHECK = OUT / 'verification'


def require(ok, msg):
    if not ok:
        raise ArithmeticError(msg)


def clamped(e, uM, steps, save=False):
    """Known free surface concentration switches at 6*tau. No gel."""
    dt, c = e.tau / steps, uM * 1e-3
    tau_rise = e.tau/(1+c/e.km)
    eq = c/(c+e.km)
    off = 6*steps
    t = np.arange(2*off+1)*dt
    exact = eq * (-np.expm1(-np.minimum(t,t[off])/tau_rise))
    exact *= np.exp(-np.maximum(0,t-t[off])/e.tau)
    theta = np.zeros_like(t)
    net = np.zeros_like(t)
    for k in range(1,len(t)):
        _, theta[k], net[k], _ = e.boundary(c if k<=off else 0., 0., theta[k-1],dt)
    require(np.all((theta>=0)&(theta<=1)), 'Occupancy outside [0,1]')
    require(net[off+1] < 0, 'Release must be possible during a clamped blank')
    require(np.max(abs(np.diff(theta)*e.sites/dt + e.jmax*theta[1:] - net[1:])) < 1e-10*e.jmax,
            'Binding balance during step or washout')
    if save:
        factor = e.current_per_flux*e.jmax*1e9
        np.savetxt(CHECK/'fixed_surface_trace.csv',
                   np.column_stack([t, np.where(t<=t[off],uM,0.),exact,theta,exact*factor,
                                    theta*factor,net,theta*e.jmax]),
                   header='time_s,surface_uM,exact_occupancy,numerical_occupancy,exact_nA,numerical_nA,net_uptake_mol_m2_s,catalysis_mol_m2_s',
                   comments='', delimiter=',', fmt='%.12g')
    return dict(surface_uM=uM,tau0_s=e.tau,dt_s=dt,steps_per_tau0=steps,
        steady_occupancy=eq,analytical_t90_s=log(10)*tau_rise,
        numerical_t90_s=np.interp(.9*eq,theta[:off+1],t[:off+1]),
        analytical_washout_to_10pct_s=log(10)*e.tau,
        numerical_washout_to_10pct_s=np.interp(-.1*theta[off],-theta[off:],t[off:]-t[off]),
        max_error_pct_steady=100*np.max(abs(exact-theta))/eq)


def dilute(e,n):
    # For a Laplace parameter s, z^2=s*T, and r=Jmax/KM, derive the exact
    # small-signal transfer function by solving D*c''=s*c with zero initial
    # conditions and imposing the linearized dynamic surface balance.
    # G(s)=r/[(1+s*tau)*cosh(z)+Da*(1+s*tau/alpha)*sinh(z)/z].
    # G(0) gives pulse gain and -G'(0)/G(0) gives output-input centroid lag.
    r = e.jmax/e.km
    da, T = r*L_REF/D_REF, L_REF**2/D_REF
    gain = r/(1+da)
    centroid_lag = (e.tau*(1+da/e.alpha) + T*(.5+da/6))/(1+da)
    t = np.arange(0, 6*3600+DT/2, DT)
    c = 1e-6*np.interp(t/60,[0,30,75,360],[0,1,0,0])  # 0.001 uM
    a = simulate(e,L_REF,D_REF,n,DT,t,c)
    require(a.jcat[-1] < 1e-11*a.jcat.max(), 'Blank interval too short')
    gain_num = a.jcat.sum()/c.sum()
    lag_num = (t*a.jcat).sum()/a.jcat.sum() - (t*c).sum()/c.sum()
    return dict(tau0_s=e.tau, alpha=e.alpha if e.tau else None, cells=n, dt_s=DT,
        Da=da, T_s=T, peak_uM=.001, analytical_gain_m_s=gain, numerical_gain_m_s=gain_num,
        gain_error_pct=100*abs(gain_num/gain-1), analytical_centroid_lag_s=centroid_lag,
        numerical_centroid_lag_s=lag_num, abs_error_s=abs(lag_num-centroid_lag),
        relative_mass_error=a.relative_mass_error)


def held(e):
    # Reference is the intersection of the exact linear steady concentration
    # profile and saturating reaction rate, independent of the transient update.
    c_in = .010
    J = lambda c: e.jmax*c/(e.km+c)
    cs = brentq(lambda c: D_REF*(c_in-c)/L_REF-J(c), 0, c_in, xtol=1e-17)
    t = np.arange(0, 6*3600+DT/2, DT)
    a = simulate(e,L_REF,D_REF,N,DT,t,np.full_like(t,c_in))
    return dict(tau0_s=e.tau, steady_cs_uM=cs*1e3, numerical_cs_uM=a.cs[-1]*1e3,
                steady_flux_mol_m2_s=J(cs), numerical_flux_mol_m2_s=a.jcat[-1],
                relative_flux_error=abs(a.jcat[-1]/J(cs)-1))


def main():
    CHECK.mkdir(parents=True,exist_ok=True)
    steps = [clamped(sensor(tau), c, n, (tau,c,n)==(10,10,400))
             for tau in [1,10,60] for c in [2,10,20,100] for n in [100,200,400]]
    write_table(CHECK/'fixed_surface.csv',steps)
    step_error = max(x['max_error_pct_steady'] for x in steps if x['steps_per_tau0']==400)
    require(step_error<.30 and all(steps[k]['max_error_pct_steady'] >
        steps[k+1]['max_error_pct_steady'] > steps[k+2]['max_error_pct_steady']
        for k in range(0,len(steps),3)), 'Step test or time convergence failed')
    moments = [dilute(sensor(tau),n) for tau in [0,1,10,60] for n in [32,64,128]]
    write_table(CHECK/'dilute_pulse.csv', moments)
    require(all(x['gain_error_pct']<.0001 and x['abs_error_s']<.18 for x in moments)
            and all(moments[i]['abs_error_s'] > 3.8*moments[i+1]['abs_error_s']
                    for i in range(len(moments)) if i%3!=2),'Dilute limit failed')
    steady = [held(sensor(tau)) for tau in [0,1,10,60]]
    write_table(CHECK/'held_donor.csv',steady)
    require(max(x['relative_flux_error'] for x in steady)<1e-8, 'Nonlinear steady limit failed')
    qss, fast = [run_pulses(sensor(t)) for t in [0,1.e-4]]
    limit = np.max(abs(qss.current-fast.current))/qss.current.max()
    require(limit<1e-6,'Fast binding limit does not approach QSS')
    blank_time = np.arange(0,305,5.)
    blank = simulate(sensor(10),L_REF,D_REF,N,5.,blank_time,np.zeros_like(blank_time))
    require(np.count_nonzero(blank.current)==0,'Blank produced current')
    refine = []
    for tau in [1,10,60]:
        default = run_pulses(sensor(tau))
        base = metrics(default)
        for n,dt in [(2*N,DT),(N,DT/2),(2*N,DT/2),(N,DT/4)]:
            fine = run_pulses(sensor(tau),n=n,dt=dt)
            stats = metrics(fine)
            refine.append(dict(tau0_s=tau,cells=n,dt_s=dt,
                change_peak_pct=100*(stats['peak1_nA']/base['peak1_nA']-1),
                change_lag_s=60*(stats['lag1_min']-base['lag1_min']),
                change_recovery_s=60*(stats['recovery_after_155_min']-base['recovery_after_155_min']),
                max_trace_change_pct_peak=100*np.max(abs(fine.current[::round(DT/dt)]-
                    default.current))/np.max(default.current)))
    write_table(CHECK/'slab_refinement.csv',refine)
    require(max(abs(x['change_peak_pct']) for x in refine)<.25 and
            max(abs(x['change_lag_s']) for x in refine)<=5.01,'Refinement error too large')
    summary = dict(fixed_surface_tests=len(steps), finest_max_error_pct_steady=step_error,
        dilute_tests=len(moments), dilute_example_64cells=moments[-2],
        max_steady_relative_error=max(x['relative_flux_error'] for x in steady),
        fast_limit_tau0_s=1e-4, fast_limit_max_relative_trace_change=limit, blank_passed=True,
        refinement_runs=len(refine), max_abs_peak_change_pct=max(abs(x['change_peak_pct']) for x in refine),
        max_abs_lag_change_s=max(abs(x['change_lag_s']) for x in refine))
    (CHECK/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
