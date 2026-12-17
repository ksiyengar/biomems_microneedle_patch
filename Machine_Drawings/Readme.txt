BioMEMS microneedle array    /    Revision A    /    Design review

Open BioMEMS_Machine_Drawings.pdf for all three A3 landscape sheets.
Use actual size at 100% for the annotated print scales. Use the stated
dimensions for design. The individual PDF sheets match the compiled set.

BM-01   Original positive master from pdms_master_mold.step, unchanged.
BM-02   Simulated baseline with a 0.600 mm needle and 0.100 mm backing.
BM-03   Simulated candidate with a 0.500 mm needle and 0.100 mm backing.

The master and the two simulated gel geometries differ in size. Casting from
the supplied positive master at its present scale would not reproduce either
simulated patch. The two gel models use the same 37-position row pattern and
6.600 mm square outline. The simulation rescales the spacing to 0.700 mm and
sets needle dimensions independently. The 0.200 mm backing is a separate
startup comparison. The two patch sheets show the 0.100 mm cases.

All geometry is nominal and in millimeters. Material grade, dimensional
tolerances, surface finish, mold compensation and swelling allowances are
unspecified. This package describes geometry for design review. Fabrication
requires a separate manufacturing specification.

STEP files contain the master and two reconstructed solids. DXF files have
1:1 main views in model space, a separate 5x profile detail, and an A3
plot layout. The enlarged detail dimensions report actual sizes.
The rear outlines coincide with the front in both elevations.

The array coordinate file measures X rightward and Y upward from the
lower-left corner of the plan. STEP uses X to the right, negative Z into
the plan and positive Y along the post. Root Y is the plate or backing
thickness. Positions are ordered from the bottom row up and left to right.

Sources in the local project
Model/simulation_references/pdms_master_mold.step
Model/simulation_code/array_geometry.py
Model/simulation_code/simulate_array_enzyme.py
Model/simulation_code/window.py
Model/simulation_code/candidate.py
Model/results/startup/cases.csv
Model/results/candidate/startup.csv
