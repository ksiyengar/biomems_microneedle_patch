"""Run the localized dermis-to-electrode model and screen its rate limitations."""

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

from delivery_geometry import BACKING, DERMIS, NEEDLE, DeliveryMesh, build_mesh
from delivery_solver import TransportParameters, TransportResult, simulate_transport, steady_current_a


PROJECT_DIR = Path(__file__).resolve().parent


def _read_inputs(config_path: Path, kinetics: str | None) -> tuple[dict, TransportParameters, dict]:
    inputs = json.loads(config_path.read_text(encoding="utf-8"))
    settings = inputs["transport"]
    for field in ("water_diffusivity_m2_s", "analyte_diffusivity_m2_s", "water_capacity", "partition"):
        settings[field] = tuple(settings[field])
    if kinetics is not None:
        settings["kinetics"] = kinetics
    run = inputs["run"]
    if not np.isfinite(run["inlet_levodopa_uM"]) or run["inlet_levodopa_uM"] <= 0:
        raise ValueError("Use a positive inlet_levodopa_uM for the response and sensitivity analysis.")
    return inputs["geometry"], TransportParameters(**settings), run


def _first_t90(time_s: np.ndarray, current_a: np.ndarray, steady_a: float) -> float | None:
    threshold = 0.9 * steady_a
    reached = np.flatnonzero(current_a >= threshold)
    if not len(reached) or threshold <= 0:
        return None
    upper = int(reached[0])
    if upper == 0:
        return float(time_s[0])
    lower = upper - 1
    fraction = (threshold - current_a[lower]) / (current_a[upper] - current_a[lower])
    return float(time_s[lower] + fraction * (time_s[upper] - time_s[lower]))


def _response(mesh: DeliveryMesh, parameters: TransportParameters, run: dict,
              *, prehydrated: bool = False) -> tuple[TransportResult, dict]:
    inlet = run["inlet_levodopa_uM"] * 1e-3
    response = simulate_transport(mesh, parameters, inlet_mol_m3=inlet, duration_s=run["duration_s"],
                                  step_s=run["step_s"], sample_s=run["sample_s"], prehydrated=prehydrated)
    steady_a = steady_current_a(mesh, parameters, inlet)
    increment = 0.05 * inlet
    slope = (steady_current_a(mesh, parameters, inlet + increment)
             - steady_current_a(mesh, parameters, inlet - increment)) / (2 * increment)
    metrics = {
        "t90_s": _first_t90(response.time_s, response.current_a, steady_a),
        "steady_current_nA": float(steady_a * 1e9),
        "steady_sensitivity_nA_per_uM": float(slope * 1e6),
        "final_current_nA": float(response.current_a[-1] * 1e9),
    }
    return response, metrics


def _multiply_region(values: tuple[float, float, float], region: int) -> tuple[float, float, float]:
    changed = list(values)
    changed[region] *= 2
    return tuple(changed)


def _screen_cases(parameters: TransportParameters) -> list[tuple[str, TransportParameters]]:
    reaction = "enzyme_jmax_mol_m2_s" if parameters.kinetics == "enzyme" else "reaction_rate_m_s"
    cases = []
    for region, name in ((DERMIS, "Dermis"), (NEEDLE, "Needle"), (BACKING, "Backing")):
        faster = _multiply_region(parameters.analyte_diffusivity_m2_s, region)
        cases.append((f"{name} levodopa diffusivity", replace(parameters, analyte_diffusivity_m2_s=faster)))
    cases.append(("Needle hydration diffusivity", replace(
        parameters, water_diffusivity_m2_s=_multiply_region(parameters.water_diffusivity_m2_s, NEEDLE)
    )))
    cases.append(("Backing hydration diffusivity", replace(
        parameters, water_diffusivity_m2_s=_multiply_region(parameters.water_diffusivity_m2_s, BACKING)
    )))
    if parameters.analyte_interface_velocity_m_s is not None:
        cases.append(("Skin–gel levodopa transfer", replace(
            parameters, analyte_interface_velocity_m_s=2 * parameters.analyte_interface_velocity_m_s
        )))
    cases.append(("Surface reaction capacity", replace(parameters, **{reaction: 2 * getattr(parameters, reaction)})))
    return cases


def _mean_in_region(data: np.ndarray, mesh: DeliveryMesh, region: int) -> np.ndarray:
    cells = mesh.region == region
    return np.average(data[:, cells], axis=1, weights=mesh.volume_m3[cells])


