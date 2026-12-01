"""Render a flowchart (boxes + arrows) as PNG/SVG with matplotlib.

Draws the step list from :mod:`text_to_visuals.parser` as a vertical chain
of rounded boxes with arrows. If the last step mentions repeating / a loop,
a return arrow is drawn from the last box back to the first step, showing
the cycle.
"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from .parser import Step

BOX_W = 0.62
BOX_H = 0.16
GAP = 0.14
X_CENTER = 0.5


def _is_loop_step(step: Step) -> bool:
    return any(
        w in step.label.lower() or w in step.detail.lower()
        for w in ("repeat", "loop", "until", "again")
    )


def render_flowchart(steps: list[Step], out_path: str, title: str = "Flowchart") -> str:
    """Render ``steps`` as a flowchart image. Returns the output path."""
    if not steps:
        steps = [Step("Start"), Step("End")]

    n = len(steps)
    height = n * (BOX_H + GAP) + 0.25
    fig, ax = plt.subplots(figsize=(7, max(3.5, height * 3.2)))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, height)
    ax.axis("off")
    ax.set_title(title, fontsize=14, fontweight="bold", pad=14)

    y_tops: list[float] = []
    for i, step in enumerate(steps):
        y_top = height - 0.15 - i * (BOX_H + GAP)
        y_tops.append(y_top)
        y = y_top - BOX_H
        box = FancyBboxPatch(
            (X_CENTER - BOX_W / 2, y),
            BOX_W,
            BOX_H,
            boxstyle="round,pad=0.015,rounding_size=0.02",
            facecolor="#e8f0fe",
            edgecolor="#1a73e8",
            linewidth=1.5,
        )
        ax.add_patch(box)
        label = step.label
        if step.detail:
            label = f"{step.label}\n{step.detail}"
        ax.text(
            X_CENTER,
            y + BOX_H / 2,
            label,
            ha="center",
            va="center",
            fontsize=10,
            wrap=True,
        )

    # Downward arrows between consecutive boxes.
    for i in range(n - 1):
        y_from = y_tops[i] - BOX_H
        y_to = y_tops[i + 1]
        arrow = FancyArrowPatch(
            (X_CENTER, y_from),
            (X_CENTER, y_to),
            arrowstyle="-|>",
            mutation_scale=14,
            color="#1a73e8",
            linewidth=1.5,
        )
        ax.add_patch(arrow)

    # Loop-back arrow when the last step repeats / loops.
    if n >= 2 and _is_loop_step(steps[-1]):
        y_last = y_tops[-1] - BOX_H / 2
        y_first = y_tops[0] - BOX_H / 2
        x_edge = X_CENTER - BOX_W / 2
        x_left = x_edge - 0.16
        # Polyline: out of the last box's left edge, up, then arrow into
        # the first box's left edge.
        ax.plot(
            [x_edge, x_left, x_left],
            [y_last, y_last, y_first],
            color="#d93025",
            linewidth=1.5,
        )
        arrow = FancyArrowPatch(
            (x_left, y_first),
            (x_edge, y_first),
            arrowstyle="-|>",
            mutation_scale=14,
            color="#d93025",
            linewidth=1.5,
        )
        ax.add_patch(arrow)
        ax.text(
            x_left - 0.01,
            (y_last + y_first) / 2,
            "repeat",
            ha="right",
            va="center",
            fontsize=9,
            color="#d93025",
            rotation=90,
        )

    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out_path
