"""Compare gel path lengths and material transport inputs for a fabricated patch."""

import argparse
import csv
import json
from dataclasses import asdict
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from delivery_solver import FARADAY_C_MOL
from formulation_plot import save_formulation_summary
from formulation_strength import buckling_screen
from formulation_transport import simulate_formulation_transport, steady_electrode_flux_mol_m2_s


HERE = Path(__file__).resolve().parent
DEFAULT_OUTPUT = HERE.parent / "results" / "fabrication_diffusion"


def _selection(config):
    reference = config["baseline"]
    baseline = (reference["needle_design"], reference["backing_thickness_um"],
                reference["material"], reference["wetting_delay_min"])
    seen = set()
    for needle, backing, material in product(
        config["needle_designs"], config["backing_thicknesses_um"], config["materials"]
    ):
        delays = ([material["wetting_delay_min"]] if "wetting_delay_min" in material
                  else config["wetting_delays_min"])
        for delay in delays:
            key = (needle["name"], backing, material["name"], delay)
            if key in seen:
                raise ValueError(f"Duplicate case in input settings: {key}")
            seen.add(key)
            yield needle, backing, material, delay, key == baseline
    if baseline not in seen:
        raise ValueError("The baseline selection must match one of the configured cases.")


def _source(config):
    profile = np.asarray(config["source_profile_min_uM"], dtype=float)
    if profile.ndim != 2 or profile.shape[1] != 2 or len(profile) < 3 or not np.isfinite(profile).all():
        raise ValueError("Provide at least three finite [time_min, levodopa_uM] inlet points.")
    time_min, inlet_uM = profile.T
    if (time_min[0] != 0 or np.any(np.diff(time_min) <= 0)
            or np.any(inlet_uM < 0) or inlet_uM[0] != 0 or inlet_uM[-1] != 0):
        raise ValueError("Use increasing times from zero and a nonnegative pulse starting and ending at zero.")
    peak = int(np.argmax(inlet_uM))
    if (inlet_uM[peak] == 0 or np.any(np.diff(inlet_uM[:peak + 1]) < 0)
            or np.any(np.diff(inlet_uM[peak:]) > 0)):
        raise ValueError("Use a single rising and falling levodopa pulse.")
    back_to_zero = peak + int(np.flatnonzero(inlet_uM[peak:] == 0)[0])
    return {
        "source_time_s": time_min * 60,
        "source_concentration_mol_m3": inlet_uM * 1e-3,
        "duration_s": float(time_min[-1] * 60),
    }, float(time_min[peak] * 60), float(time_min[back_to_zero] * 60)


def _mass_residual(response):
    error = float(np.max(np.abs(response.mass_balance_error_mol_m2)))
    transferred = float(max(np.max(np.abs(response.net_inlet_mol_m2)), response.electrode_uptake_mol_m2[-1]))
    relative = error / transferred if transferred > 0 else error
    if not np.isfinite(relative) or relative > 1e-7:
        raise RuntimeError("The gel levodopa inventory failed the mass-balance check.")
    return relative


def _tail_after_return(times, signal, source_return_s, threshold):
    if np.interp(source_return_s, times, signal) <= threshold and not np.any(
        (times > source_return_s) & (signal > threshold)
    ):
        return 0.0
    last_above = int(np.flatnonzero(signal > threshold)[-1])
    if last_above == len(times) - 1:
        return None
    low, high = times[last_above:last_above + 2]
    above, below = signal[last_above:last_above + 2]
    crossing = low + (high - low) * (above - threshold) / (above - below)
    return float(max(0.0, crossing - source_return_s))


def _metrics(response, reference_peak_a, source_peak_s, source_return_s):
    times, current = response.time_s, response.current_a
    peak_index = int(np.argmax(current))
    peak = float(current[peak_index])
    summary = {
        "peak_current_nA": peak * 1e9,
        "peak_time_s": None,
        "peak_lag_s": None,
        "peak_to_steady_input_peak_fraction": None,
        "current_at_source_return_nA": float(np.interp(source_return_s, times, current)) * 1e9,
        "current_at_source_return_fraction_of_peak": None,
        "recovery_s": None,
        "max_relative_mass_balance_error": _mass_residual(response),
    }
    if peak > 0:
        summary.update({
            "peak_time_s": float(times[peak_index]),
            "peak_lag_s": float(times[peak_index] - source_peak_s),
            "peak_to_steady_input_peak_fraction": peak / reference_peak_a,
            "current_at_source_return_fraction_of_peak": float(np.interp(source_return_s, times, current)) / peak,
            "recovery_s": _tail_after_return(times, current, source_return_s, 0.1 * peak),
        })
    return summary