def _series(mesh: DeliveryMesh, parameters: TransportParameters, result: TransportResult) -> dict[str, np.ndarray]:
    gel = mesh.region != DERMIS
    water_weights = mesh.volume_m3[gel] * np.asarray(parameters.water_capacity)[mesh.region[gel]]
    return {
        "time_s": result.time_s,
        "needle_hydration_fraction": _mean_in_region(result.hydration, mesh, NEEDLE),
        "backing_hydration_fraction": _mean_in_region(result.hydration, mesh, BACKING),
        "gel_water_uL": (result.hydration[:, gel] @ water_weights) * 1e9,
        "needle_aqueous_levodopa_uM": _mean_in_region(result.aqueous_levodopa_mol_m3, mesh, NEEDLE) * 1e3,
        "backing_aqueous_levodopa_uM": _mean_in_region(result.aqueous_levodopa_mol_m3, mesh, BACKING) * 1e3,
        "electrode_surface_levodopa_uM": result.surface_mol_m3 * 1e3,
        "faradaic_current_magnitude_nA": result.current_a * 1e9,
        "model_water_inventory_m3": result.water_inventory_m3,
        "water_supplied_m3": result.water_supplied_m3,
        "water_balance_error_m3": result.water_balance_error_m3,
        "levodopa_inventory_mol": result.levodopa_inventory_mol,
        "levodopa_supplied_mol": result.levodopa_supplied_mol,
        "levodopa_reacted_mol": result.levodopa_reacted_mol,
        "levodopa_balance_error_mol": result.levodopa_balance_error_mol,
    }


def _verify_balances(series: dict[str, np.ndarray]) -> dict[str, float]:
    balances = {}
    for name, units, inventory_key in (("water", "m3", "model_water_inventory_m3"),
                                      ("levodopa", "mol", "levodopa_inventory_mol")):
        inventory = series[inventory_key]
        supply = series[f"{name}_supplied_{units}"]
        scale = inventory[0] + np.max(np.abs(supply))
        error = float(np.max(np.abs(series[f"{name}_balance_error_{units}"])))
        if not np.isfinite(error) or error > 1e-7 * scale:
            raise RuntimeError(f"The {name} inventory balance did not close.")
        balances[f"max_{name}_balance_error_{units}"] = error
        balances[f"max_{name}_relative_balance_error"] = error / float(scale)
    return balances


def _save_plots(output: Path, series: dict[str, np.ndarray], rows: list[dict], inlet_uM: float) -> None:
    figure, axes = plt.subplots(2, 2, figsize=(12, 8.0), layout="constrained")
    minutes = series["time_s"] / 60
    baseline = rows[0]
    t90 = baseline["t90_s"]
    blue, green, orange = "#216696", "#178273", "#ba5522"

    uptake, delivery, current, screen = axes.ravel()
    uptake.plot(minutes, series["needle_hydration_fraction"] * 100, label="Needle", color=blue, lw=2)
    uptake.plot(minutes, series["backing_hydration_fraction"] * 100, label="Backing", color=green, lw=2)
    uptake.set(title="Fluid uptake", xlabel="Time (min)", ylabel="Mean hydration (% of saturation)", ylim=(0, 104))
    uptake.legend(loc="lower right", frameon=False)

    delivery.plot(minutes, series["needle_aqueous_levodopa_uM"], color=blue, lw=2)
    delivery.set(title="Levodopa delivery", xlabel="Time (min)", ylabel="Needle mean (µM)")
    delivery.tick_params(axis="y", colors=blue)
    delivery.yaxis.label.set_color(blue)
    surface = delivery.twinx()
    surface.plot(minutes, series["electrode_surface_levodopa_uM"] * 1e3, color=orange, lw=2)
    surface.set_ylabel("Electrode surface (nM)", color=orange)
    surface.tick_params(axis="y", colors=orange)
    surface.spines["top"].set_visible(False)

    current.plot(minutes, series["faradaic_current_magnitude_nA"], color=orange, lw=2, label="Dry startup")
    current.plot(minutes, series["prehydrated_current_magnitude_nA"], color=green, lw=2, label="Prehydrated control")
    current.axhline(baseline["steady_current_nA"], color="#737e89", linestyle=":", label="Fully wetted steady current")
    if t90 is not None:
        current.axvline(t90 / 60, color=blue, linestyle="--", label=f"t90 = {t90 / 60:.1f} min")
    current.set(title="Electrochemical response", xlabel="Time (min)", ylabel="Faradaic current magnitude (nA)")
    current.legend(loc="best", frameon=False)

    positions = np.arange(len(rows) - 1)
    base_slope = baseline["steady_sensitivity_nA_per_uM"]
    if base_slope > 0:
        sensitivity_change = [100 * (row["steady_sensitivity_nA_per_uM"] / base_slope - 1) for row in rows[1:]]
        screen.barh(positions - 0.15, sensitivity_change, height=0.28, color=blue, label="Steady sensitivity")
    if t90 is not None and t90 > 0:
        response_change = [100 * (row["t90_s"] / t90 - 1) if row["t90_s"] is not None else np.nan for row in rows[1:]]
        screen.barh(positions + 0.15, response_change, height=0.28, color=green, label="t90")
    screen.set_yticks(positions, [row["case"] for row in rows[1:]])
    screen.set(title="Effect of doubling one parameter", xlabel="Change from baseline (%)", ylim=(len(positions) - 0.5, -0.6))
    screen.axvline(0, color="#737e89", lw=1)
    handles, labels = screen.get_legend_handles_labels()
    if handles:
        screen.legend(handles, labels, loc="lower right", frameon=False)
    else:
        screen.text(0.5, 0.5, "No faradaic response", ha="center", transform=screen.transAxes)

    for axis in axes.ravel():
        axis.set_axisbelow(True)
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="x" if axis is screen else "y", color="#e1e7eb")
        if axis is not screen:
            axis.set_xlim(0, minutes[-1])
    figure.suptitle(f"From interstitial fluid to levodopa sensor current\n"
                    f"Localized needle model · {inlet_uM:g} µM remote dermis · illustrative inputs", fontsize=17)
    figure.savefig(output / "delivery_signal.png", dpi=175)
    plt.close(figure)


