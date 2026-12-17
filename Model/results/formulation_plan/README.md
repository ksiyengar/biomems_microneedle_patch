# Formulation screen for the 37-needle patch

**Decision.** Can a thinner backing reduce the delay in the levodopa signal while the patch still withstands insertion? Hold the proposed 37-needle geometry and electrode design fixed across the comparison.

The [revised proposal](../../../docs/archive/BioMEMS_Revised_Introduction_and_Design_Study.docx) specifies the dry polymer ratios. [Zheng and colleagues, section 4.3](https://doi.org/10.1002/btm2.10413) provide a pure-MeHA reference for a glucose and alcohol patch. Adopting 50 mg/mL total polymer and 0.5 mg/mL Irgacure 2959 across all blends is a proposed control. The blend concentrations follow by mass balance. No blend-specific levodopa diffusivities are assigned.

| Case | MeHA:HA by mass | MeHA (mg/mL) | HA (mg/mL) | 365 nm UV dose | Backing (µm) |
|---|---:|---:|---:|---|---:|
| F01 | 100:0 | 50 | 0 | A | 100 |
| F02 | 100:0 | 50 | 0 | A | 200 |
| F03 | 100:0 | 50 | 0 | B | 100 |
| F04 | 100:0 | 50 | 0 | B | 200 |
| F05 | 80:20 | 40 | 10 | A | 100 |
| F06 | 80:20 | 40 | 10 | A | 200 |
| F07 | 80:20 | 40 | 10 | B | 100 |
| F08 | 80:20 | 40 | 10 | B | 200 |
| F09 | 60:40 | 30 | 20 | A | 100 |
| F10 | 60:40 | 30 | 20 | A | 200 |
| F11 | 60:40 | 30 | 20 | B | 100 |
| F12 | 60:40 | 30 | 20 | B | 200 |

Dose A and dose B are placeholders for two measured exposures. Record irradiance at the sample in mW/cm² and exposure in seconds. For constant irradiance their product gives mJ/cm². The lamp rating alone cannot supply this quantity. Record the degree of methacrylation and whether curing occurs before or after drying. Distinguish the nominal thickness above from the hydrated transport length.

## How to use the model now

1. Use 100 µm as the initial design and 200 µm as the matched control. In the [prior comparisons](../transient_enzyme/array/thinner_backing.csv) the thinner backing reduced simulated lag by 2.17–2.25 min across two pulse concentrations and four kinetic assumptions.
2. Calibrate the electrode separately using blank → 2 µM → blank and blank → 10 µM → blank. Measure solution exchange time, noise, recovery and current. Include a broader concentration series for saturation and an independent loading or turnover estimate for kinetic identification.
3. For a simulation-only study, report the allowable ranges of diffusivity, partition, wetting time and strength for both thicknesses. Vary these independently until evidence connects them to a particular blend and cure. Show how the feasible range changes with the chosen lag, signal and carryover criteria. Keep the thresholds explicit and distinguish design assumptions from clinical requirements.
4. Populate the [input table](candidates.csv) from documented measurements or matched sources. Blank values mean unknown. Compare uptake, time to first reading, peak lag, peak current, carryover and recovery in the same pulse protocol. Screen strength on the same loading and hydration basis using the fifth percentile of array failure force divided by the 95th percentile of array insertion force. A ratio above one is a preliminary engineering screen. It cannot establish safe clinical use.
5. Only rank recipes once transport, electrochemical and mechanical inputs support that inference. The input table is a planning record. The existing solvers do not automatically load it.
