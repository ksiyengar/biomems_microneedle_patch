"""Rebuild and verify two nominal gel patches against the BioMEMS 37-post tool.

Run in the project's Python environment with -B. All output is local to this
script's directory. By default the project model directory is ../../Model.
"""
from __future__ import annotations
from pathlib import Path
import argparse
import ast
from collections import Counter
from contextlib import contextmanager
import csv
from dataclasses import dataclass, asdict
import hashlib
import json
import math
import re
import shutil
import sys
import gmsh
import numpy as np

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'STEP'
sys.dont_write_bytecode = True
EPS = 1e-8  # CAD numerical comparison, mm. Not a manufacturing tolerance.


@dataclass(frozen=True)
class Spec:
    name: str
    width: float
    depth: float
    backing: float
    height: float
    base_diameter: float
    tip_diameter: float
    pitch: float

    @property
    def volume(self):
        d, t = self.base_diameter, self.tip_diameter
        return self.width*self.depth*self.backing + 37*math.pi*self.height*(d*d+d*t+t*t)/12


def check(condition, statement):
    if not condition:
        raise ValueError(statement)


def equal(actual, expected, label):
    check(np.allclose(actual, expected, atol=EPS, rtol=0), f'{label}: got {actual}, expected {expected}')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_row(path, **criteria):
    with path.open(encoding='utf-8') as stream:
        matches = [r for r in csv.DictReader(stream) if all(r[k] == str(v) for k, v in criteria.items())]
    check(len(matches) == 1, f'Expected one record in {path.name} for {criteria}')
    return matches[0]


def preset_mm(script):
    """Read literal dimensions in each project's dataclasses.replace call without running a simulation."""
    tree = ast.parse(script.read_text(encoding='utf-8'))
    specs = []
    for call in ast.walk(tree):
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != 'replace':
            continue
        attrs = {kw.arg:kw.value for kw in call.keywords}
        if 'pitch_m' not in attrs:
            continue
        out = {}
        for field in ('pitch_m','height_m','base_radius_m','tip_radius_m'):
            node = attrs[field]
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'full':
                check(ast.literal_eval(node.args[0]) == 37, 'Expected 37 posts')
                node = node.args[1]
            if isinstance(node, ast.Constant):
                out[field] = round(float(node.value) * 1000, 12)
        specs.append(out)
    check(len(specs) == 1, f'Expected one pitch override in {script}')
    return specs[0]


@contextmanager
def session(name):
    gmsh.initialize(['gmsh', '-nopopup'], readConfigFiles=False)
    try:
        gmsh.option.setNumber('General.Terminal', 0)
        gmsh.option.setString('Geometry.OCCTargetUnit','MM')
        gmsh.model.add(name)
        yield gmsh.model.occ
    finally:
        gmsh.finalize()


def inspect_step(path):
    """Read STEP planes, topology and volume in source world coordinates."""
    with session('inspect') as occ:
        bodies = occ.importShapes(str(path))
        occ.synchronize()
        check(len(bodies)==1 and bodies[0][0]==3, f'Single solid required: {path.name}')
        faces = gmsh.model.getBoundary(bodies, oriented=False)
        face_types = Counter(gmsh.model.getType(*f) for f in faces)
        check(face_types == {'Plane':43,'Cone':37}, f'Unexpected surfaces: {face_types}')
        verts = np.array([gmsh.model.getValue(0, tag, []) for _,tag in gmsh.model.getEntities(0)])
        low, high = np.round(verts.min(axis=0),10), np.round(verts.max(axis=0),10)
        tips = []
        for dim, tag in faces:
            if gmsh.model.getType(dim,tag) != 'Plane':
                continue
            x,y,z = occ.getCenterOfMass(dim,tag)
            if abs(y-high[1]) < EPS:
                tips.append((x,y,z))
        check(len(tips)==37, 'Expected 37 tip end faces')
        levels = np.unique(np.round(verts[:,1],10))
        check(len(levels)==3, 'Expected backing bottom, backing top, and tip levels')
        volume = occ.getMass(*bodies[0])
        return low,high,levels,np.array(tips),volume,dict(face_types)


def generate(spec, centers, path):
    """Create one solid. Source world coordinate origin is the corner of the back plane."""
    with session(spec.name) as occ:
        base = occ.addBox(0,0,-spec.depth, spec.width,spec.backing,spec.depth)
        needles = [(3,occ.addCone(float(x),spec.backing,float(z),0,spec.height,0,
                                  spec.base_diameter/2,spec.tip_diameter/2)) for x,z in centers]
        solid,_ = occ.fuse([(3,base)],needles,removeObject=True,removeTool=True)
        occ.synchronize()
        check(len(solid)==1 and len(gmsh.model.getEntities(3))==1, 'OCC fuse failed')
        equal(occ.getMass(*solid[0]), spec.volume, 'Pre-export volume')
        gmsh.model.setEntityName(3,solid[0][1],spec.name)
        gmsh.write(str(path))
    # Replace only the writer's generic file, product and body labels for CAD tree display.
    # Geometry, units, references and topology remain untouched. Never applied to BM-01.
    label = spec.name.replace('_',' ') + ' gel patch'
    data = path.read_text(encoding='ascii')
    data = data.replace("FILE_NAME('Open CASCADE Shape Model'", f"FILE_NAME('{path.name}'")
    data = data.replace("('Author')", "('')")
    data = re.sub(r"PRODUCT\('Open CASCADE STEP translator [^']+',\s*'Open CASCADE STEP translator [^']+'",
                  f"PRODUCT('{spec.name}',\n  '{label}'", data)
    data = data.replace("MANIFOLD_SOLID_BREP('',", f"MANIFOLD_SOLID_BREP('{label}',")
    path.write_text(data,encoding='ascii')


