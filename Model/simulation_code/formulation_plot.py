"""Plot the input challenge and outcomes of a one-dimensional fabrication sweep."""

from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize


_INK = "#172f40"
_MUTED = "#52687a"
_GRID = "#e1e9ee"
_TRACES = ("#315890", "#007e75", "#ad4e32")


def _style_axis(axis):
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["bottom", "left"]].set_color("#b1c2cd")
    axis.tick_params(colors=_MUTED, labelsize=10)
    axis.xaxis.label.set_color(_INK)
    axis.yaxis.label.set_color(_INK)
    title = axis.get_title()
    axis.set_title("")
    axis.set_title(title, loc="left", color=_INK, fontweight="bold", fontsize=14, pad=11)


def _time_axis(axis, minutes, peak_min, return_min):
    axis.set(xlim=(minutes[0], minutes[-1]), ylim=(0, None), xlabel="Time from application (min)")
    axis.grid(axis="y", color=_GRID)
    axis.set_axisbelow(True)
    for marker in (peak_min, return_min):
        if marker is not None:
            axis.axvline(marker, color="#8198a8", linewidth=1, linestyle=(0, (3, 3)))
    _style_axis(axis)


def _metric_map(axis, cases, metric, title, colormap):
    lengths = sorted({case["length_um"] for case in cases})
    diffusivities = sorted({case["diffusivity_m2_s"] for case in cases})
    by_inputs = {(case["length_um"], case["diffusivity_m2_s"]): case[metric] for case in cases}
    values = np.array(
        [[by_inputs.get((length, diffusivity)) for diffusivity in diffusivities] for length in lengths],
        dtype=float,
    ) / 60

    cmap = matplotlib.colormaps[colormap].copy()
    cmap.set_bad("#edf1f4")
    finite = values[np.isfinite(values)]
    minimum, maximum = (min(0, float(finite.min())), float(finite.max())) if finite.size else (0, 1)
    normalize = Normalize(vmin=minimum, vmax=maximum if maximum > minimum else minimum + 1)
    axis.imshow(values, cmap=cmap, norm=normalize, aspect="auto", interpolation="none")
    for y, row in enumerate(values):
        for x, value in enumerate(row):
            if np.isfinite(value):
                brightness = np.dot(cmap(normalize(value))[:3], [0.2126, 0.7152, 0.0722])
                color = "white" if brightness < 0.52 else _INK
                label = f"{value:.1f}"
            else:
                color, label = _MUTED, "—"
            axis.text(x, y, label, ha="center", va="center", color=color, fontsize=11, fontweight="bold")

    axis.set(
        title=title, xlabel="Effective diffusivity (10⁻¹⁰ m²/s)", ylabel="Total gel path (µm)",
        xticks=np.arange(len(diffusivities)), yticks=np.arange(len(lengths)),
        xticklabels=[f"{value / 1e-10:g}" for value in diffusivities],
        yticklabels=[f"{value:g}" for value in lengths],
    )
    axis.set_xticks(np.arange(len(diffusivities) + 1) - 0.5, minor=True)
    axis.set_yticks(np.arange(len(lengths) + 1) - 0.5, minor=True)
    axis.grid(which="minor", color="white", linewidth=1.4)
    _style_axis(axis)
    axis.spines[["bottom", "left"]].set_visible(False)
    axis.tick_params(which="both", length=0)


def save_formulation_summary(
    path: Path,
    time_s: np.ndarray,
    inlet_uM: np.ndarray,
    cases: list[dict],
    *,
    representative_length_um: float,
    representative_delay_s: float,
    inlet_return_s: float | None = None,
) -> None:
    """Save a waveform and geometry/diffusivity maps at one selected startup delay.

    Cases carry the length, diffusivity, and wetting delay as well as the
    current sampled at time_s and the peak-lag and recovery metrics in seconds.
    """
    at_delay = [case for case in cases if case["wetting_delay_s"] == representative_delay_s]
    traces = sorted(
        (case for case in at_delay if case["length_um"] == representative_length_um),
        key=lambda case: case["diffusivity_m2_s"],
    )
    if not traces:
        raise ValueError("The plotted length and wetting delay must be included in the sweep.")
    selected = np.unique(np.linspace(0, len(traces) - 1, min(3, len(traces)), dtype=int))
    minutes = np.asarray(time_s) / 60
    peak_min = minutes[np.argmax(inlet_uM)]
    return_min = None if inlet_return_s is None else inlet_return_s / 60

    figure, axes = plt.subplots(2, 2, figsize=(12.6, 8.4), layout="constrained")
    figure.set_facecolor("white")
    source, signal, lag, recovery = axes.ravel()
    source.fill_between(minutes, inlet_uM, color="#e3edf4")
    source.plot(minutes, inlet_uM, color="#315890", linewidth=2.4)
    source.set(title="Skin-side levodopa input", ylabel="Levodopa (µM)")
    _time_axis(source, minutes, peak_min, return_min)

    delay_min = representative_delay_s / 60
    if delay_min > 0:
        signal.axvspan(0, delay_min, color="#ebe7e0", zorder=0)
    for index, color in zip(selected, _TRACES):
        case = traces[index]
        label = f"{case['diffusivity_m2_s'] / 1e-10:g}"
        signal.plot(minutes, np.asarray(case["current_a"]) * 1e9, color=color, linewidth=2.3, label=label)
    signal.set(title=f"Predicted current at {representative_length_um:g} µm", ylabel="Ideal-sink current (nA)")
    _time_axis(signal, minutes, peak_min, return_min)
    signal.legend(title="D (10⁻¹⁰ m²/s)", loc="upper right", frameon=False)

    _metric_map(lag, at_delay, "peak_lag_s", "Current peak lag (min)", "Blues")
    _metric_map(recovery, at_delay, "recovery_s", "Recovery to 10% of peak (min)", "YlGn")
    figure.suptitle("Levodopa tracking across hydrogel fabrication parameters", fontsize=20, fontweight="bold", color=_INK)
    figure.supxlabel(
        f"Illustrative material properties  ·  {delay_min:g} min wetting delay  ·  Recovery measured after the input returns to baseline",
        fontsize=10, color=_MUTED,
    )
    figure.savefig(path, dpi=175)
    plt.close(figure)
