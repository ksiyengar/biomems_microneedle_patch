"""Check the archived study using only the Python standard library. Writes no files."""
from pathlib import Path
import csv
import json
import re
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "Model"
RESULTS = MODEL / "results"


def rows(filename):
    with filename.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def matches(table, **settings):
    return [row for row in table if all(
        float(row[k]) == value if isinstance(value, (int, float)) else row[k] == value
        for k, value in settings.items()
    )]


def one(table, **settings):
    found = matches(table, **settings)
    check(len(found) == 1, f"Expected one record for {settings}, found {len(found)}")
    return found[0]


def compare(label, actual, expected):
    check(round(actual, 2) == expected, f"{label} was {actual}, expected {expected} after rounding")
    print(f"  {label} = {actual:.2f}")


def main():
    sweep = rows(MODEL / "mechanics/sweep.csv")
    check(len(sweep) == 6480, "Incomplete mechanical sweep")
    window = rows(RESULTS / "window/screen.csv")
    screen = matches(window, grid=1, peak_uM=10, wetted_um=350, back_um=100, tip_d_um=10)
    check(len(screen) == 16, "Incomplete 16-case design window")
    passed = sum(float(r["added_min"]) <= 5 and float(r["recovery_after_155_min"]) <= 10
                 for r in screen)
    check(passed == 5, "Unexpected count of designs meeting both timing targets")
    print("6,480 mechanical cases and 16 timing comparisons. Five meet both timing targets.")
    candidate = rows(RESULTS / "candidate/pulses.csv")
    for name, height, tip, table, factor, start, expected in (
        ("Baseline", 600, 10, window, 1, "startup/cases.csv", (0.41, 11.78, 12.26, 5.33, 12.83)),
        ("Candidate", 500, 20, candidate, 2, "candidate/startup.csv", (2.24, 8.65, 6.22, 3.67, 9.81)),
    ):
        print(name)
        force = one(sweep, height_um=height, base_diameter_um=400, tip_diameter_um=tip,
                    pitch_um=700, dry_E_GPa=1, mean_force_mN=50, peak_to_mean=1)
        dry = one(rows(RESULTS / start), height_um=height, backing_um=100, start="dry", dt_s=5)
        wet = matches(table, height_um=height, tip_d_um=tip, grid=1, peak_uM=10, wetted_um=350)
        planar = one(wet, back_um=100, factor=factor)
        direct = one(wet, back_um=0)
        compare("M1 buckling margin", float(force["ideal_Pcr_mN"]) / float(force["peak_force_mN"]), expected[0])
        compare("M2 half water (min)", float(dry["water_t50_min"]), expected[1])
        compare("M2–M4 half current (min)", float(dry["current_t50_min"]), expected[2])
        compare("M3–M4 added lag (min)", float(planar["lag1_min"]) - float(direct["lag1_min"]), expected[3])
        compare("M3–M4 recovery (min)", float(planar["recovery_after_155_min"]), expected[4])
        fraction = 100 * float(planar["peak1_nA"]) / float(direct["peak1_nA"])
        check(round(fraction, 1) == (22.3 if height == 600 else 38.0), "Peak fraction changed")
        print(f"  Peak current retained = {fraction:.1f}%")

    slow = one(rows(RESULTS / "candidate/robustness.csv"), change="D minus 10%", backing=100)
    compare("Recovery with 10% lower diffusivity (min)", float(slow["recovery_after_155_min"]), 10.02)
    checks = json.loads((RESULTS / "transient_enzyme/verification/summary.json").read_text())
    check(checks["blank_passed"] and checks["fixed_surface_tests"] == 36, "Binding checks incomplete")
    for pvd in RESULTS.rglob("*.pvd"):
        frames = ElementTree.parse(pvd).findall(".//DataSet")
        check(frames and all((pvd.parent / f.attrib["file"]).is_file() for f in frames),
              f"Missing frame for {pvd}")
    with ZipFile(ROOT / "docs/BioMEMS - Patch Models and Results.pptx") as z:
        count = sum(bool(re.fullmatch(r"ppt/slides/slide\d+\.xml", n)) for n in z.namelist())
        check(count == 33, "Expected 33 slides")
    print("Archived values, referenced visualization frames and presentation count passed.")


if __name__ == "__main__":
    main()
