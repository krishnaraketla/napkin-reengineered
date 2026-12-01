"""Waffle-grid renderer: one rounded square per run, in recorded order.

This is the visual in the screenshot the user shared: green squares for
one outcome, grey/red for the other, with a legend underneath. Unlike the
bar chart / heatmap, which only show aggregates, a waffle shows every
single run — so the caller must pass the real per-run sequence (e.g. from
``data/sequences.json``, extracted from the experiment .jsonl files in
recorded run order). If only an aggregate like "80 of 100" is known, the
caller should build an ordered sequence (successes first) and say so in
the title/caption — never pretend an ordered grid is real run order.
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

GREEN = "#2da44e"
GREY = "#d0d7de"
RED = "#cf222e"
AMBER = "#e3b341"


def _cols_for(n: int) -> int:
    if n <= 20:
        return 10
    if n <= 30:
        return 10
    return 15


def render_waffle(values, out_path, title, true_label, false_label,
                  true_color=GREEN, false_color=GREY, cols=None):
    """Render one square per value in ``values`` (True/False, run order).

    Returns out_path. ``true_label``/``false_label`` name the two colours
    in the legend, e.g. ("finished", "didn't finish").
    """
    values = [bool(v) for v in values]
    n = len(values)
    if n == 0:
        raise ValueError("render_waffle needs at least one value")
    cols = cols or _cols_for(n)
    rows = (n + cols - 1) // cols

    fig, ax = plt.subplots(figsize=(max(6.0, cols * 0.62), 1.6 + rows * 0.62))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.set_xlim(-0.6, cols - 0.4)
    ax.set_ylim(-1.9, rows - 0.1)
    ax.set_aspect("equal")
    ax.axis("off")

    # faint grid background, like the reference image
    for x in range(cols + 1):
        ax.axvline(x - 0.5, color="#eef1f4", linewidth=1, zorder=0)
    for y in range(rows + 1):
        ax.axhline(y - 0.5, color="#eef1f4", linewidth=1, zorder=0)

    for i, v in enumerate(values):
        r, c = divmod(i, cols)
        y = rows - 1 - r  # first run top-left
        color = true_color if v else false_color
        box = FancyBboxPatch((c - 0.42, y - 0.42), 0.84, 0.84,
                             boxstyle="round,pad=0,rounding_size=0.14",
                             linewidth=0, facecolor=color, zorder=2)
        ax.add_patch(box)

    n_true = sum(values)
    ax.set_title(f"{title}\n{n_true} of {n} — {true_label}",
                 fontsize=13, fontweight="bold", pad=12, loc="left")

    # legend, centred under the grid
    for j, (color, label) in enumerate([(true_color, true_label),
                                        (false_color, false_label)]):
        x = cols * 0.5 - 1.6 + j * 3.2
        ax.add_patch(FancyBboxPatch((x - 0.5, -1.55), 0.42, 0.42,
                                    boxstyle="round,pad=0,rounding_size=0.08",
                                    linewidth=0, facecolor=color))
        ax.text(x + 0.05, -1.34, label, fontsize=12, va="center", ha="left")

    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out_path
