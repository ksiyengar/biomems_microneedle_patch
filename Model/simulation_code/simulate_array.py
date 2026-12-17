"""Run the 37-post cast-array model and export its results."""

import argparse
import csv
import json
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from array_geometry import build_array_mesh, read_array_cad
from array_mechanics import MechanicsConfig, solve_mechanics
from array_transport import simulate_array_transport, steady_array_current_a
from delivery_geometry import BACKING, DERMIS, NEEDLE
from simulate_delivery import _first_t90, _read_inputs, _series, _verify_balances


HERE = Path(__file__).resolve().parent


def _inputs(args):
    path = args.config.resolve()
    settings = json.loads(path.read_text(encoding="utf-8"))
    _, transport, run = _read_inputs(path.parent / settings["delivery_config"], args.kinetics)
    run = run | settings["run"]
    for name in ("duration_s", "step_s", "sample_s"):
        value = getattr(args, name)
        if value is not None:
            run[name] = value
    if not np.isfinite(run["inlet_levodopa_uM"]) or run["inlet_levodopa_uM"] <= 0:
        raise ValueError("Set inlet_levodopa_uM to a positive finite concentration.")
    return settings, path.parent / settings["step_file"], transport, run


def _run_transport(mesh, parameters, run, *, prehydrated=False):
    return simulate_array_transport(
        mesh, parameters, inlet_mol_m3=run["inlet_levodopa_uM"] * 1e-3,
        duration_s=run["duration_s"], step_s=run["step_s"], sample_s=run["sample_s"],
        prehydrated=prehydrated,
    )


def _groups(centers):
    distance = np.linalg.norm(centers[:, None, :] - centers[None, :, :], axis=2)
    pitch = float(distance[distance > 0].min())
    neighbors = np.sum(np.isclose(distance, pitch, rtol=1e-5, atol=1e-10), axis=1)
    center = int(np.argmin(np.linalg.norm(centers - centers.mean(axis=0), axis=1)))
    labels = np.where(neighbors < neighbors.max(), "edge", "interior")
    labels[center] = "center"
    return center, labels, pitch


def _write_series(path, columns):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        writer.writerows(zip(*columns.values(), strict=True))


def _electrode_posts(mesh, dry):
    electrode_posts = mesh.cell_post[mesh.electrode_cells]
    count = len(mesh.cad.centers_m)
    surface = np.full((len(dry.time_s), count), np.nan)
    current = np.zeros_like(surface)
    beneath_posts = electrode_posts >= 0
    posts = electrode_posts[beneath_posts]
    if len(np.unique(posts)) != len(posts):
        raise RuntimeError("Expected at most one electrode tile below each post.")
    local = dry.current_by_electrode_a[:, beneath_posts]
    surface[:, posts] = dry.surface_by_electrode_mol_m3[:, beneath_posts] * 1e6
    current[:, posts] = local * 1e9
    empty = dry.current_by_electrode_a[:, ~beneath_posts].sum(axis=1) * 1e9
    if not np.allclose(current.sum(axis=1) + empty, dry.current_a * 1e9, rtol=1e-10, atol=1e-12):
        raise RuntimeError("The electrode tile currents do not sum to the patch current.")
    return surface, current, empty


def _calibrate(mesh, parameters, inlet_uM):
    def current_at(concentration_uM):
        return steady_array_current_a(mesh, parameters, concentration_uM * 1e-3) * 1e9

    concentrations = inlet_uM * np.array([0, 0.1, 0.5, 0.95, 1, 1.05, 2])
    currents = np.array([current_at(value) for value in concentrations])
    sensitivity = (currents[5] - currents[3]) / (concentrations[5] - concentrations[3])
    return concentrations, currents, float(sensitivity)


def _correlations(hydration, stress):
    centered_hydration = hydration - hydration.mean(axis=0)
    centered_stress = stress - stress.mean(axis=0)
    norm = np.linalg.norm(centered_hydration, axis=0) * np.linalg.norm(centered_stress, axis=0)
    product = np.einsum("ij,ij->j", centered_hydration, centered_stress)
    return np.divide(product, norm, out=np.full_like(product, np.nan), where=norm > 0)


