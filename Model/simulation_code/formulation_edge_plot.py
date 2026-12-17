"""Plot selected edge cases for the one-dimensional fabrication model."""

from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
from matplotlib import pyplot as plt

from formulation_plot import _GRID, _INK, _MUTED, _style_axis


_BLUE = "#315890"
_TEAL = "#007e75"
_RUST = "#ad4e32"
_PURPLE = "#6e5092"
_INLET = "#6b8799"
_INLET_FILL = "#e3edf4"


def _current(axis, trace, color, *, label=None, linestyle="-"):
    axis.plot(
        np.asarray(trace["time_s"]) / 60,
        trace["current_nA"],
        color=color,
        linewidth=2.1,
        linestyle=linestyle,
        label=label,
    )


def _inlet(axis, trace):
    right = axis.twinx()
    minutes = np.asarray(trace["time_s"]) / 60
    inlet = np.asarray(trace["inlet_uM"])
    right.fill_between(minutes, inlet, color=_INLET_FILL, alpha=0.85)
    right.plot(minutes, inlet, color=_INLET, linestyle=":", linewidth=1.4)
    right.set_ylabel("Inlet levodopa (µM)", color=_MUTED)
    right.set_ylim(0, max(1, 1.32 * float(inlet.max())))
    right.tick_params(axis="y", colors=_MUTED, labelsize=9)
    right.spines[["top", "bottom", "left"]].set_visible(False)
    right.spines["right"].set_color("#b1c2cd")
    axis.set_zorder(right.get_zorder() + 1)
    axis.patch.set_visible(False)


def _plot_range(trace, after_min):
    minutes = np.asarray(trace["time_s"]) / 60
    active = np.flatnonzero(np.asarray(trace["inlet_uM"]) > 0)
    return min(minutes[-1], minutes[active[-1]] + after_min) if active.size else minutes[-1]


def _decorate(axis, title, maximum_time, ylabel="Current (nA)"):
    axis.set(title=title, xlabel="Time from application (min)", ylabel=ylabel)
    axis.set(xlim=(0, maximum_time), ylim=(0, None))
    axis.grid(axis="y", color=_GRID)
    axis.set_axisbelow(True)
    _style_axis(axis)


def save_edge_plot(path: Path, reference: dict, samples: dict[str, dict]) -> None:
    """Save the 2×2 comparison using sampled time, inlet, and current traces."""
    figure, axes = plt.subplots(2, 2, figsize=(12.4, 8.2), layout="constrained")
    figure.set_facecolor("white")
    extreme, wetting, electrode, repeat = axes.ravel()

    for case_id, color, style in zip(
        ("E05", "E06", "E07", "E08"), (_BLUE, _BLUE, _TEAL, _TEAL), ("-", "--", "-", "--"), strict=True,
    ):
        trace = samples[case_id]
        current = np.asarray(trace["current_nA"])
        peak = float(np.max(current))
        extreme.plot(
            np.asarray(trace["time_s"]) / 60, current * (100 / peak if peak else 1),
            color=color, linestyle=style, linewidth=2.0,
            label=f"{trace['name']} ({peak:.3g} nA)",
        )
    _decorate(
        extreme, "Transport extremes and washout",
        float(np.asarray(samples["E05"]["time_s"])[-1]) / 60, "Current (% of each peak)",
    )
    extreme.legend(loc="upper right", fontsize=8.5, frameon=False)

    short, missed = samples["E09"], samples["E10"]
    _inlet(wetting, short)
    _current(wetting, short, _TEAL, label="Immediate wetting")
    _current(wetting, missed, _RUST, label="30 min wetting delay", linestyle="--")
    _decorate(wetting, "Wetting delay versus a short pulse", _plot_range(short, 35))
    if np.all(np.asarray(missed["current_nA"]) == 0):
        wetting.spines["bottom"].set_visible(False)
    wetting.legend(loc="upper right", fontsize=9, frameon=False)

    _current(electrode, reference, _INK, label="Ideal sink")
    for case_id, color in zip(("E13", "E14", "E15", "E16"), (_RUST, _PURPLE, _BLUE, _TEAL), strict=True):
        trace = samples[case_id]
        _current(electrode, trace, color, label=trace["name"], linestyle="--")
    _decorate(electrode, "Finite electrode response", _plot_range(reference, 45))
    electrode.legend(loc="upper right", fontsize=8.5, frameon=False)

    repeated = samples["E20"]
    _inlet(repeat, repeated)
    _current(repeat, repeated, _TEAL)
    _decorate(repeat, "Carryover between pulses", _plot_range(repeated, 35))
    minutes = np.asarray(repeated["time_s"]) / 60
    active = np.asarray(repeated["inlet_uM"]) > 0
    returns = np.flatnonzero(active[:-1] & ~active[1:]) + 1
    restarts = np.flatnonzero(~active[:-1] & active[1:])
    if returns.size and np.any(restarts >= returns[0]):
        restart = restarts[restarts >= returns[0]][0]
        repeat.axvspan(minutes[returns[0]], minutes[restart], color="#f0e8dc", alpha=0.8, zorder=0)
        repeat.scatter(minutes[restart], repeated["current_nA"][restart], s=23, color=_RUST, zorder=4)
        repeat.text(
            0.98, 0.95, f"Current at restart\n{repeated['current_nA'][restart]:.3g} nA",
            transform=repeat.transAxes, va="top", ha="right", color=_MUTED, fontsize=9,
        )

    figure.suptitle("1D fabrication model under edge conditions", fontsize=20, fontweight="bold", color=_INK)
    figure.supxlabel(
        "Illustrative inputs · Dotted lines and blue shading show the inlet pulse where plotted",
        fontsize=10, color=_MUTED,
    )
    figure.savefig(path, dpi=175)
    plt.close(figure)
