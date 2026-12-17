# Hydrogel microneedles for continuous levodopa monitoring

Can a flat electrode behind 37 hydrogel microneedles tell when levodopa levels fall? This BioMEMS design study compares a planar electrode with a sensor coated directly on the needles. It models strength, water uptake, drug transport and enzyme current.

**Dylan Owen-Cessna, Ashley Chen and Kasturirangan Iyengar** · NYU Tandon · BioMEMS and Microfluidics

[Term paper (PDF)](docs/BioMEMS_Levodopa_Proposal.pdf) · [Word manuscript](docs/BioMEMS_Levodopa_Proposal.docx) · [33-slide presentation](docs/BioMEMS%20-%20Patch%20Models%20and%20Results.pptx) · [Talk script](docs/BioMEMS%20Levodopa%20Presentation%20Script.pdf) · [Engineering drawings](Machine_Drawings/BioMEMS_Machine_Drawings.pdf)

## What the simulation predicts

Both gel patches have 37 needles, 400 µm bases, 700 µm pitch and a 100 µm backing. The baseline uses 600 µm needles with 10 µm flat tips. The candidate uses 500 µm needles with 20 µm tips and twice the assumed levodopa diffusivity in both gel layers.

| Model and test | Baseline | Candidate | Engineering target |
|---|---:|---:|---:|
| [M1 · Dry buckling force divided by applied force](Model/mechanics/sweep.csv) | 0.41 | 2.24 | ≥ 2 |
| [M2 · Time to half water capacity](Model/results/startup/cases.csv) | 11.78 min | 8.65 min | ≤ 15 min |
| [M2–M4 · Time to half steady current during startup](Model/results/candidate/startup.csv) | 12.26 min | 6.22 min | ≤ 15 min |
| [M3–M4 · Extra peak delay versus a matched direct sensor](Model/results/window/screen.csv) | 5.33 min | 3.67 min | ≤ 5 min |
| [M3–M4 · Recovery after the second pulse](Model/results/candidate/pulses.csv) | 12.83 min | 9.81 min | ≤ 10 min |

The candidate retains **38.0%** of its direct sensor’s first peak current. Its peak occurs **10.92 minutes** after the skin-fluid peak. The matched direct sensor takes 7.25 minutes, leaving 3.67 minutes of extra delay. Recovery ends when the current stays below 10% of the second peak. The candidate clears the recovery target by about 12 seconds. A [10% decrease in gel diffusivity](Model/results/candidate/robustness.csv) increases the predicted recovery time to 10.02 minutes.

![Dry startup with two backing thicknesses and wet baseline response to two equal levodopa pulses](tools/paper/art/response.png)

The dry test starts with a drug-free patch and a constant 10 µM dermal input. The tracking test starts with hydrated gel and two changing inputs. Its clock starts in skin fluid. Blood-to-tissue delay is outside the model. Material properties, sensor kinetics and targets are design assumptions. The study has yet to establish a working formulation or clinical performance.

## Explore the project

| Folder | Contents |
|---|---|
| [Model](Model/README.md) | Python solvers, equations, configurations, validation checks and instructions to reproduce the main study |
| [Simulation results](Model/results/) | Candidate and baseline time series, parameter sweeps, sensitivity tests, numerical checks and earlier simulations |
| [Machine drawings](Machine_Drawings/Readme.txt) | STEP models, DXF drawings, dimensioned PDF sheets and array coordinates for the original master, baseline and candidate |
| [Documents](docs/) | Paper, presentation, editable script, original team proposal, and [earlier reports and presentations](docs/archive/) |
| [Videos](Video/Video_notes.md) | Narrated demonstration, model-only edit, captions, sources and the distinction between numerical data and illustrative footage |
| [Tools](tools/README.md) | Scripts used for the figures, drawings, manuscript, presentation and presentation notes |

The original STEP file is the **mold master**. Its 1,000 µm posts and 900 µm spacing differ from both proposed patches. The [earlier 3D array viewer](Model/results/37_needle_array/3d/viewer.html) and [ParaView time series](Model/results/37_needle_array/3d/paraview/) use the master dimensions. For the proposed geometry, use [BM-03](Machine_Drawings/BM-03_Candidate.pdf), the [candidate data](Model/results/candidate/) and [candidate animation](Video/data/candidate_pulses.mp4).

Download the repository and open the offline HTML viewers in a browser. The [single-needle viewer](Model/results/single_needle_mechanics/viewer.html) shows stress, displacement and hydration. The [array viewer](Model/results/37_needle_array/viewer.html) compares all 37 positions.

## Check the results or rerun the models

From the repository root, check the reported values against the saved files with Python’s standard library.

```sh
python3 check_results.py
```

To run the simulations, use Python 3.13 and the [pinned dependencies](Model/requirements.txt). Reruns write into the results folders. Use a separate working copy to preserve the supplied outputs.

```sh
cd Model
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python mechanics/mechanics.py
.venv/bin/python simulation_code/verify_transient_enzyme.py
.venv/bin/python simulation_code/candidate.py
.venv/bin/python simulation_code/robustness.py
```

See the [complete run order](Model/README.md#reproduction) for the baseline, startup and full design window. The [earlier workflows](Model/simulation_code/README.md) explain the single-needle, array and formulation studies. The [source notes](Model/simulation_references/MeHA_Levodopa_Parameter_Sources.md) and [fabrication plan](Model/fabrication_plan.csv) separate literature inputs from proposed measurements.

The most recent paper is the proposal linked above. Supplement B lists proposed speaking roles pending confirmation of individual research contributions. The archive records earlier assumptions and designs. Course downloads, private reference materials and third-party paper PDFs are excluded.
