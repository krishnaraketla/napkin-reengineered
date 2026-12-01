"""Render a heatmap of experiment rates with matplotlib.

Rows are experiments, columns are conditions (e.g. treatment vs control).
Values are success percentages, annotated in each cell.
"""

from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .parser import Experiment


def build_heatmap_matrix(experiments: list[Experiment]):
    """Group experiments into rows (base name) x columns (condition).

    Returns (row_labels, col_labels, matrix) where matrix is percentages
    (0-100), NaN where a cell has no data.
    """
    rows: dict[str, dict[str, float]] = {}
    for exp in experiments:
        # Split "Memory (full history)" -> row "Memory", col "full history".
        if "(" in exp.name and exp.name.endswith(")"):
            row, col = exp.name.rsplit("(", 1)
            row = row.strip()
            col = col[:-1].strip()
        else:
            row, col = exp.name, "result"
        rows.setdefault(row, {})[col] = exp.percent

    row_labels = sorted(rows)
    col_labels: list[str] = []
    for row in row_labels:
        for col in rows[row]:
            if col not in col_labels:
                col_labels.append(col)
    # Put the plain "result" column first, then the rest alphabetically.
    col_labels.sort(key=lambda c: (c != "result", c))

    matrix = np.full((len(row_labels), len(col_labels)), np.nan)
    for i, row in enumerate(row_labels):
        for j, col in enumerate(col_labels):
            if col in rows[row]:
                matrix[i, j] = rows[row][col]
    return row_labels, col_labels, matrix


def render_heatmap(
    experiments: list[Experiment],
    out_path: str,
    title: str = "Experiment rates (%)",
) -> str:
    """Render ``experiments`` as a heatmap image. Returns the output path."""
    if not experiments:
        raise ValueError("no experiments to plot")

    row_labels, col_labels, matrix = build_heatmap_matrix(experiments)

    fig, ax = plt.subplots(figsize=(max(5, len(col_labels) * 2.2), max(3.5, len(row_labels) * 0.9 + 1)))
    cmap = plt.cm.RdYlGn
    masked = np.ma.masked_invalid(matrix)
    im = ax.imshow(masked, cmap=cmap, vmin=0, vmax=100)

    ax.set_xticks(range(len(col_labels)))
    ax.set_xticklabels(col_labels)
    ax.set_yticks(range(len(row_labels)))
    ax.set_yticklabels(row_labels)
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right")

    for i in range(len(row_labels)):
        for j in range(len(col_labels)):
            val = matrix[i, j]
            if np.isnan(val):
                ax.text(j, i, "—", ha="center", va="center", color="#888888")
            else:
                color = "white" if val < 35 or val > 75 else "black"
                ax.text(j, i, f"{val:.0f}%", ha="center", va="center",
                        fontsize=11, fontweight="bold", color=color)

    fig.colorbar(im, ax=ax, label="rate (%)", shrink=0.8)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out_path
