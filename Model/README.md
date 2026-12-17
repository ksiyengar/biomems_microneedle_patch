# Levodopa microneedle model

The paper and talk compare a 37-needle hydrogel patch to a mathematical direct-coating control. Start with the [candidate stress tests](results/candidate/robustness.csv) and [baseline array](results/transient_enzyme/array/cases.csv). The main tables use current magnitudes. All files in the results folder contain simulated or analytical values.

## Finding the results

| Question | Data and method |
|---|---|
| Does the geometry tolerate a specified load? | [Mechanical screening](mechanics/README.md) covers 6,480 combinations and a separate integration check. The assumed 1 GPa and 50 mN are scenarios. |
| What happens at insertion? | [Startup](results/startup/README.md) uses dry or prehydrated gel and an initially equilibrated dermis. [Candidate startup](results/candidate/startup.csv) uses a 20 µm tip diameter and twice the gel diffusivities of the reference design. |
| What changes after hydration? | [Transport and transient binding](results/transient_enzyme/README.md) covers 24 nominal pulse protocols, analytical limits and a separate illustrative slab. The older slab delay is never added to the array lag. |
| Which geometry meets both timing goals? | [Window screen](results/window/screen.csv) includes paired direct controls. For the 16-case comparison select grid 1, peak 10 µM, wetted length 350 µm, backing 100 µm and tip diameter 10 µm. Cross four heights with four diffusivity multipliers. |
| How does the wider tip behave? | [Pulses](results/candidate/pulses.csv) and [traces](results/candidate/signals.csv) use height 500 µm, base diameter 400 µm, tip diameter 20 µm and a 100 µm backing. The nominal drug diffusivities in dermis, needles and backing are (3, 6, 4) × 10⁻¹⁰ m²/s. |
| What if the concentration drops? | [Stress tests](results/candidate/robustness.csv) and [time series](results/candidate/robustness_traces.csv) include a 10 µM pulse followed by 2 µM. The second input starts at minute 80. |
| How accurate is the solver? | [Enzyme and slab comparisons](results/transient_enzyme/verification/summary.json), [startup refinement](results/startup/refinement.csv) and grid 2 in [candidate pulses](results/candidate/pulses.csv). |

The original [STEP master](simulation_references/pdms_master_mold.step) describes tooling. The scripts explicitly rescale the 37 centers to a 700 µm pitch and override post dimensions. Default dimensions in the legacy JSON describe the tool. The primary pulse grids use 5 s steps. Grid 2 doubles axial resolution and halves the time step. The lateral tile grid stays unchanged. The traces are subsampled for plotting, so tabulated peaks can differ slightly from plotted points.

A backing thickness of zero denotes direct sensing on the wetted shaft and tip. The direct control has no gel transport. Peak lag is the interval between the first input maximum and the current maximum. Added lag subtracts the matched direct lag. Residual current is current at 80 minutes divided by the first peak. Recovery is the time after 155 minutes until the current stays below 10% of the second peak. The pass flag considers only the two pulse timing goals. Assess strength, uptake, signal and noise separately.

## Reproduction

The scripts use Python 3.13 and the versions in [requirements.txt](requirements.txt). Run the following from the Model folder to set up an isolated environment. Use a copy of the model if you want to retain the original CSVs unchanged during a rerun.

    python3.13 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python mechanics/mechanics.py
    .venv/bin/python simulation_code/simulate_transient_enzyme.py
    .venv/bin/python simulation_code/verify_transient_enzyme.py
    .venv/bin/python simulation_code/simulate_array_enzyme.py
    .venv/bin/python simulation_code/verify_array_enzyme.py
    .venv/bin/python simulation_code/summarize_enzyme.py
    .venv/bin/python simulation_code/startup.py
    .venv/bin/python simulation_code/window.py
    .venv/bin/python simulation_code/candidate.py
    .venv/bin/python simulation_code/robustness.py

The archived quasi-steady reference in results/array_pulses/location_cases.csv supplies an additional regression check. The optional scripts screen_gel_diffusivity.py and screen_thin_backing.py cover the original 600 µm geometry in further detail. They do not generate the 16-case comparison.

## Interpreting a recipe

The [fabrication plan](fabrication_plan.csv) lists conditions to test. No formulation has an assigned diffusion coefficient, partition factor, dry modulus or insertion force. For each independent batch measure failure and insertion forces, wetted length, swelling and mass loss, and permeation through films of known hydrated thickness. Fit the enzyme separately. Use the measured values in the transport model before making a formulation claim. The rate constants in the simulations represent a hypothetical one-pass enzyme response. The code omits sensor noise, physiological blood transport, oxygen depletion and product recycling.