def _write_csv(path, records):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def _strength_cases(config):
    strength = config["buckling"]
    measured_materials = [(m["name"], m["elastic_modulus_mpa"], m["properties_source"])
                          for m in config["materials"] if "elastic_modulus_mpa" in m]
    moduli = measured_materials + [("Elastic modulus sensitivity", e, "illustrative")
                                   for e in strength["elastic_moduli_mpa"]]
    if not moduli:
        raise ValueError("Provide at least one material or sensitivity modulus for the buckling screen.")
    rows = []
    for needle, (material, modulus, evidence) in product(config["needle_designs"], moduli):
        load = needle.get("insertion_force_mn", strength["insertion_force_mn"])
        result = buckling_screen(
            needle_length_um=needle["length_um"], base_diameter_um=needle["base_diameter_um"],
            tip_diameter_um=needle["tip_diameter_um"], elastic_modulus_mpa=modulus,
            effective_length_factor=strength["effective_length_factor"], insertion_force_mn=load,
        )
        rows.append({
            "needle_design": needle["name"],
            "needle_length_um": needle["length_um"],
            "base_diameter_um": needle["base_diameter_um"],
            "tip_diameter_um": needle["tip_diameter_um"],
            "tip_diameter_source": needle.get("tip_diameter_source", "user-supplied"),
            "material": material,
            "elastic_modulus_mpa": modulus,
            "modulus_source": evidence,
            "effective_length_factor": strength["effective_length_factor"],
            **asdict(result),
        })
    return rows


def _verify(baseline, run, solver_options, reference_peak, source_peak, source_return):
    initial = baseline["metrics"]
    refinement = simulate_formulation_transport(
        **solver_options, **(run | {"cells": 2 * run["cells"], "step_s": run["step_s"] / 2}),
    )
    refined = _metrics(refinement, reference_peak, source_peak, source_return)
    steady_time_s = 12 * solver_options["path_length_m"]**2 / (np.pi**2 * solver_options["diffusivity_m2_s"])
    concentration = max(solver_options["source_concentration_mol_m3"])
    steady = simulate_formulation_transport(**(solver_options | {
        "source_time_s": np.array([0.0, steady_time_s]),
        "source_concentration_mol_m3": np.full(2, concentration),
        "duration_s": steady_time_s,
        "wetting_delay_s": 0.0,
    }), **(run | {"step_s": steady_time_s / 600, "sample_s": steady_time_s}))
    error = abs(float(steady.current_a[-1]) / reference_peak - 1)
    if error > 1e-3:
        raise RuntimeError("The constant-inlet check did not converge to the analytical steady flux.")

    def difference(key):
        return None if refined[key] is None or initial[key] is None else refined[key] - initial[key]

    return {
        "refined_cells": 2 * run["cells"],
        "refined_time_step_s": run["step_s"] / 2,
        "peak_lag_change_s": difference("peak_lag_s"),
        "recovery_change_s": difference("recovery_s"),
        "peak_current_relative_change": (
            difference("peak_current_nA") / initial["peak_current_nA"] if initial["peak_current_nA"] > 0 else None
        ),
        "steady_flux_relative_error_vs_analytic": error,
        "constant_inlet_max_relative_mass_balance_error": _mass_residual(steady),
    }