def _save_plot(path, series, post_hydration, post_stress, post_tip, centers, center, labels, steady):
    t = series["time_s"] / 60
    figure, axes = plt.subplots(2, 3, figsize=(15, 8.6), layout="constrained")
    uptake, stress, current, stress_hydration, deflection, array_map = axes.flat
    blue, green, rust = "#23679b", "#17776e", "#a55029"
    hydration_pct = post_hydration * 100
    for label, color in (("center", blue), ("edge", green)):
        selected = labels == label
        caption = label.capitalize()
        for axis, values in ((uptake, hydration_pct), (stress, post_stress), (deflection, post_tip)):
            axis.plot(t, values[:, selected].mean(axis=1), color=color, label=caption)
        uptake.fill_between(t, hydration_pct[:, selected].min(axis=1), hydration_pct[:, selected].max(axis=1),
                            color=color, alpha=0.13)
        stress_hydration.plot(hydration_pct[:, selected].mean(axis=1),
                              post_stress[:, selected].mean(axis=1), color=color, label=caption)
    uptake.plot(t, 100 * series["backing_hydration_fraction"], color=rust, label="Backing")
    uptake.set(title="Fluid uptake", ylabel="Mean hydration (% of saturation)", ylim=(0, 104))
    stress.set(title="Axial stress at fixed closure", ylabel="Peak cell-mean compression (kPa)")
    stress_hydration.set(title="Stress versus hydration", xlabel="Mean needle hydration (%)",
                         ylabel="Peak cell-mean compression (kPa)")
    deflection.set(title="Mechanical tip displacement", ylabel="Signed displacement (µm)")
    current.plot(t, series["faradaic_current_magnitude_nA"], color=rust, label="Dry startup")
    current.plot(t, series["prehydrated_current_magnitude_nA"], color=green, label="Prehydrated control")
    current.axhline(steady, color="#62727d", linestyle=":", label="Fully wet steady current")
    current.set(title="Integrated electrode", ylabel="Faradaic current magnitude (nA)")
    location = array_map.scatter(*centers.T, c=post_hydration[-1] * 100, s=175, cmap="viridis", edgecolor="#203c50")
    array_map.scatter(*centers[center], s=240, facecolor="none", edgecolor=rust, linewidth=1.7)
    array_map.set(title="CAD post locations at final time", xlabel="x (mm)", ylabel="y (mm)", aspect="equal")
    figure.colorbar(location, ax=array_map, label="Mean hydration (%)", shrink=0.75)
    for axis in (uptake, stress, current, deflection):
        axis.set(xlabel="Elapsed time (min)", xlim=(0, t[-1]))
        axis.legend(frameon=False, fontsize=8)
    for axis in axes.flat:
        axis.spines[["top", "right"]].set_visible(False)
        axis.set_axisbelow(True)
        axis.grid(color="#e5ecef", linewidth=0.8)
    figure.suptitle("37-needle array | Dermal uptake, mechanical response, and levodopa signal", fontsize=16)
    figure.savefig(path, dpi=160)
    plt.close(figure)


def _save_fields(path, mesh, dry, wet, mechanics):
    np.savez_compressed(
        path, time_s=dry.time_s, cell_xyz_m=mesh.cell_xyz_m, region=mesh.region,
        cell_volume_m3=mesh.volume_m3, cell_post_zero_based=mesh.cell_post,
        post_centers_m=mesh.cad.centers_m, needle_cell_ids=mesh.needle_cell_ids,
        needle_edges_m=mesh.needle_edges_m, needle_face_radii_m=mesh.needle_face_radii_m,
        electrode_cells=mesh.electrode_cells, electrode_tile_zero_based=mesh.electrode_tile,
        electrode_area_m2=mesh.electrode_area_m2, backing_cell_ids=mesh.backing_cell_ids,
        dermis_cell_ids=mesh.dermis_cell_ids, hydration_fraction=dry.hydration.astype("float32"),
        levodopa_mol_m3=dry.aqueous_levodopa_mol_m3.astype("float32"),
        axial_stress_pa=mechanics.axial_stress_pa.astype("float32"),
        cap_axial_stress_pa=mechanics.tip_axial_stress_pa.astype("float32"),
        axial_displacement_m=mechanics.axial_displacement_m.astype("float32"),
        electrode_surface_mol_m3=dry.surface_by_electrode_mol_m3.astype("float32"),
        electrode_current_a=dry.current_by_electrode_a.astype("float32"),
        prehydrated_electrode_current_a=wet.current_by_electrode_a.astype("float32"),
    )


