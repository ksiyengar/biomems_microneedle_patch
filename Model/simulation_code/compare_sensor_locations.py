"""Matched electroactive area comparison, using the same donor and sensor law.

Run after simulate_array_pulses.py. The direct variant has a reactive film
on each wetted face and no analyte entry into the post. The planar variant
assigns a uniform fraction of each tile to active film. This is an idealized
comparison with identical areal kinetics, not a specific commercial device.
"""
import csv
from dataclasses import replace
import json
from types import SimpleNamespace
import numpy as np
from simulate_array_pulses import (OUT, HERE, solve, write_rows, read_array_cad,
                                  TransportParameters, build_array_mesh)

def direct_coating(mesh):
    derm = mesh.region == 0
    both = derm[mesh.left] & derm[mesh.right]
    wet = mesh.dermis_interface
    assert np.all(derm[mesh.left[wet]]) and not np.any(derm[mesh.right[wet]])
    old_to_new = np.cumsum(derm)-1
    assert np.all(derm[mesh.supply_cells])
    # Use exactly the existing dermal volume and original tissue-side
    # half-distances on the immersed shaft and end cap.
    return SimpleNamespace(
        volume_m3=mesh.volume_m3[derm],region=mesh.region[derm],
        left=old_to_new[mesh.left[both]], right=old_to_new[mesh.right[both]],
        area_m2=mesh.area_m2[both],left_distance_m=mesh.left_distance_m[both],
        right_distance_m=mesh.right_distance_m[both],dermis_interface=mesh.dermis_interface[both],
        supply_cells=old_to_new[mesh.supply_cells],supply_area_m2=mesh.supply_area_m2,
        supply_distance_m=mesh.supply_distance_m,
        electrode_cells=old_to_new[mesh.left[wet]],electrode_area_m2=mesh.area_m2[wet],
        electrode_distance_m=mesh.left_distance_m[wet])

def sparse_film(params, fraction):
    # In the homogenized limit enzyme capacity scales with coverage.
    # Preserve full tile conductance through the final backing half-cell.
    assert 0 < fraction <= 1
    return replace(params,enzyme_jmax_mol_m2_s=params.enzyme_jmax_mol_m2_s*fraction,
                   reaction_rate_m_s=params.reaction_rate_m_s*fraction)

def main():
    config=json.loads((HERE/'array_config.json').read_text())
    par=TransportParameters(**json.loads((HERE/config['delivery_config']).read_text())['transport'])
    cad=read_array_cad(HERE/config['step_file'])
    proposal=replace(cad,centers_m=np.round(cad.centers_m*700e-6/cad.pitch_m,12),
                     pitch_m=700e-6,height_m=np.full(37,600e-6),base_radius_m=np.full(37,200e-6),
                     tip_radius_m=np.full(37,5e-6))
    records, pairs, controls = [], [], []
    with (OUT/'location_traces.csv').open('w',encoding='utf-8',newline='') as stream:
        out=csv.writer(stream)
        out.writerow(['case','time_min','donor_uM','current_magnitude_nA','pct_steady_at_peak_input',
                      'needle_backing_inventory_pmol','mean_electrode_surface_nM'])
        for name,shape in [('master',cad),('proposal',proposal)]:
            for wet in [350,210]:
                for back in [200,100,300]:
                    opt=dict(config['geometry'],wetted_depth_um=wet,backing_thickness_um=back)
                    mesh=build_array_mesh(shape,**opt)
                    d=direct_coating(mesh)
                    area=d.electrode_area_m2.sum()
                    p=mesh
                    coverage=area/mesh.electrode_area_m2.sum()
                    assert np.isclose(area, coverage*p.electrode_area_m2.sum(), rtol=1e-11,atol=0)
                    prefix=f'{name}_w{wet}'
                    for kind,model in [('direct',d),('planar',p)]:
                        if kind=='direct' and back!=200:
                            continue  # One direct control serves all three backing thicknesses.
                        ident=prefix+('_direct' if kind=='direct' else f'_planar_b{back}')
                        chem=par if kind=='direct' else sparse_film(par,coverage)
                        stats, trace=solve(model,chem,10,5.,duration_min=335)
                        if kind=='direct':
                            direct=stats
                        records.append(dict(case=ident,design=name,sensing=kind,wetted_um=wet,
                                            backing_um=0 if kind=='direct' else back,
                                            active_area_mm2=area*1e6,**stats))
                        out.writerows([ident,*vals] for vals in trace[::2])
                        if back==200 and wet==350:
                            grid=dict(opt)
                            for k in ['needle_cells','backing_cells','dermis_cells']:
                                grid[k]*=2
                            mf=build_array_mesh(shape,**grid)
                            df=direct_coating(mf)
                            coverage_f=df.electrode_area_m2.sum()/mf.electrode_area_m2.sum()
                            chem_f=par if kind=='direct' else sparse_film(par,coverage_f)
                            fine,_=solve(df if kind=='direct' else mf,chem_f,10,2.5,duration_min=335)
                            controls.append(dict(case=ident,**fine,
                              change_lag_s=60*(fine['lag1_min']-stats['lag1_min']),
                              change_peak_pct=100*(fine['peak1_nA']/stats['peak1_nA']-1),
                              change_recovery_s=60*(fine['recovery_after_155_min']-stats['recovery_after_155_min'])))
                    pairs.append(dict(design=name,wetted_um=wet,backing_um=back,active_area_mm2=area*1e6,
                        direct_lag_min=direct['lag1_min'],planar_lag_min=stats['lag1_min'],
                        added_lag_min=stats['lag1_min']-direct['lag1_min'],
                        direct_peak_nA=direct['peak1_nA'],planar_peak_nA=stats['peak1_nA'],
                        planar_pct_direct_peak=100*stats['peak1_nA']/direct['peak1_nA'],
                        direct_carryover_pct=direct['carryover_pct_peak1'],
                        planar_carryover_pct=stats['carryover_pct_peak1'],
                        direct_recovery_min=direct['recovery_after_155_min'],
                        planar_recovery_min=stats['recovery_after_155_min']))
                    print(ident,*[round(float(pairs[-1][k]),3) for k in ('added_lag_min','planar_pct_direct_peak','planar_recovery_min')],flush=True)
    write_rows('location_cases.csv',records)
    write_rows('matched_pairs.csv',pairs)
    write_rows('location_refinement.csv',controls)
if __name__=='__main__':
    main()