def verify(path,spec,centers,reader):
    low,high,levels,tips,v,faces = inspect_step(path)
    equal(low,[0,0,-spec.depth],'World lower bound')
    equal(high,[spec.width,spec.height+spec.backing,0],'World upper bound')
    equal(levels,[0,spec.backing,spec.backing+spec.height],'Backing and tip levels')
    equal(v,spec.volume,'Reimported volume in mm^3')
    distances = np.linalg.norm(tips[:,None,[0,2]] - centers[None,:,:],axis=2)
    max_error = float(max(distances.min(axis=0).max(),distances.min(axis=1).max()))
    equal(max_error,0,'All 37 world tip centers')
    cad = reader(path)
    equal(cad.bounds_m*1e3, [[-spec.width/2,spec.width/2],[-spec.depth/2,spec.depth/2]], 'Plan bounds')
    equal(cad.height_m*1e3,spec.height,'All heights')
    equal(cad.base_radius_m*2e3,spec.base_diameter,'All base diameters')
    equal(cad.tip_radius_m*2e3,spec.tip_diameter,'All tip diameters')
    equal(cad.pitch_m*1e3,spec.pitch,'Nearest-neighbor pitch')
    equal(cad.centers_m*1e3, (centers-[spec.width/2,-spec.depth/2])*[1,-1], 'Solver-coordinate centers')
    return dict(filename=path.name,sha256=digest(path),number_of_solids=1,surface_counts=faces,
                nominal_dimensions_mm={k:v for k,v in asdict(spec).items() if k!='name'},
                world_min_xyz_mm=low.tolist(),world_max_xyz_mm=high.tolist(),
                backing_bottom_root_and_tip_y_mm=levels.tolist(),maximum_center_deviation_mm=max_error,
                analytic_volume_mm3=spec.volume,reimported_volume_mm3=v,
                absolute_volume_difference_mm3=abs(v-spec.volume),solver_geometry_readback='PASS')


def main(model):
    code = model/'simulation_code'
    sys.path.insert(0,str(code))
    from array_geometry import read_array_cad
    OUT.mkdir(exist_ok=True)
    cfg=json.loads((code/'array_config.json').read_text())
    master = (code/cfg['step_file']).resolve()
    source = read_array_cad(master)
    mn,mx,levels,*_ = inspect_step(master)
    equal(mn,[0,0,-6.6],'Master corner')
    equal(mx,[6.6,1.5,0],'Master extent')
    w,d = map(float,(mx-mn)[[0,2]])
    t,h = map(float,np.round(np.diff(levels),10))
    tool = Spec('BM-01_Master',w,d,t,h,round(float(source.base_radius_m[0])*2000,10),
                round(float(source.tip_radius_m[0])*2000,10),round(float(source.pitch_m)*1000,10))
    grid = np.rint(source.centers_m/source.pitch_m).astype(int)
    equal(grid * tool.pitch,source.centers_m*1e3, 'Exact master grid')
    row_counts = [int((grid[:,1]==j).sum()) for j in range(-3,4)]
    check(row_counts==[3,5,7,7,7,5,3], 'Unexpected populated rows')
    baseline = preset_mm(code/'simulate_array_enzyme.py')
    candidate = preset_mm(code/'candidate.py')
    common = preset_mm(code/'window.py')
    for field in ('pitch_m','base_radius_m'):
        equal([baseline[field],candidate[field]],common[field],field)
    nominal = load_row(model/'results/startup/cases.csv', case='h600_b100_dry_dt5')
    alternative = load_row(model/'results/candidate/startup.csv',case='h500_b100_dry_dt5')
    equal(float(nominal['height_um'])/1000,baseline['height_m'],'Baseline height')
    equal(float(alternative['tip_d_um'])/1000,2*candidate['tip_radius_m'],'Candidate tip')
    equal([float(nominal['backing_um']),float(alternative['backing_um'])],100.0,'Planar backing (um)')
    a = Spec('BM-02_Baseline',w,d,float(nominal['backing_um'])/1000,
             baseline['height_m'],2*baseline['base_radius_m'],2*baseline['tip_radius_m'],baseline['pitch_m'])
    b = Spec('BM-03_Candidate',w,d,float(alternative['backing_um'])/1000,
             float(alternative['height_um'])/1000,2*candidate['base_radius_m'],2*candidate['tip_radius_m'],candidate['pitch_m'])
    results = []
    for design in (tool,a,b):
        target = OUT / (design.name+'.step')
        centers = np.round(grid*[design.pitch,-design.pitch]+[w/2,-d/2],12)
        if design is tool:
            shutil.copyfile(master,target)
            check(target.read_bytes()==master.read_bytes(), 'Source and copied files differ')
        else:
            generate(design,centers,target)
        match = verify(target,design,centers,read_array_cad)
        print(design.name, 'PASS', match['reimported_volume_mm3'], 'mm^3')
        results.append(match)
    report = dict(status='PASS',gmsh_version=gmsh.__version__,
        original_step='Model/simulation_references/'+master.name,original_sha256=digest(master),
        byte_identical_master=True,
        basis='STEP world coordinates in mm. Base corner at (0,0,0). Plate into +X, -Z. Needles point along +Y.',
        scope='BM-01 is the supplied positive tooling. BM-02 and BM-03 represent nominal gel geometry only.',
        design_sources=['simulation_code/simulate_array_enzyme.py','simulation_code/window.py',
                        'simulation_code/candidate.py','results/startup/cases.csv','results/candidate/startup.csv'],
        rows_along_negative_Z=row_counts,dimensions_comparison_epsilon_mm=EPS,parts=results)
    (ROOT/'geometry_checks.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',type=Path,default=ROOT.parent.parent/'Model')
    main(parser.parse_args().model.resolve())
