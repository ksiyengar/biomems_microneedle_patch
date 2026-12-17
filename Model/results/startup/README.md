# Initial hydration and current in the proposed 37-needle array

Run `python -B startup.py` from `Model/simulation_code` using the project Python environment. The script reads the local STEP master for placement, rescales its pitch to 700 µm and replaces post dimensions with the proposed 400 µm base, 10 µm flat tip and 500 or 600 µm height. All cases share a 350 µm wetted length and a planar electrode with 5.2967 mm² effective active area spread over 43.56 mm². The direct-coated wetted area of the 600 µm reference defines this common active area.

The initially wet dermis contains 10 µM levodopa. Its remote boundary, 300 µm below the tips, stays at 10 µM and full hydration. Both dry and prehydrated gels start free of levodopa. A four-hour simulation uses a fixed geometry and a quasi-steady enzyme boundary. The separate repeated-pulse study uses a changing dermal concentration and can store substrate on enzyme sites.

## Transport model

The order for all triples is dermis, needle, backing. The water fraction at saturation is φ = (0.7, 0.8, 0.8). Relative hydration u obeys ∂(φu)/∂t = ∇·(φD_w∇u) with D_w = (0.872, 2.3, 0.8) × 10⁻⁹ m²/s. The water interface adds no resistance. Analyte storage uses v = max(u, 0.02) to avoid zero capacity. With partition coefficients K = (1, 0.8, 0.8) and activity a, dissolved concentration is Ka. The storage density is φvKa and flux is −φKDv³∇a with D = (3, 3, 2) × 10⁻¹⁰ m²/s. The dermis–gel transfer coefficient is 2 µm/s. Enzyme consumption per active area is J = Jmax cₛ/(KM + cₛ), with Jmax = 4 × 10⁻⁷ mol/m²/s and KM = 20 µM. Ideal current magnitude is 2F times the integrated turnover. The input values are assumptions for sensitivity analysis.

## How to read the output

- `cases.csv` gives times to 50% and 90% of either whole-gel water capacity or independently solved steady current. The times are first upward crossings, linearly interpolated from 10 s samples. Water capacity is the volume integral of φ over needle and backing. For prehydrated controls the water thresholds are already met at time zero.
- `traces.csv` gives water uptake, regional hydration, current and mean electrode surface concentration. Current is in nA. The 10 min water volume includes initially retained water in prehydrated controls.
- `refinement.csv` compares 2.5 s to 5 s backward Euler steps on the same mesh. Deltas are the refined value minus the primary value. Water error uses the full-domain saturation capacity. Analyte error uses initial mass plus peak cumulative net supply.
- The 15 min cutoff is a proposed engineering screen. Hydration time, startup current time and tracking delay for an already-wet patch measure different processes. No recipe-specific uptake or electrode calibration is implied.

## Principal results

| Needle / backing (µm) | Water at 10 min | Water t50 / t90 (min) | Dry current t50 / t90 (min) | Prehydrated current t50 / t90 (min) |
|---|---|---|---|---|
| 600 / 100 | 46.0% (1.95 µL) | 11.78 / 69.49 | 12.26 / 48.29 | 2.38 / 4.56 |
| 600 / 200 | 30.5% (2.36 µL) | 22.50 / 102.83 | 24.75 / 93.38 | 3.88 / 7.96 |
| 500 / 100 | 52.8% (2.17 µL) | 8.86 / 60.79 | 8.40 / 34.31 | 1.73 / 3.33 |

Both 100 µm backings reached the two 50% targets within 15 min. The 200 µm backing stored more water at 10 min but filled more slowly as a fraction of capacity. Its current also rose more slowly. Shortening the needles at a fixed 350 µm wetted length increased contact area from 5.30 to 6.40 mm². The comparison therefore captures both path length and exposed area. All current results above use the baseline transport coefficients.

The prehydrated current can temporarily exceed its steady value as the initially equilibrated dermis locally depletes. Each reported threshold refers to the first crossing. Model outputs are predictions for the stated assumptions and do not demonstrate a clinical response time.

Halving the step from 5 to 2.5 s changed the interpolated threshold times by at most 3.80 s across the six matched pairs. No 15 min classification changed. The largest relative water and analyte balance errors were 6.49 × 10⁻¹² and 1.47 × 10⁻⁹ or less, respectively.
