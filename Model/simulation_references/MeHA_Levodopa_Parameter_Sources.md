# Where to find inputs for the levodopa patch model

Use this guide with the [12 proposed formulations and backing designs](../results/formulation_plan/candidates.csv). The strongest evidence for sampling comes from Park. For the blend question, start with the kidney biomarker paper by Zheng and the ion sensor paper by Zhu. I found no directly matched dataset that maps our three dry polymer ratios at two UV doses to levodopa diffusivity, partitioning and insertion strength. The references below are links and extraction notes.

## Device and formulation

| Question | Read first | What the paper supports |
| --- | --- | --- |
| Has levodopa been measured through MeHA needles? | [Park et al., Biosensors and Bioelectronics, 2023](https://doi.org/10.1016/j.bios.2022.114912), §§2.5 and 3.2, Figs. 5–6 and S2. [Repository copy](https://opus.fhv.at/frontdoor/index/index/docId/5301) | The study used 5% w/v MeHA, approximately 32% methacrylation and a 4 × 6 array. Needles were 600 µm high, 400 µm wide at the base and spaced at 600 µm center to center. Two successive 1.5 J/cm² exposures were part of one fabrication process. They detected 1 µM levodopa in gelatin and porcine skin with a nanogap electrode. The three-minute swelling interval preceded the reading. It does not establish continuous response or recovery time. |
| Has this blend supplied a separate electrochemical sensor? | [Zheng et al., Biosensors and Bioelectronics 237, 115506, 2023](https://doi.org/10.1016/j.bios.2023.115506), introduction, final paragraph | The authors blended HA with crosslinked MeHA for sampling and mechanical performance, then coupled the patch to four sensing electrodes for kidney biomarkers. This supports the design rationale. It does not establish a specific dry mass ratio or an optimum for levodopa. |
| Has soluble HA been mixed into MeHA for sensing? | [Zhu et al., ACS Applied Materials & Interfaces, 2023](https://doi.org/10.1021/acsami.3c00573) and [the review explaining the material in Fig. 8h](https://pmc.ncbi.nlm.nih.gov/articles/PMC10966570/) | The blend was used to support ISF extraction and ion sensing with separate flexible electrodes. The exact dry ratios could not be verified from the accessible primary text. Ion transport cannot calibrate levodopa. |
| What is the control recipe? | [Zheng et al., §4.3](https://doi.org/10.1002/btm2.10413) | Pure MeHA at 50 mg/mL and 0.5 mg/mL Irgacure 2959, cured after drying. They report four minutes at 365 nm with a 20 W source. Lamp wattage alone cannot determine dose at the sample. |
| How does curing affect swelling and integrity? | [Chew et al., §2.2, Fig. S3 and Fig. 3a](https://pmc.ncbi.nlm.nih.gov/articles/PMC7237146/) | They tested 3, 4, 5, 10 and 15 min of UV exposure in MeHA microneedles. Longer exposure reduced PBS swelling. The shortest treatments compromised tip integrity. Their compression load is a tested load under their preparation conditions, not our failure force. |
| Are bulk HA blends relevant? | [Beck et al., methods and Fig. 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC4540702/) | The paper includes linear HA as well as HA nanoparticles. Its 4% MeHA plus 15% linear HA group has very different solids and composition from the proposed 5% total. Keep the nanoparticle and soluble HA results separate. |

**Implication for the research question.** Prior work already demonstrates MeHA sampling for levodopa. A defensible contribution is to quantify when a simpler planar enzyme electrode behind the hydrogel can track both rising and falling concentrations and how much performance is sacrificed for separation of sampling and sensing.

## Quantitative relationships

1. **Crosslinking and hydrated modulus.** [Bian et al., Fig. 1B and §3.1](https://pmc.ncbi.nlm.nih.gov/articles/PMC3578381/) varied exposure at 5% w/v MeHA, approximately 29% methacrylation, 360 nm and 1.2 mW/cm². These are hydrated bulk disks. Their tracer was 10 kDa dextran. Use the data to check trends in stiffness and transport. They do not determine dry needle strength or levodopa diffusivity.

| UV exposure | Calculated incident energy per area | Reported hydrated Young’s modulus |
| --- | ---: | ---: |
| 5 min | 0.36 J/cm² | 3.6 ± 1.0 kPa |
| 10 min | 0.72 J/cm² | 24.1 ± 5.8 kPa |
| 15 min | 1.08 J/cm² | 53.6 ± 4.5 kPa |

Exposure equals irradiance times time for constant irradiance. Wet and dry curing, initiator concentration, geometry and the degree of methacrylation affect the comparison. The MeHA fraction of dry solids and the fraction of HA groups carrying methacrylate are distinct variables.

2. **Swelling and mesh size.** [Spearman et al., swelling analysis and Fig. 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC8591545/) use a modified Flory–Rehner calculation to estimate molecular weight between crosslinks and hydrated mesh size. Start with equilibrium swelling in a specified fluid and correct for soluble polymer lost during immersion. A reported percent mass increase and an equilibrium volume ratio are different quantities. Swelling alone does not measure the levodopa partition coefficient.

3. **Free levodopa.** [Barros et al., Tables 2–3](https://doi.org/10.1016/j.ijpharm.2013.02.049) report aqueous diffusion measurements and extrapolate to infinite dilution. D₀ is 6.37 × 10⁻¹⁰ m²/s at 25 °C and 8.47 × 10⁻¹⁰ m²/s at 37 °C. These are water references. The [current model inputs](../simulation_code/delivery_config.json) assume 3 × 10⁻¹⁰ in the needle and 2 × 10⁻¹⁰ in the backing, about 35% and 24% of the 37 °C water reference. These fractions are calculations from assumptions. They are not measured material properties.

4. **Mesh size and diffusion.** [Lustig and Peppas, Eq. 21, p. 742](https://doi.org/10.1002/app.1988.070360401) propose the screening relationship below.

    Dgel / D₀ ≈ (1 − r/ξ) exp[−Y/(Qᵥ − 1)]

Here r is the equivalent solute radius, ξ is network mesh size, Qᵥ is equilibrium swollen volume divided by dry polymer volume and Y is the free-volume factor. Apply only for r smaller than ξ in an equilibrium swollen network with negligible specific interactions. Vary uncertain parameters transparently. If r is much smaller than ξ, mesh size alone may barely change the estimate. Do not force a distinct D for each blend.

## How to close the remaining gap

For a simulation-only submission, use the experimental trends above to motivate parameter ranges and state the required transport and strength window for each backing. Keep 100:0, 80:20 and 60:40 as proposed dry-mass formulations. Do not treat the fastest simulated diffusivity as the 60:40 formulation without evidence.

For a recipe-specific estimate, obtain a through-film levodopa permeation curve for each hydrated formulation, known swollen thickness and an independent equilibrium partition measurement. The [two-chamber method](https://pmc.ncbi.nlm.nih.gov/articles/PMC3161234/) illustrates the principle with other materials. For an initially solute-free homogeneous slab under constant donor and sink conditions, the [time-lag approximation, Eq. 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC11678035/) gives D ≈ L²/(6 t_lag). Here t_lag is the time-axis intercept of the late linear cumulative permeation curve. It is different from the peak lag of the full sensor. Measure dry insertion and failure loads at matched geometry and hydration separately, and record electrode-only rise and washout before using device current to infer gel transport.
