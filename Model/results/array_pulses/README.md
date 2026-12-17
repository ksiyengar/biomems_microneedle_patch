# Hydrated 37 needle array and sensor placement

This supplement tests whether a hydrated patch can follow changes in levodopa. The input is prescribed in a remote effective dermal reservoir. Output is the magnitude of modeled Faradaic current. These are illustrative finite volume calculations. No physical electrode, patient record or measured formulation supplied these currents.

## Reproduce

Use the dependencies in simulation_code/requirements.txt. With that environment active, run from simulation_code.

```sh
python simulate_array_pulses.py
python compare_sensor_locations.py
python plot_array_pulses.py
```

The scripts use array_config.json, delivery_config.json, the existing array network and the 37-post STEP mold in simulation_references. The separate folder 37_needle_array contains an earlier constant-input study with different initial conditions. The new inputs do not overwrite that study.

## Files

| File | Contents |
|---|---|
| cases.csv and traces.csv | 24 hydrated planar cases with the whole 43.56 mm² underside active. Two geometries, two wetted depths, three backing thicknesses, and two imposed peaks. |
| location_cases.csv and location_traces.csv | 4 idealized directly coated arrays and 12 planar cases with matched active area at a 10 µM input peak. |
| matched_pairs.csv | One row per architecture comparison. Reuse each direct control across three thicknesses. |
| refinement.csv and location_refinement.csv | Six numerical checks. Axial counts double and the time step halves for both geometries at 350 µm wetting and 10 µM, using 200 µm backing where applicable. |
| run.json | Source waveform, physical constants, numerical settings and metric definitions for the full underside. The placement comparison extends the zero-input tail to minute 335. |
| sensor_comparison.png | Two-pulse tracking and absolute current magnitudes for the proposed geometry, 350 µm wetted length and 200 µm backing. |

## Model and assumptions

The hydrated finite-volume network starts with zero analyte in every tissue and gel cell. A 300 µm dermal path extends from the bottom of the tips to the remote source. Donor concentrations rise from zero to the selected peak at 30 min and return to zero at 75 min. A second identical ramp starts at 80 min, peaks at 110 min and ends at 155 min. Five minutes between pulses is a carryover challenge, not a medication schedule.

The STEP master defines the 37 positions, 1000 µm height, 600 µm base, 900 µm pitch and 10 µm flat tip diameter. The proposed design scales the grid to 700 µm pitch and sets 600 µm height, 400 µm base and assumed 10 µm tip diameter. Both keep the same footprint. Wetted length is controlled independently at 210 or 350 µm. No insertion calculation establishes either depth. Changes between arrays reflect multiple geometric variables.

For the direct controls, the same tissue finite volumes face reactive needle shafts and tips. The model removes the hydrogel and skin–gel transfer resistance. For a matched planar electrode, the active area equals the corresponding wetted surface area. We distribute activity uniformly over the backing by multiplying maximum enzyme flux per footprint area by the active fraction. The final backing control volume retains full diffusion area. This represents finely distributed coverage. A compact electrode or additional membrane requires a separate solution. The direct control is a model of the architecture, not a reconstruction of a particular study.

Both use effective single-pass Michaelis–Menten consumption with the same capacity per active area. The current magnitude is two Faraday constants times the summed molar reaction rate. The solver iterates the nonlinear surface law using a fixed tangent matrix, tests its residual, compares selected steps with the existing Newton solver and checks overall mass balance. The time step is 5 s. Saved traces have 10 s spacing, so peaks recalculated from traces can differ by one step. Numerical refinement tests discretization only.

## Reading the metrics

- First and second peak lags are measured from the imposed input peaks. Additional lag subtracts the corresponding direct control. No blood-to-ISF delay is included.
- Peak percentage of steady response divides by the same configuration at a held inlet equal to the pulse maximum. Percentage of direct peak uses the matching directly coated array instead.
- Carryover divides current at minute 80 by the first current peak. Retained gel inventory at minute 80 divides needle and backing content by its maximum before the second pulse. Storage and diffusion can produce a tail without irreversible binding.
- Recovery starts at minute 155 and ends when current stays at or below 10% of the second peak. The 215 min primary horizon and 335 min matched comparison horizon permit different washout times.
- Rate constants, partition, transport and active areas need calibration. The current model omits explicit dopaquinone recycling, oxygen limitations, electrical background and noise, binding, fouling, physiological kinetics and potential dependence. It cannot establish a detection limit, a therapeutic range or a best MeHA to HA recipe.
