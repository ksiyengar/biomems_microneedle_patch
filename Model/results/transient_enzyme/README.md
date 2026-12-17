# Levodopa transport and transient enzyme response

All values are simulations. The current is a magnitude computed from ideal collection of one product per turnover. The study does not identify a best MeHA:HA blend or establish clinical suitability.

## Main result

At 10 µM and an illustrative 10 s washout constant, the 100 µm backing produced a 1.22 nA peak with a 13.17 min lag. The 200 µm backing produced 1.17 nA with a 15.33 min lag. The ideal direct coating produced 5.49 nA with a 7.83 min lag. For a 2 µM peak, the corresponding simulated currents are 0.245, 0.234 and 1.098 nA. Detectability depends on measured noise, drift and selectivity.

Under all eight matched pairs of input and reaction conditions, reducing backing thickness from 200 to 100 µm saved 2.17–2.25 min of peak lag, raised the peak by 4.55–4.64% (approximately) and reduced carryover by 5.37–5.59 percentage points. Backing integrity and fabrication yield have not been tested.

The slowest assumed electrode with a 100 µm backing and a quasi-steady electrode with a 200 µm backing both gave a 15 min lag and about 28.3% carryover at 10 µM. This overlap motivates separate measurements of the electrode and gel. The 60 s case is a sensitivity test. Its required site loading may be unrealistic for the intended film.

## What was run

| Study | Design and input | Data |
| --- | --- | --- |
| Isolated enzyme | 36 numerical checks over 3 response times, 4 clamped concentrations and 3 time resolutions | [Step tests](verification/fixed_surface.csv) and [example trace](verification/fixed_surface_trace.csv) |
| 1D hydrated path | 48 crossed cases plus 2 checks of catalytic fraction, all with two pulses | [Metrics](slab/cases.csv), [traces](slab/traces.csv), [inputs](slab/setup.json) |
| 1D delayed startup | 4 single-pulse comparisons to the original C014 conditions | [Metrics](slab/startup.csv) and the startup rows of the slab traces |
| 37-needle array | 3 layouts × 2 input peaks × 4 kinetic scenarios, all prehydrated | [Metrics](array/cases.csv), [traces](array/traces.csv), [inputs](array/run.json) |
| Design effects | Matched layout and kinetic comparisons | [Direct and QSS contrasts](array/contrasts.csv) and [thinner backing](array/thinner_backing.csv) |

### Boundary conditions and inputs

The two-pulse input rises linearly from zero to 2 or 10 µM at minute 30, falls to zero at 75, remains zero through 80, rises again at the same rate to minute 110 and falls to zero at 155. The blank continues to minute 215. The second pulse begins with the residual state of the first. Initially there is no levodopa in solution or bound to the enzyme. The prescribed input is at the inlet of the slab or in the remote dermis of the array. A blank at the inlet does not clamp the concentration at the electrode.

- The slab uses a 600 µm needle plus a 100 or 200 µm backing. The cross section and electrode area are 1 mm². D is uniform at 1, 3 or 6 × 10⁻¹⁰ m²/s. This is a mechanism check without dermis or realistic spreading. The reference grid has 64 cells.
- The four startup tests use the original 800 µm path, D = 3 × 10⁻¹⁰ m²/s, a 600 s wetting gate and one 10 µM pulse peaking at 30 min and ending at 75 min. The dry gate leaves the external clock running. The archived ideal sink C014 peak was 0.667 nA at 350 s lag. At the same 10 s sampling interval, QSS gives 0.652 nA at 360 s and the 60 s response gives 0.643 nA at 490 s. Wetting is a prescribed delay, not a fitted swelling curve.
- The array is a finite-volume network. The 37 center positions come from the STEP mold master and are rescaled to a proposed pitch of 700 µm. Proposed post height, base diameter, flat tip diameter and wetted length are 600, 400, 10 and 350 µm. The master itself has taller posts. The network uses 36 axial cells per needle, 8 backing layers, 49 lateral tiles and 5 additional dermis layers between the tips and the remote input, 300 µm below the tips.
- In dermis, needle and backing order, water fractions φ = (0.7, 0.8, 0.8), partition factors K = (1, 0.8, 0.8), D = (3, 3, 2) × 10⁻¹⁰ m²/s. With tissue-equivalent activity a and local concentration c = Ka, dissolved inventory is VφKa. Diffusive flux is −φKD grad(a). Neighboring half-cell resistances add in series, plus 1/h at dermis–gel interfaces with h = 2 µm/s. Unconnected boundaries are sealed. This repeated-pulse run assumes full hydration throughout.
- Direct film covers the wetted needle faces with no sampling into the gel. On the planar backing, active sites are distributed uniformly at 12.16% coverage over the full 43.56 mm² footprint. Effective active area is 5.2967 mm² for all three layouts. This is an idealized equal-area architecture comparison.

## Kinetics and conservation