def _save_viewer(path, mesh, result, wet, mechanics, metrics, center, labels, steady, wet_depth_um):
    time = result.time_s
    frames = np.unique(np.searchsorted(time, np.linspace(0, time[-1], min(181, len(time)))))
    post_ids = mesh.needle_cell_ids

    def sampled(values):
        return np.round(values[frames], 5).tolist()

    def optional(values):
        return [[float(value) if np.isfinite(value) else None for value in row] for row in values[frames]]

    data = {
        "time": sampled(time / 60),
        "xy": np.round(mesh.cad.centers_m * 1e3, 6).tolist(),
        "z": (mesh.needle_edges_m * 1e6).tolist(),
        "radii": (mesh.needle_face_radii_m * 1e6).tolist(),
        "wetDepth": wet_depth_um,
        "center": center,
        "groups": labels.tolist(),
        "steady": steady,
        "current": sampled(result.current_a * 1e9),
        "prehydrated": sampled(wet.current_a * 1e9),
        "hydration": sampled(metrics["hydration_pct"]),
        "stress": sampled(metrics["peak_compression_kPa"]),
        "tip": sampled(metrics["tip_displacement_um"]),
        "capStress": sampled(metrics["cap_compression_kPa"]),
        "force": sampled(metrics["reaction_uN"]),
        "aqueous": sampled(metrics["needle_mean_levodopa_uM"]),
        "surface": optional(metrics["under_post_electrode_surface_nM"]),
        "localCurrent": optional(metrics["under_post_electrode_current_nA"] * 1000),
        "isf": sampled(metrics["gel_water_uL"]),
        "cellHydration": sampled(result.hydration[:, post_ids] * 100),
        "cellStress": sampled(-mechanics.axial_stress_pa * 1e-3),
        "cellAqueous": sampled(result.aqueous_levodopa_mol_m3[:, post_ids] * 1e3),
        "displacement": sampled(mechanics.axial_displacement_m * 1e6),
    }
    template = (HERE / "array_viewer.html").read_text(encoding="utf-8")
    path.write_text(template.replace("/* ARRAY_SIMULATION_DATA */ null", json.dumps(
        data, separators=(",", ":"), allow_nan=False,
    )), encoding="utf-8")


