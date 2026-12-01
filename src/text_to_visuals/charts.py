"""Render a bar chart of rates with matplotlib."""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .parser import Experiment, Ratio


def _bar_color(pct: float) -> str:
    if pct >= 80:
        return "#34a853"  # green
    if pct >= 50:
        return "#f9ab00"  # amber
    return "#d93025"  # red


def render_bar_chart(
    items: list[Ratio | Experiment],
    out_path: str,
    title: str = "Rates",
) -> str:
    """Render a horizontal bar chart of percentages. Returns the output path."""
    if not items:
        raise ValueError("no items to plot")

    labels = []
    percents = []
    counts = []
    for it in items:
        labels.append(getattr(it, "name", None) or it.label)
        percents.append(it.percent)
        counts.append(f"{it.numerator}/{it.denominator}")

    order = np.argsort(percents)
    labels = [labels[i] for i in order]
    percents = [percents[i] for i in order]
    counts = [counts[i] for i in order]

    fig, ax = plt.subplots(figsize=(8, max(3.5, len(labels) * 0.7 + 1)))
    y = np.arange(len(labels))
    colors = [_bar_color(p) for p in percents]
    bars = ax.barh(y, percents, color=colors, height=0.6)
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlim(0, 105)
    ax.set_xlabel("rate (%)")
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.invert_yaxis()
    ax.grid(axis="x", alpha=0.3)
    ax.set_axisbelow(True)

    for bar, pct, count in zip(bars, percents, counts):
        ax.text(
            bar.get_width() + 1,
            bar.get_y() + bar.get_height() / 2,
            f"{pct:.0f}%  ({count})",
            va="center",
            fontsize=10,
        )

    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out_path
