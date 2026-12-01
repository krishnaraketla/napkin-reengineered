"""Orchestration: text in -> dict of generated PNG paths.

Pipeline:
1. Parse the text locally (regex parser — always works, no key needed).
2. If ``OPENAI_API_KEY`` is set, ask gpt-4o-mini for a visual plan and use
   its steps / items when they look sane; otherwise keep the local parse.
3. Render flowchart.png, heatmap.png and chart.png into ``out_dir``.
"""

from __future__ import annotations

import os

from .charts import render_bar_chart
from .flowchart import render_flowchart
from .heatmap import render_heatmap
from .llm import suggest_visual_plan
from .parser import Experiment, Ratio, Step, parse_text


def _plan_to_parsed(plan: dict, fallback) -> tuple[list[Step], list, list[Experiment]]:
    """Merge an LLM plan into parsed structures; fall back per-section."""
    steps = fallback.steps
    chart_items = list(fallback.experiments) or list(fallback.ratios)
    experiments = fallback.experiments

    raw_steps = plan.get("flowchart_steps") or []
    parsed_steps = []
    for s in raw_steps:
        if isinstance(s, dict) and s.get("label"):
            parsed_steps.append(Step(label=str(s["label"])[:80],
                                     detail=str(s.get("detail", ""))[:120]))
    if 2 <= len(parsed_steps) <= 8:
        steps = parsed_steps

    raw_items = plan.get("chart_items") or []
    parsed_items = []
    for it in raw_items:
        if isinstance(it, dict) and it.get("label"):
            try:
                parsed_items.append(Ratio(label=str(it["label"])[:60],
                                          numerator=int(it["numerator"]),
                                          denominator=int(it["denominator"])))
            except (KeyError, TypeError, ValueError):
                continue
    if parsed_items:
        chart_items = parsed_items

    raw_rows = plan.get("heatmap_rows") or []
    parsed_rows = []
    for r in raw_rows:
        if isinstance(r, dict) and r.get("name"):
            try:
                parsed_rows.append(Experiment(name=str(r["name"])[:60],
                                             label=str(r.get("name", ""))[:60],
                                             numerator=int(r["numerator"]),
                                             denominator=int(r["denominator"])))
            except (KeyError, TypeError, ValueError):
                continue
    if parsed_rows:
        experiments = parsed_rows

    return steps, chart_items, experiments


def generate_all_visuals(text: str, out_dir: str) -> dict:
    """Generate flowchart, heatmap and chart PNGs from ``text``.

    Returns a dict with keys ``flowchart``, ``heatmap``, ``chart`` (paths,
    or None when that visual could not be built), plus ``parsed`` (the
    :class:`ParsedText`) and ``used_llm`` (bool).
    """
    os.makedirs(out_dir, exist_ok=True)
    parsed = parse_text(text)

    used_llm = False
    steps, chart_items, experiments = parsed.steps, None, parsed.experiments
    chart_items = list(parsed.experiments) or list(parsed.ratios)

    plan = suggest_visual_plan(text)
    if plan:
        steps, chart_items, experiments = _plan_to_parsed(plan, parsed)
        used_llm = True

    result: dict = {"parsed": parsed, "used_llm": used_llm,
                    "flowchart": None, "heatmap": None, "chart": None}

    if steps:
        result["flowchart"] = render_flowchart(
            steps, os.path.join(out_dir, "flowchart.png"),
            title="Flowchart — process from text",
        )

    if experiments:
        result["heatmap"] = render_heatmap(
            experiments, os.path.join(out_dir, "heatmap.png"),
            title="Experiment rates (%)",
        )

    if chart_items:
        result["chart"] = render_bar_chart(
            chart_items, os.path.join(out_dir, "chart.png"),
            title="Rates",
        )

    return result