def _run(args, output):
    settings, step, parameters, run = _inputs(args)
    print("Reading the CAD master and building shared transport domains", flush=True)
    cad = read_array_cad(step)
    mesh = build_array_mesh(cad, **settings["geometry"])
    center, labels, pitch = _groups(cad.centers_m)
    print(f"Solving dry and prehydrated startup for {len(cad.centers_m)} posts "
          f"and {len(mesh.volume_m3):,} transport cells", flush=True)
    dry = _run_transport(mesh, parameters, run)
    wet = _run_transport(mesh, parameters, run, prehydrated=True)
    for state in (dry, wet):
        if (not np.isfinite(state.hydration).all()
                or state.hydration.min() < -1e-9 or state.hydration.max() > 1 + 1e-9
                or not np.isfinite(state.aqueous_levodopa_mol_m3).all()
                or state.aqueous_levodopa_mol_m3.min() < -1e-12):
            raise RuntimeError("Invalid water saturation or levodopa concentration in the transport results.")
    series = _series(mesh, parameters, dry)
    balances = {
        "dry": _verify_balances(series),
        "prehydrated": _verify_balances(_series(mesh, parameters, wet)),
    }
    concentrations, currents, sensitivity = _calibrate(mesh, parameters, run["inlet_levodopa_uM"])
    steady = float(currents[4])
    t90 = {name: _first_t90(state.time_s, state.current_a, steady * 1e-9)
           for name, state in (("dry", dry), ("prehydrated", wet))}
    print("Computing stress and displacement for each post from its local hydration field", flush=True)
    post_ids = mesh.needle_cell_ids
    volume = mesh.volume_m3[post_ids]
    weights = volume / np.sum(volume, axis=1, keepdims=True)
    local_hydration = dry.hydration[:, post_ids]
    post_hydration = np.einsum("tnc,nc->tn", local_hydration, weights)
    post_levodopa = np.einsum("tnc,nc->tn", dry.aqueous_levodopa_mol_m3[:, post_ids], weights) * 1e3
    mechanics_parameters = MechanicsConfig(**settings["mechanics"])
    areas = np.pi * mesh.needle_face_radii_m**2
    mechanics_hydration = np.clip(local_hydration, 0, 1)
    mechanics = solve_mechanics(cad.centers_m, mesh.needle_edges_m, areas, mechanics_hydration, mechanics_parameters)
    softened = solve_mechanics(cad.centers_m, mesh.needle_edges_m, areas, mechanics_hydration, replace(
        mechanics_parameters, young_modulus_wet_pa=mechanics_parameters.young_modulus_wet_pa / 2,
    ))
    peak_stress = mechanics.peak_compressive_stress_pa * 1e-3
    cap_stress = -mechanics.tip_axial_stress_pa * 1e-3
    signed_tip_displacement = mechanics.tip_displacement_m * 1e6
    compression_r = _correlations(post_hydration, peak_stress)
    surface, local_current, current_empty_tiles = _electrode_posts(mesh, dry)

    series.update({
        "prehydrated_current_magnitude_nA": wet.current_a * 1e9,
        "unoccupied_tile_current_magnitude_nA": current_empty_tiles,
        "center_needle_hydration_fraction": post_hydration[:, center],
        "edge_needle_hydration_fraction": post_hydration[:, labels == "edge"].mean(axis=1),
        "patch_reaction_uN": mechanics.tip_force_n.sum(axis=1) * 1e6,
        "center_peak_compression_kPa": peak_stress[:, center],
        "edge_mean_peak_compression_kPa": peak_stress[:, labels == "edge"].mean(axis=1),
        "center_cap_compression_kPa": cap_stress[:, center],
        "center_tip_displacement_um": signed_tip_displacement[:, center],
        "edge_mean_tip_displacement_um": signed_tip_displacement[:, labels == "edge"].mean(axis=1),
        "center_peak_compression_half_wet_modulus_kPa": softened.peak_compressive_stress_pa[:, center] * 1e-3,
    })
    metrics = {
        "hydration_pct": 100 * post_hydration,
        "needle_mean_levodopa_uM": post_levodopa,
        "peak_compression_kPa": peak_stress,
        "cap_compression_kPa": cap_stress,
        "tip_displacement_um": signed_tip_displacement,
        "reaction_uN": mechanics.tip_force_n * 1e6,
        "under_post_electrode_surface_nM": surface,
        "under_post_electrode_current_nA": np.where(np.isnan(surface), np.nan, local_current),
    }
    centers_mm = cad.centers_m * 1e3
    n = len(centers_mm)
    samples = len(dry.time_s)
    _write_series(output / "time_series.csv", series)
    _write_series(output / "post_metrics.csv", {
        "time_s": np.repeat(dry.time_s, n),
        "post_id": np.tile(np.arange(1, n + 1), samples),
        "group": np.tile(labels, samples),
        "x_mm": np.tile(centers_mm[:, 0], samples),
        "y_mm": np.tile(centers_mm[:, 1], samples),
        **{name: np.where(np.isnan(values), "", values.astype(str)).reshape(-1) for name, values in metrics.items()},
    })
    _write_series(output / "calibration.csv", {
        "remote_dermis_levodopa_uM": concentrations, "steady_faradaic_current_magnitude_nA": currents,
    })

    time_step_check = None
    if args.verify_time_step:
        print("Verifying dry startup at half the time step", flush=True)
        check_run = run | {"step_s": run["step_s"] / 2}
        refined = _run_transport(mesh, parameters, check_run)
        balances["half_time_step"] = _verify_balances(_series(mesh, parameters, refined))
        if not np.array_equal(refined.time_s, dry.time_s):
            raise RuntimeError("Time-step comparison requires identical output times.")
        refined_t90 = _first_t90(refined.time_s, refined.current_a, steady * 1e-9)
        time_step_check = {
            "step_s": check_run["step_s"],
            "t90_s": refined_t90,
            "t90_change_s": None if refined_t90 is None or t90["dry"] is None else refined_t90 - t90["dry"],
            "max_current_change_nA": float(np.max(np.abs(refined.current_a - dry.current_a)) * 1e9),
            "max_needle_cell_hydration_change_percentage_points": float(
                np.max(np.abs(refined.hydration[:, post_ids] - local_hydration)) * 100),
        }

    def optional_number(value):
        return float(value) if np.isfinite(value) else None

    patch = {
        "cad_file": settings["step_file"],
        "post_count": n,
        "center_post_id": center + 1,
        "edge_post_count": int(np.count_nonzero(labels == "edge")),
        "nearest_pitch_mm": pitch * 1e3,
        "needle_height_um": float(cad.height_m[0] * 1e6),
        "base_diameter_um_min_max": [float(2e6 * cad.base_radius_m.min()), float(2e6 * cad.base_radius_m.max())],
        "tip_diameter_um_min_max": [float(2e6 * cad.tip_radius_m.min()), float(2e6 * cad.tip_radius_m.max())],
        "shared_backing_area_mm2": float(np.sum(mesh.tile_areas_m2) * 1e6),
        "electrode_area_mm2": float(np.sum(mesh.electrode_area_m2) * 1e6),
        "electrode_tile_count": int(len(mesh.electrode_cells)),
        "wetted_area_mm2": float(np.sum(mesh.wetted_area_m2) * 1e6),
        "cells": {name: int(np.count_nonzero(mesh.region == region))
                  for name, region in (("dermis", DERMIS), ("needle", NEEDLE), ("backing", BACKING))},
    }
    results = {
        "dry_t90_s": t90["dry"],
        "prehydrated_t90_s": t90["prehydrated"],
        "steady_current_nA": steady,
        "steady_sensitivity_nA_per_uM": sensitivity,
        "dry_final_current_nA": float(dry.current_a[-1] * 1e9),
        "dry_final_electrode_surface_nM": float(dry.surface_mol_m3[-1] * 1e6),
        "dry_final_needle_hydration_fraction": float(series["needle_hydration_fraction"][-1]),
        "dry_final_backing_hydration_fraction": float(series["backing_hydration_fraction"][-1]),
        "dry_final_gel_water_uL": float(series["gel_water_uL"][-1]),
        "center_stress_hydration_pearson_r": optional_number(compression_r[center]),
        "center_peak_compression_kPa_dry_final": peak_stress[[0, -1], center].tolist(),
        "center_cap_compression_kPa_dry_final": cap_stress[[0, -1], center].tolist(),
        "edge_mean_peak_compression_kPa_dry_final": series["edge_mean_peak_compression_kPa"][[0, -1]].tolist(),
        "center_needle_tip_displacement_um_dry_final": signed_tip_displacement[[0, -1], center].tolist(),
        "patch_reaction_uN_dry_final": series["patch_reaction_uN"][[0, -1]].tolist(),
        "center_final_compression_half_wet_modulus_kPa": float(
            series["center_peak_compression_half_wet_modulus_kPa"][-1]),
    }
    checkpoints = []
    for minute in (60, 120, 180, 240):
        if minute * 60 <= dry.time_s[-1]:
            checkpoints.append({
                "time_min": minute,
                "faradaic_current_nA": float(np.interp(minute * 60, dry.time_s, series["faradaic_current_magnitude_nA"])),
                "needle_hydration_fraction": float(np.interp(minute * 60, dry.time_s, series["needle_hydration_fraction"])),
                "backing_hydration_fraction": float(np.interp(minute * 60, dry.time_s, series["backing_hydration_fraction"])),
            })
    mesh_check = None
    if args.verify_axial_mesh:
        print("Verifying the steady current on an axially refined mesh", flush=True)
        fine_geometry = settings["geometry"] | {
            name: 2 * settings["geometry"][name] for name in ("needle_cells", "dermis_cells", "backing_cells")
        }
        fine_mesh = build_array_mesh(cad, **fine_geometry)
        fine_current = steady_array_current_a(fine_mesh, parameters, run["inlet_levodopa_uM"] * 1e-3) * 1e9
        mesh_check = {
            "cells": len(fine_mesh.volume_m3),
            "relative_steady_current_change": (fine_current / steady - 1) if steady else None,
            "steady_current_nA": float(fine_current),
        }
    metadata = {
        "geometry": patch,
        "geometry_settings": settings["geometry"],
        "run_settings": run,
        "transport_parameters": asdict(parameters),
        "mechanics_parameters": asdict(mechanics_parameters),
        "results": results,
        "dry_start_checkpoints": checkpoints,
        "checks": {
            "mass_balance": balances,
            "max_contact_residual_m": float(np.max(mechanics.max_contact_residual_m)),
            "half_time_step": time_step_check,
            "double_axial_resolution": mesh_check,
        },
        "assumptions": {
            "geometry": "All cast posts are assumed to reproduce the steel CAD mold master. The cast backing planform is modeled by the master footprint.",
            "transport": "A shared effective dermis supplies the immersed ends. Remote tissue is held at full hydration and fixed levodopa concentration. Backing, dermis and electrode are reduced finite-volume domains. The geometry stays fixed during transport.",
            "electrode": "The Faradaic magnitudes sum local reaction over the modeled footprint. Below-post tiles report electrode location, and shared backing allows analyte from neighboring posts.",
            "mechanics": "A held post-insertion backing closure loads tapered axial posts against a shared elastic dermis half-space. Local hydration drives axial eigenstrain and optional stiffness variation. Peak compression is a cell-mean and depends on sampling resolution near the tip. Cap compression is axial reaction divided by flat-tip area. The model omits puncture, shaft friction, bending and transport feedback from stress or deformation.",
            "interpretation": "The stress–hydration correlation describes this simulated loading case. The parameters and signal require experimental calibration.",
        },
    }
    (output / "run.json").write_text(json.dumps(metadata, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    _save_fields(output / "fields.npz", mesh, dry, wet, mechanics)
    _save_plot(output / "summary.png", series, post_hydration, peak_stress, signed_tip_displacement,
               centers_mm, center, labels, steady)
    _save_viewer(output / "viewer.html", mesh, dry, wet, mechanics,
                 metrics | {"gel_water_uL": series["gel_water_uL"]}, center, labels, steady,
                 settings["geometry"]["wetted_depth_um"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=HERE / "array_config.json")
    parser.add_argument("--output", type=Path, default=HERE / "results_array")
    parser.add_argument("--kinetics", choices=("linear", "enzyme"))
    parser.add_argument("--duration-s", type=float)
    parser.add_argument("--step-s", type=float)
    parser.add_argument("--sample-s", type=float)
    parser.add_argument("--verify-time-step", action="store_true", help="Repeat the dry startup at half the time step")
    parser.add_argument("--verify-axial-mesh", action="store_true", help="Recompute steady current at twice the axial resolution")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error(f"Output already exists. Choose a new directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".array-", dir=output.parent) as staging:
        staged_output = Path(staging) / "run"
        staged_output.mkdir()
        _run(args, staged_output)
        staged_output.rename(output)
    print(f"Completed simulation and offline viewer in {output}", flush=True)


if __name__ == "__main__":
    main()