The governing surface equations follow Y. Song, NYU BioMEMS and Microfluidics, Lecture 13 on molecular binding modeling, printed slide 22 (see [Supplement A3](../../../docs/BioMEMS_Levodopa_Proposal.pdf#page=8)). The axis points from inlet toward sensor. For the uniform gel,

    ∂c/∂t = D ∂²c/∂x²
    db/dt = kon cs (bm − b) − (koff + kcat) b
    Jin = −D ∂c/∂x at L = db/dt + kcat b
    Jcat = kcat b
    |I| = n F η Σ(Aface Jcat)

The full network uses the local diffusive mobility above. The bound density b and site density bm are in mol/m², cs in mol/m³, and fluxes in mol/(m² s). The model assumes n = 2 and η = 1. It treats tyrosinase turnover as one-pass conversion with immediate charge collection. It omits the return of levodopa from electrochemical reduction of dopaquinone, oxygen depletion, electrode bias, background current, fouling, interferents and blood-to-ISF delay.

The original delivery settings supply KM = 0.02 mol/m³ (20 µM) and Jmax = 4 × 10⁻⁷ mol/(m² s) per active area. At fixed KM and Jmax, we set τ₀ = 1/(koff + kcat) and α = kcat τ₀. The [parameter table](kinetics.csv) follows from

    kon = 1/(KM τ₀)     kcat = α/τ₀     koff = (1−α)/τ₀     bm = Jmax/kcat

A zero τ₀ in the tables denotes the quasi-steady control (QSS). It uses Jin = Jcat = Jmax cs/(KM + cs) with no surface inventory. Its occupancy column is the instantaneous fraction cs/(KM + cs). Transient cases use τ₀ of 1, 10 or 60 s with α = 0.5. The two extra slab cases use α of 0.2 or 0.8 at τ₀ = 10 s. At fixed KM and Jmax, changing τ₀ or α changes physical site loading. These scenarios are illustrative and uncalibrated.

### Numerical update

At each backward Euler step, solve diffusion with the new surface flux. With θ = b/bm the implicit reaction update is

    θnew = (θold + Δt kon cs) / (1 + Δt/τ₀ + Δt kon cs)
    Jin = bm (θnew − θold) / Δt + Jmax θnew

Substitution into the last half-cell relation gives a quadratic with a unique nonnegative concentration. The slab uses a banded factorization of the diffusion operator and its linear response to a unit outlet flux. The array solves the nonlinear network using a sparse factorization and residual corrections at each step. Its reaction quantities use the area and capacity of each individual face. No bound mass is counted in the current until turnover. Net supply may decrease during back-diffusion.

Base steps are 5 s. Two-pulse metrics use every step, and traces are saved every 10 s. Lag is measured from the corresponding input peak. Carryover is I(80 min) divided by the first peak. Recovery is elapsed time from minute 155 until current stays at or below 10% of the second peak. The two-point peak slope is the change in first peak current between 2 and 10 µM divided by 8 µM. It is a dynamic response for this waveform.

## Independent verification

- For fixed cs = c₀, θ rises from zero to c₀/(KM+c₀) with time constant τ₀/(1+c₀/KM). When cs is clamped to zero at the switch, θ decays from that value with time constant τ₀. Rise to 90% and washout to 10% each take ln(10) times the corresponding constant. The [fixed surface tests](verification/fixed_surface.csv) run the actual implicit update, and the fine-step maximum deviation is 0.2742% of steady current.
- For a dilute pulse with zero initial concentration, let r = Jmax/KM, T = L²/D, Da = rL/D and z² = sT. Linearizing gives Jcat(s) = r cs(s)/(1+sτ₀) and Jin(s) = (1+sτ₀/α) Jcat(s). Solving D c″ = s c through the slab gives Cin(s) = cs(s) cosh(z) + (L/D) Jin(s) sinh(z)/z. Therefore G(s) = Jcat(s)/Cin(s) = r / [(1+sτ₀)cosh(z) + Da(1+sτ₀/α)sinh(z)/z]. At s = 0 the pulse gain is r/(1+Da). The shift of pulse centroids is −G′(0)/G(0) = [τ₀(1+Da/α) + T(1/2 + Da/6)]/(1+Da). This is distinct from peak lag. At τ₀ = 60 s, the 64-cell result differs from the analytical centroid by 0.043 s. See [dilute cases](verification/dilute_pulse.csv).
- A [constant donor](verification/held_donor.csv) independently imposes D(Cin−cs)/L = Jmax cs/(KM+cs). The 10 µM reference gives cs = 0.18573 µM at steady state. The [verification summary](verification/summary.json) also covers the fast binding limit, blank and [grid checks](verification/slab_refinement.csv).
- Each step checks dissolved plus bound mass plus cumulative conversion against net inlet supply. Across 24 primary array cases, maximum relative mass mismatch stayed below 1.4 × 10⁻¹¹. The three [QSS controls](array/archive_check.csv) reproduced the earlier matched-location study. [Halving the time step](array/refinement.csv) in slow-kinetic cases changed peak current by less than 0.10%. [Doubling axial resolution](array/spatial_check.csv) changed peak current by up to 0.71% and peak lag by 5 s. Lateral resolution stayed fixed. The maximum local direct-coating occupancy changed from 9.7% to 14.7%, so local maxima remain grid sensitive. For the fast 100 µm case, a [0.5 s step](array/fast_time_check.csv) changed lag by 2 s.

## Reproduction

See the [model guide](../../README.md) for the commands used in this local project. The 800 µm slab is a separate verification exercise. The coupled startup results in the paper use [the 37-needle water and solute model](../startup/README.md).

## Calibration priority

1. Record electrode-only blank → 2 or 10 µM → blank responses, including blank noise and the solution-exchange time. Use additional levels spanning saturation to fit KM and Jmax. Determine washout from the blank tail after accounting for exchange. An independent loading or turnover estimate is needed to constrain α.
2. Measure hydrated dimensions, swelling time, partition, effective levodopa diffusivity and strength for each candidate MeHA:HA blend and cure. Compare matched 100 and 200 µm backings under the same electrode conditions.
3. Predict a held-out pulse sequence and compare against a dynamic phantom without refitting the electrode. Keep mechanical insertion limits and eventual blood-to-ISF lag separate.
