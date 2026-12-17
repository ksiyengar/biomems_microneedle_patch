"""Build and save the simulation dashboard with ParaView's Python interpreter."""

from argparse import ArgumentParser
from math import dist
from pathlib import Path

from paraview import simple as pv


def show_field(source, view, association, field, title, preset, bounds):
    display = pv.Show(source, view)
    pv.ColorBy(display, (association, field))
    colors = pv.GetColorTransferFunction(field)
    colors.ApplyPreset(preset, True)
    colors.RescaleTransferFunction(*bounds)
    colors.AutomaticRescaleRangeMode = "Never"

    legend = pv.GetScalarBar(colors, view)
    legend.Title = title
    legend.ComponentTitle = ""
    legend.WindowLocation = "Lower Center"
    legend.Orientation = "Horizontal"
    legend.ScalarBarLength = 0.65
    legend.TitleColor = (0.12, 0.15, 0.20)
    legend.LabelColor = (0.12, 0.15, 0.20)
    legend.TitleFontSize = 14
    legend.LabelFontSize = 12
    display.SetScalarBarVisibility(view, True)


def set_camera(view, direction, bounds):
    target = tuple((bounds[i] + bounds[i + 1]) / 2.0 for i in (0, 2, 4))
    diagonal = dist(bounds[::2], bounds[1::2])
    view.UseColorPaletteForBackground = False
    view.Background = (0.955, 0.968, 0.983)
    view.CameraParallelProjection = True
    view.CameraFocalPoint = target
    view.CameraPosition = tuple(
        coordinate - direction[i] * diagonal * 2 for i, coordinate in enumerate(target)
    )
    view.CameraViewUp = (0.0, 0.0, 1.0)
    view.CameraParallelScale = diagonal * 0.65


def build_view(collection, *, save_preview=False):
    """Load a PVD and write its ParaView state beside it."""
    collection = Path(collection).expanduser().resolve(strict=True)
    if pv.GetSources():
        raise RuntimeError("Open a fresh ParaView session before generating the state.")

    needle = pv.PVDReader(registrationName="Microneedle time series", FileName=str(collection))
    needle.UpdatePipeline()
    times = list(needle.TimestepValues)
    if not times:
        raise ValueError(f"No time steps found in {collection}")
    preview_time = times[max(1, (len(times) - 1) // 4)] if len(times) > 1 else times[0]
    scene = pv.GetAnimationScene()
    scene.UpdateAnimationUsingDataTimeSteps()
    scene.AnimationTime = preview_time
    needle.UpdatePipeline(preview_time)

    bounds = needle.GetDataInformation().GetBounds()
    center = tuple((bounds[i] + bounds[i + 1]) / 2.0 for i in (0, 2, 4))
    section = pv.Slice(registrationName="Hydration cross-section", Input=needle)
    section.SliceType = "Plane"
    section.SliceType.Origin = center
    section.SliceType.Normal = (1.0, 0.0, 0.0)

    deformed = pv.WarpByVector(registrationName="Elastic deformation (1×)", Input=needle)
    deformed.Vectors = ["POINTS", "displacement_um"]
    deformed.ScaleFactor = 1.0

    hydration_view = pv.GetActiveViewOrCreate("RenderView")
    layout = pv.GetLayout(hydration_view)
    if layout is None:
        layout = pv.CreateLayout(name="Needle fields")
        pv.AssignViewToLayout(view=hydration_view, layout=layout)
    else:
        pv.RenameLayout("Needle fields", layout)
    layout.SplitHorizontal(0, 0.5)
    stress_view = pv.CreateView("RenderView")
    pv.AssignViewToLayout(view=stress_view, layout=layout, hint=2)

    show_field(
        section, hydration_view, "POINTS", "hydration_fraction",
        "Hydration fraction", "Viridis", (0.0, 1.0),
    )
    stress = needle.CellData["von_mises_kpa"]
    peak_stress = 0.0
    for time_s in times:
        needle.UpdatePipeline(time_s)
        peak_stress = max(peak_stress, stress.GetRange()[1])
    needle.UpdatePipeline(preview_time)
    show_field(
        deformed, stress_view, "CELLS", "von_mises_kpa",
        "Von Mises stress (kPa)", "Inferno", (0.0, max(peak_stress, 1e-9)),
    )
    set_camera(hydration_view, (-1.0, 0.0, 0.0), bounds)
    set_camera(stress_view, (-1.0, 0.45, -0.10), bounds)

    annotation = pv.AnnotateTimeFilter(registrationName="Elapsed time", Input=needle)
    annotation.Format = "Time {time:.0f} s"
    label = pv.Show(annotation, hydration_view)
    label.WindowLocation = "Upper Left Corner"
    label.Color = (0.12, 0.15, 0.20)
    label.FontSize = 15

    master_path = collection.with_name("master.stl")
    if master_path.is_file():
        master = pv.STLReader(registrationName="STEP master geometry", FileNames=[str(master_path)])
        master.UpdatePipeline()
        master_layout = pv.CreateLayout(name="Master geometry")
        master_view = pv.CreateView("RenderView")
        pv.AssignViewToLayout(view=master_view, layout=master_layout)
        master_display = pv.Show(master, master_view)
        master_display.DiffuseColor = (0.32, 0.50, 0.66)
        set_camera(master_view, (-1.0, 1.4, -1.0), master.GetDataInformation().GetBounds())

    scene.AnimationTime = preview_time
    pv.SetActiveView(hydration_view)
    pv.SetActiveSource(section)
    state = collection.with_suffix(".pvsm")
    pv.SaveState(str(state))
    if save_preview:
        pv.RenderAllViews()
        pv.SaveScreenshot(
            str(collection.with_name("paraview_preview.png")), layout, ImageResolution=(1500, 900)
        )
    return state


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "collection", nargs="?", type=Path,
        default=Path(__file__).resolve().parent / "results" / "simulation.pvd",
    )
    parser.add_argument("--preview", action="store_true", help="Save a PNG of the needle views.")
    args = parser.parse_args()
    print(build_view(args.collection, save_preview=args.preview))