def _run(config_path: Path, output: Path, kinetics: str | None) -> None:
    geometry, parameters, run = _read_inputs(config_path, kinetics)
    mesh = build_mesh(**geometry)
    result, baseline = _response(mesh, parameters, run)
    series = _series(mesh, parameters, result)
    balances = _verify_balances(series)
    prehydrated_result, prehydrated = _response(mesh, parameters, run, prehydrated=True)
    _verify_balances(_series(mesh, parameters, prehydrated_result))
    series["prehydrated_current_magnitude_nA"] = prehydrated_result.current_a * 1e9
    rows = [{"case": "Baseline", "parameter_multiplier": 1, **baseline}]
    for label, changed in _screen_cases(parameters):
        print(f"Testing 2× {label}", flush=True)
        changed_result, metrics = _response(mesh, changed, run)
        _verify_balances(_series(mesh, changed, changed_result))
        rows.append({"case": label, "parameter_multiplier": 2, **metrics})

    with (output / "time_series.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(series)
        writer.writerows(zip(*series.values(), strict=True))
    with (output / "sensitivity.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    metadata = {
        "geometry": geometry,
        "wetted_area_mm2": float(mesh.wetted_area_m2 * 1e6),
        "electrode_area_mm2": float(mesh.electrode_area_m2 * 1e6),
        "finite_volume_cells": int(len(mesh.volume_m3)),
        "transport_regions": ["dermis", "needle", "backing"],
        "transport_parameters": asdict(parameters),
        "run_parameters": run,
        "baseline": baseline,
        "prehydrated_control": prehydrated,
        "mass_balance": balances,
        "notes": {
            "geometry_source": "Needle dimensions are inferred from the mold master for the default example.",
            "response": "t90 is the first crossing of 90% of the independently solved fully wetted steady current.",
            "prehydrated_control": "Needle and backing start fully wetted and free of levodopa.",
            "sensitivity": "Steady current slope from a centered ±5% inlet concentration perturbation.",
            "current_sign": "Faradaic current magnitude. Instrument sign depends on the selected electrode reaction.",
        },
    }
    (output / "run.json").write_text(json.dumps(metadata, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    _save_plots(output, series, rows, run["inlet_levodopa_uM"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=PROJECT_DIR / "delivery_config.json")
    parser.add_argument("--output", type=Path, default=PROJECT_DIR / "results_delivery", help="new results directory")
    parser.add_argument("--kinetics", choices=("linear", "enzyme"), help="override the configured surface reaction")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error(f"output already exists. Choose a new --output directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".delivery-") as scratch:
        working_output = Path(scratch) / "run"
        working_output.mkdir()
        _run(args.config.resolve(), working_output, args.kinetics)
        working_output.rename(output)
    print(f"Delivery and sensor results: {output}")


if __name__ == "__main__":
    main()