def _run(config, output):
    source, source_peak, source_return = _source(config)
    electrode = config["electrode"]
    area = electrode["active_area_mm2"] * 1e-6
    electrode_options = {
        "active_area_m2": area,
        "electrons": electrode["electrons"],
        "faradaic_efficiency": electrode["faradaic_efficiency"],
    }
    if area <= 0 or not 0 < electrode_options["faradaic_efficiency"] <= 1:
        raise ValueError("Use a positive active area and Faradaic efficiency in (0, 1].")
    run = config["run"]
    case_inputs = list(_selection(config))
    print(f"Solving {len(case_inputs)} path length, diffusivity, and uptake-delay cases", flush=True)
    rows, curves = [], []
    with (output / "time_series.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["case_id", "time_s", "skin_levodopa_uM", "electrode_flux_mol_m2_s",
                         "ideal_sink_current_nA", "gel_inventory_mol_m2",
                         "net_inlet_mol_m2", "electrode_uptake_mol_m2"])
        for index, (needle, backing, material, delay, is_baseline) in enumerate(case_inputs, start=1):
            length_um = needle["length_um"] + backing
            diffusivity = material["diffusivity_m2_s"]
            case_id = f"C{index:03}"
            options = source | electrode_options | {
                "path_length_m": length_um * 1e-6,
                "diffusivity_m2_s": diffusivity,
                "wetting_delay_s": delay * 60,
            }
            response = simulate_formulation_transport(**options, **run)
            reference_peak = (steady_electrode_flux_mol_m2_s(
                options["path_length_m"], diffusivity, max(source["source_concentration_mol_m3"]),
            ) * area * electrode["electrons"] * FARADAY_C_MOL * electrode["faradaic_efficiency"])
            metrics = _metrics(response, reference_peak, source_peak, source_return)
            row = {
                "case_id": case_id,
                "needle_design": needle["name"],
                "needle_length_um": needle["length_um"],
                "backing_thickness_um": backing,
                "length_um": length_um,
                "material": material["name"],
                "properties_source": material["properties_source"],
                "diffusivity_m2_s": diffusivity,
                "wetting_delay_s": delay * 60,
                "reference_steady_current_nA": reference_peak * 1e9,
                **metrics,
            }
            writer.writerows(zip(
                [case_id] * len(response.time_s), response.time_s, response.skin_concentration_mol_m3 * 1e3,
                response.electrode_flux_mol_m2_s, response.current_a * 1e9, response.gel_inventory_mol_m2,
                response.net_inlet_mol_m2, response.electrode_uptake_mol_m2, strict=True,
            ))
            rows.append(row)
            curves.append(row | {"current_a": response.current_a})
            if is_baseline:
                baseline = {"metrics": row, "response": response, "options": options, "reference_peak": reference_peak}

    _write_csv(output / "cases.csv", rows)
    _write_csv(output / "buckling_screen.csv", _strength_cases(config))
    print("Checking the baseline against a refined solve and the analytical steady flux", flush=True)
    verification = _verify(baseline, run, baseline["options"], baseline["reference_peak"], source_peak, source_return)
    reference = baseline["metrics"]
    record = {
        "case_count": len(rows),
        "inputs": config,
        "baseline": reference,
        "input_peak_time_s": source_peak,
        "input_return_time_s": source_return,
        "verification": verification | {
            "worst_relative_mass_balance_error": max(row["max_relative_mass_balance_error"] for row in rows),
        },
        "assumptions": {
            "transport": "One uniform gel path of needle length plus backing thickness. One effective levodopa diffusivity per material. Lateral uptake paths and explicit time-dependent skin properties are omitted.",
            "wetting": "The gel is initially analyte-free. Transport begins at the operational wetting delay while the inlet continues on its original timeline. Use matched uptake measurements to parameterize this approximation.",
            "electrode": "The electrode is an ideal zero-concentration sink. Current magnitude converts arriving molar flux using the specified area, electron count, and Faradaic efficiency. It is a transport-limited signal.",
            "peak_lag": "The recorded time of the electrode-current maximum minus the time of the first inlet maximum.",
            "peak_ratio": "Transient peak current relative to the analytical steady current that would occur if the peak concentration were held indefinitely in the same case.",
            "recovery": "Elapsed time after the inlet returns to zero until current has dropped to 10% of its own peak and stays below that threshold. Blank means no positive signal or the run ended before recovery.",
            "buckling": "A separate ideal Euler screen uses the fixed-free solution for a solid circular linear taper at K=2, with section bounds shown for reference. Interpretation requires the as-cast dimensions and measured material modulus and insertion force.",
        },
    }
    (output / "run.json").write_text(json.dumps(record, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    logged = baseline["response"]
    save_formulation_summary(
        output / "summary.png", logged.time_s, logged.skin_concentration_mol_m3 * 1e3, curves,
        representative_length_um=reference["length_um"], representative_delay_s=reference["wetting_delay_s"],
        inlet_return_s=source_return,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=HERE / "formulation_config.json")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error(f"Output already exists. Choose a new directory: {output}")
    config = json.loads(args.config.read_text(encoding="utf-8"))
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".formulation-", dir=output.parent) as staging:
        stage = Path(staging) / "run"
        stage.mkdir()
        _run(config, stage)
        stage.rename(output)
    print(f"Completed formulation simulation in {output}", flush=True)


if __name__ == "__main__":
    main()
