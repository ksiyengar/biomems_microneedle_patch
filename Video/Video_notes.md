# Tracking levodopa

Play **Tracking_Levodopa.mp4**. The MP4 has English narration and optional English captions. The companion SRT can be loaded in players that do not display embedded captions. The numerical results describe a proposed device in simulation. No patient measurements or prototype footage appear in this film.

The [20-second Higgsfield demonstration](Higgsfield_Application_and_Uptake.mp4) shows application on the forearm followed by an enlarged skin section. Both shots came from 848 × 480 free draft renders, edited at 1280 × 720 with narration and captions. Teal illustrates water uptake. The illustration simplifies tip shape and tissue contact, and its speed does not represent a measured rate.

The [26-second section on application and absorption](Application_and_Absorption.mp4) can stand alone in a presentation. For a shorter talk, the [80-second simulation edit](Tracking_Levodopa_model_only.mp4) starts with paired traces and omits both the AI footage and the additional insertion sequence. It has its own captions. The times below refer to the 96-second main film.

## Where the scenes come from

| Time | Scene | Basis |
|---|---|---|
| 0:00 | The sensing concept | Higgsfield Kling 4.5 Preview generated an illustration from text. The shape, count, dimensions and placement in the illustration are approximate. The exact modeled geometry appears at 0:07. |
| 0:07 | The 37-needle design | The [3D rendering](array/array.mp4) uses the center pattern from the [mold](../Model/simulation_references/pdms_master_mold.step), rescaled to 700 µm pitch, and candidate needle dimensions. |
| 0:15 | Application | A [Higgsfield illustration](Higgsfield_Application.mp4) shows the approach, contact, press and release on a forearm. Dimensions are illustrative. The contact depth is an assumption. |
| 0:23 | Skin cross section | [Insertion and uptake](insertion/insertion.mp4) shows three of the 37 needles. Motion is illustrative. The first 60 seconds of water uptake use the simulation field. At 60 seconds the center needle reaches 77% local hydration near the tip and 25% near the base. These values describe saturation at two points. They do not give total extracted volume. |
| 0:31 | Water and levodopa | [Startup calculation](edit/field.py) for a dry array with 350 µm wetted length in a 10 µM dermal reservoir. The central cross section shows three needles. The current is for the full array. The clock advances from minute one through minute ten. |
| 0:41 | Enzyme response | [Transient model](../Model/results/transient_enzyme/README.md) with a prescribed surface concentration of 10 µM for 60 seconds, followed by zero. The isolated test illustrates chemical kinetics with ideal charge collection. |
| 0:50 | Baseline peak current | [Array cases](../Model/results/transient_enzyme/array/cases.csv) for 600 µm needles, 10 µm tips and a 10 µM pulse. Compare the direct and 100 µm backing cases with the same 5.297 mm² of active area and a 10 s enzyme time constant. |
| 0:59 | Revised design | [Candidate results](../Model/results/candidate/pulses.csv), grid 1. The revised gel drug diffusivities are assumed to be twice the baseline values. The geometry changes too. No single change can take credit for the gain. |
| 1:08 | Unequal pulses | [Time series](../Model/results/candidate/robustness_traces.csv) for a 10 µM pulse followed by 2 µM. The 10.92 minute delay runs from the first dermal peak to peak current. Of that delay, 3.67 minutes are additional to the direct control. |
| 1:23 | Recovery | [Equal pulses](../Model/results/candidate/pulses.csv), each 10 µM. Starting at minute 155, recovery takes 9.81 minutes until current remains below 10% of the second peak. The proposed 2:1 MeHA to HA blend has yet to be tested. |

## Interpretation

A flat electrode could simplify fabrication by moving the enzyme coating away from the needle surfaces. That change adds a diffusion path. Each reported percentage divides the planar peak current by the matched direct-coating peak current. The control uses the same geometry within each comparison. The model excludes blood-to-dermis delay and sensor noise. The [fabrication plan](../Model/fabrication_plan.csv) describes the experiments needed to test the assumptions.

The English voice is synthetic (Kokoro, af_heart). The score was synthesized locally in [mix.py](edit/mix.py). The simulation scenes were rendered locally using the project calculations. The [generation prompts](Higgsfield_prompts.md) are archived with the illustrative clips. The 1080p edit uses the free draft at 848 × 480 for the forearm inset. The numerical cutaways and plots render at 1920 × 1080.
