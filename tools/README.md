# Supporting tools

Run each script from its own directory in a working copy. The [numerical model](../Model/README.md) has its own environment and can run independently of the document and video tools.

| Folder | How it was used |
|---|---|
| [paper](paper/) | Run `python collect.py` to extract the plotted series from the model CSVs, then `python charts.py` and `python revised.py`. The last step uses python-docx, lxml and Pandoc to build the Word document with editable equations. The supplied art directory includes conceptual figures. |
| [talknotes](talknotes/) | Run `python timing.py` for slide timings, then `python buildnotes.py` with python-docx to build the script from lines.txt. |
| [cad3d](cad3d/) | Run `python build_models.py` with the model environment to reconstruct and check the nominal STEP solids. |
| [cad2d](cad2d/) | Create a DXF subfolder. Run `python cadgen.py` and `python measure.py` with ezdxf, Pillow and Matplotlib for the 2D drawings. |
| [drawings](drawings/) | The PDF sheet generator and checks use ezdxf, ReportLab, pypdf and macOS system fonts. The scripts write to Machine_Drawings. Use the supplied finished drawings for review. |
| [slides/class](slides/class/) | The source deck and assembly scripts use Node, the original authoring environment’s @oai/artifact-tool module and Python with lxml. The [finished PowerPoint](../docs/BioMEMS%20-%20Patch%20Models%20and%20Results.pptx) can be read independently. |

## Other simulations and visualizations

- [Earlier 18-case slab screen](../Model/results/slab_screen/transport.py) regenerates the one-dimensional results and plots archived array pulses. This simplified model has a prescribed inlet and an insulated far face.
- [Water and drug fields](../Video/edit/field.py) generate the candidate dry-start arrays in [startup.npz](../Video/edit/startup.npz). The geometry and animation programs are in [array](../Video/array/), [insertion](../Video/insertion/) and [data](../Video/data/).
- The [video sources](../Video/edit/) document the edit and narration. They assume FFmpeg, macOS fonts, a C++17 compiler and extra media dependencies. Intermediate renders, third-party voice weights and local environments are excluded. Ready-to-play videos and subtitles are in [Video](../Video/).
