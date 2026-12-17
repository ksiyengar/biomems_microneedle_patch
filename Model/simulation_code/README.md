# Earlier single-needle and array simulations

For the 37-needle design study in the current paper, start with the [final model and reproduction instructions](../README.md). The examples below include earlier geometries and boundary conditions.

`../simulation_references/pdms_master_mold.step` is the steel master used to make the PDMS mold. The baseline assumes the dry cast MeHA needle replicates the master’s center post, which is 1,000 µm tall with a 600 µm base and a 10 µm flat tip. The proposed 600 µm-high design has different geometry. Use measured cast-needle dimensions and backing thickness when updating the patch geometry. A separate STL shows the 37-post master in ParaView.

## Run

Use the existing Python 3.13 environment from this directory, or recreate it and install `requirements.txt`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python simulate.py --output results_rerun
```

The completed baseline is in `../results/single_needle_mechanics/`. Use a new output directory for each run. The following example refines the mesh and reduces the maximum time step.

```sh
.venv/bin/python simulate.py --mesh-size-um 40 --step-s 1 --output results_refined
```

Run `.venv/bin/python simulate.py --help` for the material, load and time settings. `--frames` counts snapshots after the dry frame. CAD units are converted to meters for the solve. ParaView coordinates and displacements are exported in micrometers.

## View in a browser

Open `../results/single_needle_mechanics/viewer.html` in a browser. It opens on the dry compression frame in **Stress & deformation**. Choose between von Mises stress and signed axial stress, drag the mesh to rotate it, and set the deformation scale to 1× to show the physical displacement. Switch to **Absorption** to inspect hydration through the center cross-section. Use the time slider or **Play** to follow the saved frames. The array map shows all 37 CAD locations with the representative center needle’s mean hydration.

The viewer contains the simulation data and works offline. To build it for a different run, pass the new results directory to the exporter.

```sh
.venv/bin/python export_viewer.py results_rerun
```

## View in ParaView

Use **File → Load State** to open `../results/single_needle_mechanics/simulation.pvsm` for the prepared hydration cross-section, stress field and master geometry. If the folder has moved, point ParaView to the matching results directory when loading the state. Use the time controls to step through the run. The stress view applies displacement at its physical scale.

For a new run, open its `simulation.pvd`, click **Apply**, and select `hydration_fraction` or `von_mises_kpa` from the coloring menu. For the prepared views, run `view_in_paraview.py` with ParaView's `pvpython` in a fresh session and pass the new `simulation.pvd` path.

- `metrics.csv` records volume-averaged hydration, compressive tip reaction, stress and displacement. `peak_elastic_strain` is the largest absolute elastic principal strain over the mesh.
- `run.json` records the input path, mesh, material values and boundary conditions.

## Model and checks

The current absorption result comes from a single needle exposed to an idealized fluid reservoir. The 78.1% at 60 seconds is a fraction of modeled saturation. A skin-coupled simulation would need an explicit dermis domain, the wetted insertion depth, and transport across the skin–gel interface.

The base stands in for the patch backing and is clamped. A 0.15 µm axial tip displacement is held from the dry frame onward. After the dry frame, the model holds the side surface at full solvent saturation. The tip and base have zero solvent flux. Solvent diffusion drives isotropic swelling strain proportional to the local hydration fraction. The elastic solution uses small strains and constant stiffness.

The illustrative baseline uses a 50 kPa Young's modulus, Poisson ratio 0.3, diffusivity 10⁻¹⁰ m²/s, and free linear swelling strain 0.00035 at saturation. The swelling parameter keeps the constrained-tip example within modest elastic strains. These inputs need calibration to the actual MeHA/HA formulation and test fixture before comparing forces, uptake volumes, or swelling with experiments. Converting hydration to absorbed fluid volume requires a measured saturation uptake.

Gmsh generates linear tetrahedra. The diffusion solver uses implicit Euler, lumped mass and conservative edge stabilization to keep the concentration bounded. The stabilization can add numerical diffusion on some mesh edges. Elasticity uses a quasi-static linear finite-element solve at each saved hydration field. Reducing the mesh size limit from 75 to 40 µm changed final mean hydration by 0.02% and tip reaction by 0.5%. Halving the time step from 2 to 1 s changed volume-averaged hydration by at most 0.25 percentage points at the saved times. The baseline mesh volume is about 1% smaller than the CAD volume due to its faceted boundary. The diffusion and axial mechanics solvers were also checked against analytical cases.

The axial compression setup is adapted from Sarmadi et al.'s solid microneedle mechanics study. Chang et al. motivate swelling-driven interstitial fluid uptake. Burdick et al. report that the modulus and swelling of photopolymerized MeHA depend on formulation. [Sarmadi et al.](https://www.comsol.fr/paper/multi-objective-optimization-of-microneedle-design-for-transdermal-drug-delivery-64862) · [Chang et al.](https://doi.org/10.1002/adma.201702243) · [Burdick et al.](https://doi.org/10.1021/bm049508a)

### Interpreting the skin and ISF reference

Hung et al. use a one-layer elastic dermis model to compare loading across device configurations. Figure 2 plots signed axial solid stress (σzz), and the authors relate its spatial patterns to pressure-driven flow using Darcy's law and compare with measured collection. The browser viewer now includes σzz in the modeled **needle**, with compression negative. The current model uses an idealized saturated interface for absorption, so neither that stress field nor the normalized hydration shows pressure or flow in the skin. [Hung et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC12459406/) · [Figure 2 data and simulation files](https://datadryad.org/dataset/doi:10.5061/dryad.c2fqz61p1)

For a retained swellable MeHA patch, the relevant transport path is from dermis through the skin–needle interface and into the gel. A quantitative model needs the actual wetted penetration depth, dermal or phantom transport properties, and measured gel uptake or saturation. A pressure-driven assessment additionally needs hydraulic permeability and pressure or drainage boundary conditions. The POP apparatus removes the needle array and uses a loaded perforated plate for collection, so its measured yields describe that collection method. [Samant and Prausnitz](https://pmc.ncbi.nlm.nih.gov/articles/PMC5939066/) · [Hung et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC12459406/)

### Stress versus hydration

Across the 16 baseline frames, volume-averaged hydration rose from 0% to 99.2% of modeled saturation. Peak von Mises stress increased from 0.495 to 1.746 kPa (Pearson r = +0.987). The most compressive axial stress changed from −0.538 to −1.896 kPa (r = −0.987 for signed stress). Both extrema were near the constrained tip. The correlations describe a single simulated trajectory under held tip displacement and constant elastic modulus. [Stress–hydration plot](../results/single_needle_mechanics/stress_hydration.png) · [Simulation metrics](../results/single_needle_mechanics/metrics.csv)

For a material calibration, measure dry mass, hydrated mass, and equilibrium saturated mass for the cast hydrogel. Define measured hydration as the water mass gained at the test time divided by the water mass gained at saturation. Measure free swelling and compression response at several hydration levels under consistent test conditions. Use those data to fit free swelling strain and elastic modulus as functions of hydration. The present model uses a linear swelling strain and constant modulus.

### Skin-coupled model inputs

1. Mesh a representative cast needle and a separate dermis region. Use measured insertion depth to define the wetted interface and reserve the dry shaft as a separate boundary.
2. Solve transient diffusion in the dermis and MeHA, with equal solvent flux out of the dermis and into the gel at their shared interface. Section S2.1 uses 8.72 × 10⁻¹⁰ m²/s for dermis and approximates rapidly swelling MeHA with water self-diffusivity of 2.3 × 10⁻⁹ m²/s. Use these as literature sensitivity cases. Its reported partition coefficient was derived from PVA swelling data. The skin–MeHA partition and any finite interface resistance need calibration for the project's formulation. [Samant and Prausnitz supporting information](https://doi.org/10.1073/pnas.1716772115)
3. Validate the local model against measured penetration, uptake over time, and force–displacement at controlled hydration. Extend it to the 37-needle patch with a shared backing and dermis so center and edge needles can respond differently under load. The electrochemical stage then needs analyte transport to the electrode and a measured current–concentration calibration for levodopa. [Reynoso et al.](https://doi.org/10.1021/acssensors.6c02083)

Additional references in `simulation_references` cover the dermis model, contact tests, and hydrogel benchmarks. [Sachs et al., layered human skin and hydraulic permeability](https://doi.org/10.1007/s10237-021-01424-w) · [Ebrahiminejad et al., single-needle insertion FEA](https://doi.org/10.3762/bjnano.13.55) · [Zheng et al., MeHA compression, penetration, and uptake](https://doi.org/10.1002/btm2.10413)

## Localized sample delivery and sensor model

`simulate_delivery.py` follows fluid and levodopa from a dermal donor to one MeHA needle, through a representative backing slab, and to an electrode. It is a separate reduced-order model with fixed geometry. The earlier 3D baseline remains the reference for needle stress and deformation. The default local geometry reuses the mold-derived needle dimensions and assigns a backing and electrode footprint of one pitch cell. The wetted depth, backing thickness and effective dermal path are configurable.

```sh
.venv/bin/python simulate_delivery.py --output delivery_rerun
.venv/bin/python simulate_delivery.py --kinetics linear --output delivery_linear
```

[Edit the example inputs](delivery_config.json) or pass a copy with `--config`. Regional arrays are ordered **dermis, needle, backing**. The default inputs use a 350 µm wetted tip length, a 200 µm backing, and a 300 µm effective dermal path. The first two water diffusivities are literature estimates. The geometry beyond the mold dimensions, levodopa transport and partition, interface transfer, and electrode kinetics are illustrative. [Samant and Prausnitz, Supporting Information §S2.1](https://doi.org/10.1073/pnas.1716772115)

- **ISF uptake.** Independent dermal columns feed the shaft only where it is embedded and also feed the flat tip. Finite-volume diffusion transfers water into the initially dry needle and backing. The model holds hydration and levodopa concentration fixed at the remote dermis boundary.
- **Levodopa delivery.** A separate diffusion equation uses regional partition coefficients and optional skin–gel interface resistance. Local hydration controls accessible aqueous volume and effective levodopa diffusivity. Advective transport and changes to geometry from swelling are outside this fixed-geometry model.
- **Signal.** Levodopa diffuses through the last backing half-cell to the electrode. The surface consumes it with either a first-order law or an effective Michaelis–Menten law. Faradaic current magnitude follows `I = n F η q`, where `q` is the molar reaction rate and `η` is the assumed charge collection efficiency. The enzyme law is a one-pass approximation. Quantitative use requires the electrode’s measured response, with dopaquinone recycling and oxygen availability accounted for if they affect that response. [Zheng et al., integrated backing and test strip](https://doi.org/10.1002/btm2.10413) · [Reynoso et al., tyrosinase electrode](https://doi.org/10.1021/acssensors.6c02083)

The finite-volume solver conserves water and levodopa inventories at each step. In a fully wet linear case, a transport path has the analytical form `q = Δa / (R_diffusion + R_interfaces + R_reaction)`, with series and parallel resistances for the actual layout. `Δa` is the difference in partition-scaled concentration. The fully wet linear solve was checked against a resistance reduction of the same finite-volume network.

The example [delivery plot](../results/single_needle_delivery/delivery_signal.png) compares dry startup with a prehydrated control whose gel starts wet and free of levodopa. `t90` is the first time the current reaches 90% of its independently solved fully wet steady value. It is blank in the [sensitivity CSV](../results/single_needle_delivery/sensitivity.csv) if the run ends first. Steady sensitivity is the concentration–current slope about the inlet setting, calculated with a centered 5% perturbation. One-at-a-time tests double individual parameters and report both metrics. A higher steady current can raise the threshold used for `t90`, so interpret response time alongside signal size. The [time series](../results/single_needle_delivery/time_series.csv) contains hydration, delivered levodopa, current, and inventory residuals. [Run settings and balance checks](../results/single_needle_delivery/run.json)

Calibrate in stages. Use water uptake measurements to fit hydration, then use a prewetted needle and backing with known levodopa concentrations to fit transport and partition. Measure the electrode directly at several known concentrations to set the reaction and current relationship. Check the integrated model against a separate dry-start response before extending it to all 37 needles and their shared backing.

## Full 37-needle patch simulation

Open the [offline browser viewer](../results/37_needle_array/viewer.html) to inspect each of the 37 posts. Use the time slider or **Play**, then select a post and switch between hydration, axial compression, and levodopa concentration. The cross-section shows the actual axial cell values from the selected frame. The dashed outline is the undeformed post. Select **1× physical** to remove displacement magnification.

```sh
.venv/bin/python simulate_array.py --output results_array_rerun --verify-time-step --verify-axial-mesh
```

The run reads [array_config.json](array_config.json) and inherits the transport and reaction settings from [delivery_config.json](delivery_config.json). The dry and fully prehydrated runs each cover 240 minutes at a maximum 5-second time step, with fields saved every 10 seconds. The remote dermis is held at full water saturation and 10 µM levodopa. The gel starts analyte-free in both cases.

### Geometry and coupling

- **CAD and domains.** All 37 cast posts are assumed to replicate the positive steel mold master. The mold defines their positions, dimensions, and 900 µm pitch. The model uses a 6.6 × 6.6 mm backing footprint, a 200 µm gel backing, 350 µm of wetted needle length, and a dermal donor plane 300 µm below the tips. The depth and backing dimensions are scenario inputs. The reduced finite-volume mesh has shared lateral connections in the dermis and backing. Its 49 footprint tiles include the 12 spaces in the square footprint without a post.
- **Transport and signal.** The wetted post surfaces receive water and levodopa from the surrounding dermis. Local hydration controls accessible gel volume and effective levodopa diffusivity. Levodopa travels through the shared backing to a modeled electrode. The full backing underside is active by default. Set `electrode_radius_mm` to model a centered disk. Summed Faradaic current uses the existing effective enzyme kinetics. A tile under one post can receive levodopa from neighboring posts.
- **Stress and deformation.** After seating, a common 0.15 µm incremental closure of the rigid backing loads the post tips against a shared elastic dermis half-space. This closure describes the loading increment after the assumed 350 µm insertion. Tapered axial bars approximate each needle. Their cell swelling strain is the local hydration fraction times the illustrative fully wet free strain of 0.00035. The baseline uses 50 kPa MeHA throughout; the model can interpolate between different dry and wet moduli. The time series includes a second mechanics calculation at half the reference wet modulus. Stress and signed displacement describe the post along its axis, with displacement relative to the backing. Mass transport uses fixed geometry, and the model omits skin puncture, shaft friction, bending, poroelastic flow, and damage.

The effective interface, gel properties, tissue contact and enzyme parameters remain illustrative. The stress–hydration relationship applies to the held-closure scenario. The material stress response and sensor performance require experimental calibration. [Samant and Prausnitz, dermal sampling](https://doi.org/10.1073/pnas.1716772115) · [Zheng et al., integrated backing and electrode](https://doi.org/10.1002/btm2.10413) · [Reynoso et al., levodopa electrode](https://doi.org/10.1021/acssensors.6c02083)

### Results files

- [Summary figure](../results/37_needle_array/summary.png) shows uptake, center and edge stresses, tip displacement, the stress–hydration trajectory, and current.
- [Run record](../results/37_needle_array/run.json) records geometry, effective inputs, response time, steady current, and numerical checks. `t90` is the time to 90% of the independently computed fully wet steady current. The half-step check compares transients at identical output times. Axial refinement leaves the lateral tile resolution fixed.
- [Patch time series](../results/37_needle_array/time_series.csv) contains dry-start inventories, uptake, both current traces, and mechanical results. [Per-post time series](../results/37_needle_array/post_metrics.csv) contains hydration, axial compression, deformation, reaction and the electrode signal at each occupied footprint tile. Peak axial compression is the largest cell-average magnitude and depends on the axial resolution near the tip. Cap compression is the axial tip reaction divided by the flat-tip area.
- [Field data](../results/37_needle_array/fields.npz) include the mesh cell positions, regions, per-cell hydration and levodopa concentration, electrode tile values, and post stress and displacement arrays. [Current–concentration sweep](../results/37_needle_array/calibration.csv) contains the modeled fully wet steady curve about the inlet concentration.

## Fabrication model for tracking a levodopa pulse

The [fabrication results](../results/fabrication_diffusion) compare total gel path length and effective levodopa diffusivity under the same inlet pulse and electrode conditions. Run a new case set from this directory with:

```sh
.venv/bin/python simulate_formulation.py --config formulation_config.json --output ../results/fabrication_rerun
```

The 1D finite-volume model solves Fickian diffusion in a uniform gel path of needle length plus backing thickness. A prescribed skin-side pulse supplies levodopa, and the ideal electrode sink consumes what reaches the far end. Current is computed from molar flux, active area, and the assumed electron yield. This gives a transport-limited current under the same electrode assumptions for every design. Uptake enters as a delay before diffusion begins. The source pulse keeps its original timing, so a wetting delay can miss part of an early pulse.

The default inputs compare the proposed 600 µm needle and 1,000 µm mold-derived needle with 100, 200, and 300 µm backing layers. They use three illustrative diffusivities (1, 3, and 6 × 10⁻¹⁰ m²/s), delays of 0, 10, and 30 minutes, and a synthetic inlet that peaks at 10 µM after 30 minutes and reaches zero at 75 minutes. The default ideal current uses a 1 mm² reference electrode. Add a measured formulation under `materials` with its effective diffusivity, source, and optional `wetting_delay_min` from an uptake curve. Set `elastic_modulus_mpa` from compression data in the insertion state to include a formulation in the strength screen. Update the baseline selection to match the configured cases.

- [Summary plots](../results/fabrication_diffusion/summary.png) show the inlet and electrode signals and compare peak lag and recovery across path lengths and diffusivities.
- [Case metrics](../results/fabrication_diffusion/cases.csv) give peak current, lag, peak attenuation, current remaining at inlet return, and recovery for all combinations. Recovery is elapsed time from inlet return to the point at which current stays at or below 10% of that case's peak. [Current time series](../results/fabrication_diffusion/time_series.csv) also include the inlet, electrode flux, and mass inventories.
- [Buckling screen](../results/fabrication_diffusion/buckling_screen.csv) compares the geometry and modulus under an ideal elastic column model. It also gives bounds based on the tip and base sections. A measured per-needle insertion force can be supplied in the configuration for load comparison. The proposed design's tip diameter and material moduli are illustrative.
- [Run record](../results/fabrication_diffusion/run.json) contains the exact settings, baseline response, mass balances, comparison to analytical steady flux, and a check at twice the spatial and temporal resolution.

The [20-case robustness sweep](../results/fabrication_diffusion/edge_cases/edge_cases.csv) adds illustrative dimensional tolerances, transport extremes, early and extended inlet pulses, finite electrode reaction rates, and numerical controls. It follows the slowest case for up to 12 hours to capture recovery. The [supplemental plots](../results/fabrication_diffusion/edge_cases/summary.png) show transport tails, missed uptake of a short pulse, and carryover between two pulses. The [edge run record](../results/fabrication_diffusion/edge_cases/run.json) gives exact settings and check results.

```sh
.venv/bin/python simulate_formulation_edges.py --output ../results/fabrication_diffusion/edge_rerun
```
