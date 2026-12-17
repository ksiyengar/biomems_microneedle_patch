"""Run a targeted robustness check of the 1D fabrication simulation."""

import argparse
import csv
import json
from dataclasses import asdict, dataclass, replace
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from delivery_solver import FARADAY_C_MOL
from formulation_edge_plot import save_edge_plot
from formulation_transport import simulate_formulation_transport, steady_electrode_flux_mol_m2_s
from simulate_formulation import DEFAULT_OUTPUT, _metrics, _write_csv


@dataclass(frozen=True)
class Case:
    name: str
    needle_um: float
    backing_um: float
    diffusivity_m2_s: float
    wetting_min: float
    inlet_min_uM: tuple[tuple[float, float], ...]
    electrode_biot: float | None = None
    second_pulse_min: float | None = None

    @property
    def length_um(self):
        return self.needle_um + self.backing_um


def _cases(reference):
    short = ((0, 0), (10, 10), (25, 0))
    long = ((0, 0), (60, 10), (150, 0))
    return {
        "Fabrication dimensions": [
            replace(
                reference, name=f"Needle {needle:+g} µm, backing {backing:+g} µm",
                needle_um=reference.needle_um + needle, backing_um=reference.backing_um + backing,
            )
            for needle, backing in product((-50, 50), (-25, 25))
        ],
        "Diffusivity extremes": [
            replace(
                reference, name=f"{length:g} µm, D={diffusivity:.0e}",
                backing_um=reference.backing_um, needle_um=length - reference.backing_um,
                diffusivity_m2_s=diffusivity,
            )
            for length, diffusivity in product((700, 1300), (3e-11, 1e-9))
        ],
        "Wetting and inlet timing": [
            replace(reference, name=f"{label} pulse, {wet} min wetting", inlet_min_uM=pulse, wetting_min=wet)
            for (label, pulse), wet in product((("Short", short), ("Broad", long)), (0, 30))
        ],
        "Electrode reaction rate": [
            replace(reference, name=f"Electrode Bi={bi:g}", electrode_biot=bi) for bi in (0.1, 0.3, 1, 10)
        ],
        "Controls and repeated exposure": [
            replace(reference, name="Zero donor", inlet_min_uM=((0, 0),)),
            replace(reference, name="One-tenth amplitude",
                    inlet_min_uM=tuple((time, concentration / 10) for time, concentration in reference.inlet_min_uM)),
            replace(reference, name="Same total path, different layer lengths",
                    needle_um=reference.needle_um + 100, backing_um=reference.backing_um - 100),
            replace(reference, name="Two short pulses with a five-minute gap", wetting_min=0,
                    inlet_min_uM=short + ((30, 0), (40, 10), (55, 0)), second_pulse_min=30),
        ],
    }


def _solve(case, run, electrode):
    source_time, inlet_uM = np.array(case.inlet_min_uM).T
    length = case.length_um * 1e-6
    biot = case.electrode_biot
    rate = None if biot is None else biot * case.diffusivity_m2_s / length
    response = simulate_formulation_transport(
        path_length_m=length, diffusivity_m2_s=case.diffusivity_m2_s, wetting_delay_s=case.wetting_min * 60,
        source_time_s=source_time * 60, source_concentration_mol_m3=inlet_uM * 1e-3,
        electrode_rate_m_s=rate, **electrode, **run,
    )
    source_peak = int(np.argmax(inlet_uM))
    donor_return = 0.0 if not inlet_uM[source_peak] else float(
        source_time[np.flatnonzero(inlet_uM > 0)[-1] + 1] * 60,
    )
    steady = steady_electrode_flux_mol_m2_s(length, case.diffusivity_m2_s, max(inlet_uM) * 1e-3, rate)
    ideal_steady = steady_electrode_flux_mol_m2_s(length, case.diffusivity_m2_s, max(inlet_uM) * 1e-3)
    steady_peak_current = steady * electrode["active_area_m2"] * electrode["electrons"] * FARADAY_C_MOL * (
        electrode["faradaic_efficiency"]
    )
    metrics = _metrics(response, steady_peak_current, float(source_time[source_peak] * 60), donor_return)
    metrics.update({
        "inlet_peak_uM": float(inlet_uM[source_peak]),
        "inlet_peak_s": float(source_time[source_peak] * 60) if inlet_uM[source_peak] > 0 else None,
        "inlet_final_return_s": donor_return if inlet_uM[source_peak] > 0 else None,
        "electrode_rate_m_s": rate,
        "steady_flux_fraction_of_ideal": steady / ideal_steady if ideal_steady else None,
        "second_peak_lag_s": None,
        "inter_pulse_current_fraction_of_first_peak": None,
    })
    if case.second_pulse_min is not None:
        split = case.second_pulse_min * 60
        before = response.time_s < split
        first = int(np.argmax(response.current_a[before]))
        second = int(before.sum()) + int(np.argmax(response.current_a[~before]))
        first_peak = float(response.current_a[first])
        second_input_peak_s = (case.second_pulse_min + 10) * 60
        metrics["peak_lag_s"] = float(response.time_s[first] - source_time[source_peak] * 60)
        metrics["second_peak_lag_s"] = float(response.time_s[second] - second_input_peak_s)
        metrics["inter_pulse_current_fraction_of_first_peak"] = (
            float(np.interp(split, response.time_s, response.current_a)) / first_peak
        )
    return response, metrics


def _traces(case, response):
    return {
        "name": case.name, "time_s": response.time_s,
        "inlet_uM": response.skin_concentration_mol_m3 * 1e3,
        "current_nA": response.current_a * 1e9,
    }


