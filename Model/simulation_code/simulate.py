"""Run the STEP-based microneedle hydration and elasticity simulation."""

import argparse
import csv
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

import meshio
import numpy as np
from skfem import Basis, ElementTetP1

from elasticity import Elasticity
from geometry import mesh_center_needle
from hydration import hydration_frames


PROJECT_DIR = Path(__file__).resolve().parent
DEFAULT_STEP = PROJECT_DIR.parent / "simulation_references" / "pdms_master_mold.step"


def _positive_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("expected a finite positive number")
    return number


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step", type=Path, default=DEFAULT_STEP, help="Y-up STEP master")
    parser.add_argument("--output", type=Path, default=PROJECT_DIR / "results", help="new output directory")
    parser.add_argument("--mesh-size-um", type=_positive_float, default=75.0, help="maximum tetrahedral mesh size")
    parser.add_argument("--duration-s", type=_positive_float, default=300.0)
    parser.add_argument("--step-s", type=_positive_float, default=2.0, help="maximum diffusion time step")
    parser.add_argument("--frames", type=int, default=15, help="saved time frames after the dry frame")
    parser.add_argument("--young-kpa", type=_positive_float, default=50.0, help="Young's modulus")
    parser.add_argument("--poisson", type=float, default=0.3)
    parser.add_argument("--diffusivity-m2-s", type=_positive_float, default=1e-10)
    parser.add_argument("--swelling-strain", type=float, default=0.00035,
                        help="free linear strain at full hydration (fraction)")
    parser.add_argument("--compression-um", type=float, default=0.15,
                        help="downward tip displacement held through the run")
    args = parser.parse_args()
    args.step = args.step.resolve()
    args.output = args.output.resolve()
    if not args.step.is_file():
        parser.error(f"STEP file does not exist: {args.step}")
    if args.output.exists():
        parser.error(f"output already exists. Choose a new --output directory: {args.output}")
    if args.frames < 1:
        parser.error("--frames must be at least 1")
    if not -1 < args.poisson < 0.5:
        parser.error("--poisson must be between -1 and 0.5")
    for number, option in ((args.swelling_strain, "--swelling-strain"), (args.compression_um, "--compression-um")):
        if not math.isfinite(number) or number < 0:
            parser.error(f"{option} must be finite and nonnegative")
    return args


def _run(args: argparse.Namespace, output: Path) -> None:
    geometry = mesh_center_needle(args.step, output / "master.stl", args.mesh_size_um)
    mesh = geometry.mesh
    print(f"Center post: {mesh.nvertices:,} nodes, {mesh.nelements:,} tetrahedra", flush=True)
    elasticity = Elasticity(mesh, args.young_kpa * 1e3, args.poisson, args.compression_um * 1e-6, args.swelling_strain)
    points_um = mesh.p.T * 1e6
    tetrahedra = [("tetra", mesh.t.T)]
    cell_volumes_m3 = Basis(mesh, ElementTetP1()).dx.sum(axis=1)
    volume_weights = cell_volumes_m3 / cell_volumes_m3.sum()
    collection = ET.Element("VTKFile", type="Collection", version="0.1", byte_order="LittleEndian")
    series = ET.SubElement(collection, "Collection")
    rows = []

    for index, (time_s, hydration) in enumerate(hydration_frames(mesh, args.diffusivity_m2_s, args.duration_s,
                                                               args.step_s, args.frames)):
        result = elasticity.solve(hydration)
        displacement_um = result.displacement_m * 1e6
        stress_kpa = result.von_mises_pa * 1e-3
        axial_stress_kpa = result.axial_stress_pa * 1e-3
        filename = f"needle_{index:04d}.vtu"
        meshio.write_points_cells(output / filename, points_um, tetrahedra,
                                   point_data={"hydration_fraction": hydration, "displacement_um": displacement_um},
                                   cell_data={"von_mises_kpa": [stress_kpa], "axial_stress_kpa": [axial_stress_kpa]})
        ET.SubElement(series, "DataSet", timestep=f"{time_s:.12g}", group="", part="0", file=filename)
        rows.append({
            "time_s": time_s,
            "mean_hydration_fraction": float(volume_weights @ hydration[mesh.t].mean(axis=0)),
            "tip_compression_reaction_n": float(result.tip_force_n),
            "peak_von_mises_kpa": float(stress_kpa.max()),
            "mean_von_mises_kpa": float(volume_weights @ stress_kpa),
            "min_axial_stress_kpa": float(axial_stress_kpa.min()),
            "max_axial_stress_kpa": float(axial_stress_kpa.max()),
            "max_displacement_um": float(np.linalg.norm(displacement_um, axis=1).max()),
            "peak_elastic_strain": float(result.peak_elastic_strain),
        })

    with (output / "metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    metadata = {
        "cad_source": str(args.step),
        "geometry": {
            "height_um": geometry.height_um,
            "base_diameter_um": geometry.base_diameter_um,
            "tip_diameter_um": geometry.tip_diameter_um,
            "pitch_um": geometry.pitch_um,
            "post_count_in_master": geometry.post_count,
            "center_post_cad_volume_mm3": geometry.cad_volume_mm3,
            "center_post_mesh_volume_mm3": float(cell_volumes_m3.sum() * 1e9),
            "nodes": int(mesh.nvertices),
            "tetrahedra": int(mesh.nelements),
        },
        "parameters": {name: value for name, value in vars(args).items() if name not in ("step", "output")},
        "boundary_conditions": {
            "base": "fixed displacement, no solvent flux",
            "tip": "prescribed axial displacement, free lateral displacement, no solvent flux",
            "side": "traction free, saturated with solvent for t > 0",
        },
    }
    (output / "run.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    ET.indent(collection)
    ET.ElementTree(collection).write(output / "simulation.pvd", encoding="utf-8", xml_declaration=True)
    print(f"Saved {len(rows)} frames through {rows[-1]['time_s']:g} s. "
          f"Final mean hydration {rows[-1]['mean_hydration_fraction']:.3f}.")


def main() -> None:
    args = _arguments()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent, prefix=".microneedle-") as temporary:
        working_output = Path(temporary) / "run"
        working_output.mkdir()
        _run(args, working_output)
        working_output.rename(args.output)
    print(f"ParaView time series: {args.output / 'simulation.pvd'}")


if __name__ == "__main__":
    main()
