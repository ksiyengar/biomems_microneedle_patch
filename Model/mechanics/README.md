# Mechanical screen for the 37-needle proposal

Run `python3 mechanics.py` in this folder with Python 3.9 or later. The standard library suffices. The script regenerates a [16-case comparison](comparison.csv), the [6,480-case sensitivity study](sweep.csv) and [numerical verification](verification.csv). Dimensions describe a proposed patch. The separate molding tool has different dimensions.

## What the screen can establish

A 600 µm tall, linearly tapered needle with a 400 µm base and a 10 µm flat tip has an ideal elastic buckling load of **20.47 mN per GPa of dry modulus**. Assume 37 needles share a 1.85 N load equally. Each then carries 50 mN. A chosen twofold margin requires a dry modulus of at least **4.885 GPa** for this mode alone. If one needle carries 1.5 times the mean, the threshold rises to **7.327 GPa**. Both loads and the twofold target are sensitivity assumptions.

The short, broad geometry limits beam theory. Tip crushing, brittle fracture, shear, tilt, backing flexibility, puncture and skin support can alter the result. The program establishes a conditional stiffness requirement. An experimentally feasible blend or cure remains undetermined.

## Model and independent checks

Let H, B, d and p denote height, base diameter, tip diameter and minimum center spacing. With r = d/B and base second moment I = πB⁴/64, the fixed-free elastic critical force is

    Pcr = E I (r θ / H)²
    θ + atan2(θ r, 1 − r) = π,     π/2 ≤ θ < π

For a straight beam with a fixed base, free tip and axial dead load P, let z measure the lateral distance to the tip load line. At normalized position x from base to tip, the diameter fraction is q = 1 − (1 − r)x. Moment equilibrium gives z″ + λz/q⁴ = 0, with λ = PH²/(E I), z′(0) = 0 and z(1) = 0. For r < 1, the solution proportional to q sin[k(1/r − 1/q)] satisfies the tip condition. With k = √λ/(1 − r), the clamp condition gives sin θ + k cos θ = 0, where θ = √λ/r. The first root gives the force above. For r = 1 this reduces to the cylinder limit π²E I/(4H²).

The program checks this limit and the scaling with modulus and height. It also solves the differential equation independently by fourth-order Runge–Kutta integration and bisection on the residual z(1), starting with z(0) = 1 and z′(0) = 0. For the 10 µm tip, the relative discrepancy decreases from 4.35 × 10⁻⁵ at 256 intervals to 4.78 × 10⁻¹⁰ at 4,096. This checks mathematical consistency. Physical validation requires load measurements.

## Interpreting the sweep

The grid crosses three heights, three bases, six tip diameters, three pitches, five dry moduli, four loads and two peak-to-mean factors. No blend or UV exposure is assigned a modulus. The assumed dry modulus range of 0.1–5 GPa tests the scale of the requirement. Hydrated bulk gel data cannot supply the dry insertion modulus.

- **Buckling.** For a peak load F, the table evaluates Pcr/F and E_min = 2FE/Pcr. The binary flag addresses this one criterion only.
- **Tip contact.** The nominal flat-cap pressure 4F/(πd²) assumes all force passes through the cap. At 50 mN and 10 µm it reaches 637 MPa. Such a high pressure relative to a 1 GPa modulus calls the small-strain assumption into question. Contact redistribution and damage need direct testing.
- **Spacing.** At fixed centers, the dry gap is p − B. Neighboring bases first touch when the wet/dry diameter ratio reaches p/B. For 400 µm bases at 600, 700 and 800 µm pitch the ratios are 1.50, 1.75 and 2.00. Measure swollen pitch if the backing expands. Spacing has no direct effect on isolated-beam buckling. Collective skin deformation remains unmodeled.
- **Tip-dependent load.** [Römgens et al., 2014, §§2.1 and 3.3.2](https://doi.org/10.1016/j.jmbbm.2014.09.015) measured first force drops with single glass needles in excised human skin. The endpoint means were 20 and 167 mN at 5 and 37 µm tip diameters. The last two comparison rows use a straight line between these endpoints solely to test the penalty for blunting. The resulting 43 and 89 mN for 10 and 20 µm tips are illustrative interpolations. The measured events occurred near 160 µm penetration and cannot establish the force required for a MeHA array to reach 350 µm.

Measure dry compression, force to reach the desired insertion depth, actual tip dimensions, wet stability and withdrawal integrity on matched batches at each blend and cure. Compare the lower tail of array failure forces with the upper tail of array insertion forces. Pair those results with measured swelling and levodopa transport for the same design before selecting a formulation.