def _controls(reference, sampled):
    ref = reference["current_nA"]
    base_scale = float(ref.max())
    shortened = sampled["E09"]["current_nA"]
    times = reference["time_s"]
    repeat = sampled["E20"]["current_nA"]
    additive = shortened + np.interp(times - 30 * 60, times, shortened, left=0)
    errors = {
        "max_zero_donor_current_nA": float(sampled["E17"]["current_nA"].max()),
        "max_entire_pulse_missed_current_nA": float(sampled["E10"]["current_nA"].max()),
        "tenth_amplitude_relative_trace_error": float(np.max(np.abs(sampled["E18"]["current_nA"] - 0.1 * ref))
                                                       / base_scale),
        "equal_total_path_relative_trace_error": float(np.max(np.abs(sampled["E19"]["current_nA"] - ref))
                                                        / base_scale),
        "pulse_superposition_relative_trace_error": float(np.max(np.abs(repeat - additive)) / repeat.max()),
    }
    if max(errors.values()) > 1e-9:
        raise RuntimeError("One of the independent edge-case controls failed.")
    return errors


def _refinement(case_ids, all_cases, run, electrode):
    report = {}
    refined = run | {"cells": 2 * run["cells"], "step_s": run["step_s"] / 2}
    for case_id in case_ids:
        case, original = all_cases[case_id]
        _, fresh = _solve(case, refined, electrode)
        report[case_id] = {
            "peak_lag_change_s": fresh["peak_lag_s"] - original["peak_lag_s"],
            "recovery_change_s": None if fresh["recovery_s"] is None or original["recovery_s"] is None
            else fresh["recovery_s"] - original["recovery_s"],
            "peak_current_relative_change": fresh["peak_current_nA"] / original["peak_current_nA"] - 1,
        }
    return report


def _run(previous, output):
    baseline = previous["baseline"]
    inputs = previous["inputs"]
    reference_case = Case("Original reference case", baseline["needle_length_um"], baseline["backing_thickness_um"],
                          baseline["diffusivity_m2_s"], baseline["wetting_delay_s"] / 60,
                          tuple(tuple(point) for point in inputs["source_profile_min_uM"]))
    electrode = {
        "active_area_m2": inputs["electrode"]["active_area_mm2"] * 1e-6,
        "electrons": inputs["electrode"]["electrons"],
        "faradaic_efficiency": inputs["electrode"]["faradaic_efficiency"],
    }
    run = inputs["run"] | {"duration_s": 12 * 3600}
    original, reference_metrics = _solve(reference_case, run, electrode)
    if not np.isclose(reference_metrics["peak_current_nA"], baseline["peak_current_nA"], rtol=1e-10, atol=1e-12):
        raise RuntimeError("The extended reference must reproduce the archived peak current.")
    reference = _traces(reference_case, original)
    cases = _cases(reference_case)
    rows, sampled, all_cases = [], {}, {}
    print("Running 20 fabrication edge cases", flush=True)
    with (output / "edge_time_series.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["case_id", "time_s", "inlet_levodopa_uM", "electrode_current_nA"])
        for group, group_cases in cases.items():
            for case in group_cases:
                identifier = f"E{len(rows) + 1:02d}"
                response, metrics = _solve(case, run, electrode)
                row = {
                    "case_id": identifier, "group": group, "name": case.name,
                    "needle_length_um": case.needle_um, "backing_thickness_um": case.backing_um,
                    "total_path_um": case.length_um, "diffusivity_m2_s": case.diffusivity_m2_s,
                    "wetting_delay_min": case.wetting_min, "electrode_biot": case.electrode_biot,
                    "peak_current_fraction_of_reference": metrics["peak_current_nA"] / reference_metrics["peak_current_nA"],
                    **metrics,
                }
                rows.append(row)
                sampled[identifier] = _traces(case, response)
                all_cases[identifier] = case, metrics
                trace = sampled[identifier]
                writer.writerows(zip(
                    [identifier] * len(response.time_s), response.time_s, trace["inlet_uM"],
                    trace["current_nA"], strict=True,
                ))

    checks = _controls(reference, sampled)
    refinement = _refinement(("E06", "E07"), all_cases, run, electrode)
    report = {
        "edge_case_count": len(rows),
        "baseline_case_count": previous["case_count"],
        "run_settings": run,
        "electrode_settings": electrode,
        "reference": asdict(reference_case) | reference_metrics,
        "case_inputs": {identifier: asdict(case) for identifier, (case, _) in all_cases.items()},
        "checks": checks | {
            "fast_and_slow_refinement": refinement,
            "max_relative_mass_balance_error": max(row["max_relative_mass_balance_error"] for row in rows),
        },
        "definitions": {
            "dimensions": "The ±50 µm needle perturbation and ±25 µm backing perturbation are illustrative tolerances.",
            "electrode_biot": "Bi = kL/D compares the finite electrode uptake rate to gel diffusion. These values are illustrative.",
            "peak_lag": "Time from the inlet maximum to the current maximum. The repeated case reports separate peak lags.",
            "recovery": "Time after the last inlet return to zero until current stays at or below 10% of its peak.",
            "no_signal": "Only the peak current and other defined values are reported for no-signal cases.",
        },
    }
    _write_csv(output / "edge_cases.csv", rows)
    (output / "run.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    save_edge_plot(output / "summary.png", reference, sampled)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-run", type=Path, default=DEFAULT_OUTPUT / "run.json")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT / "edge_cases")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error(f"Output already exists. Choose a new directory: {output}")
    previous = json.loads(args.baseline_run.read_text(encoding="utf-8"))
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".edges-", dir=output.parent) as staging:
        stage = Path(staging) / "run"
        stage.mkdir()
        _run(previous, stage)
        stage.rename(output)
    print(f"Completed fabrication edge cases in {output}", flush=True)


if __name__ == "__main__":
    main()
