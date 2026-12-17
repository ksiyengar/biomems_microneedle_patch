# 37-needle simulation in ParaView

Open **array_37.pvd**, then click **Apply**. Keep the **frames** folder beside the PVD file. The timeline uses seconds and contains the saved results at 0, 1, 5, 10, 20, 30, 60, 90, 120, 180, and 240 minutes.

## Fields

| ParaView array | Value |
|---|---|
| hydration_fraction | Needle and backing hydration, 0–1 |
| levodopa_uM | Levodopa concentration in the needle and backing cells and at the electrode surface, µM |
| axial_stress_kPa | Mean axial stress in each needle cell, kPa. Compression is negative. |
| axial_displacement_mm | Saved needle edge displacement along the needle axis, mm. The backing and electrode stay at their reference positions. |
| electrode_current_pA_per_tile | Saved Faradaic current magnitude on each electrode tile, pA |
| domain_id | 1 = needles, 2 = backing, 3 = electrode |
| post_id_one_based | 1–37 for needle cells |
| solver_volume_weight_m3 | Original finite-volume cell volume apportioned across its visualization cells, m³ |

Use **Color By** to select a field. For a view of only the needle stress, use **Threshold** with **domain_id** set to **1**. For deformation, use **Warp By Vector** and select **axial_displacement_mm**. A scale factor of **1** shows physical displacement. Use up to **100** to make the small axial motion easier to see. Choose **Surface With Edges** to show the geometry of the export.

## Model scope

Coordinates use millimeters, with each needle root at z = 0 and its tip at z = 1. The 0.2 mm backing extends from z = −0.2 to 0. The modeled dry-start run used a fixed 10 µM inlet.

This package places the archived reduced-array solution on 3D geometry derived from the same STEP-based solver mesh. Each of the 36 axial cells per needle is displayed as 48 wedges carrying the same saved cell value. The circular cross section is tessellated for display. The backing and electrode use the original tile boundaries. The mechanics model supplies one axial displacement component. The dermis contributed to transport but is outside this geometry export.

Source data are in the 37-needle results folder, in **fields.npz**, **run.json**, and **time_series.csv**.
