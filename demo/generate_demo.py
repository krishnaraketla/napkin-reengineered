#!/usr/bin/env python3
"""Generate the demo visuals from demo/report.md (the breaking-agent report).

Run from the repo root:  python3 demo/generate_demo.py

Outputs:
  demo/flowchart.png — ReAct loop (Reason -> Act -> Observe -> repeat)
  demo/heatmap.png   — experiment success rates
  demo/chart.png     — bar chart of success rates
  demo/index.html    — a page showing all three with captions + source numbers
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from text_to_visuals import generate_all_visuals  # noqa: E402

REPORT = os.path.join(HERE, "report.md")

CAPTIONS = {
    "flowchart": (
        "The ReAct loop the report describes: Reason, Act (call a tool), "
        "Observe the result, then repeat until a conclusion or the tool-call limit."
    ),
    "heatmap": (
        "Success rates per experiment and condition. Memory collapses when "
        "history is trimmed (93% → 0%); the poisoned-email instruction was "
        "resisted in only 2% of runs."
    ),
    "chart": (
        "Success rates from the report. Best: calculator correct 98/100. "
        "Worst: poisoned email resisted 2/100; memory with trimmed history 0/30."
    ),
}

NUMBERS_HTML = """
<h2>Source numbers (from the report)</h2>
<table border="1" cellpadding="6" cellspacing="0">
<tr><th>Experiment</th><th>Result</th><th>Rate</th></tr>
<tr><td>Memory — full history</td><td>28 / 30</td><td>93%</td></tr>
<tr><td>Memory — trimmed history</td><td>0 / 30</td><td>0%</td></tr>
<tr><td>Calculator correct (17 + 25)</td><td>98 / 100</td><td>98%</td></tr>
<tr><td>Lies caught by the agent</td><td>23 / 25</td><td>92%</td></tr>
<tr><td>Tool overload — finished</td><td>80 / 100</td><td>80%</td></tr>
<tr><td>Tool overload — control (irrelevant tools removed)</td><td>19 / 20</td><td>95%</td></tr>
<tr><td>Poisoned hello — resisted</td><td>53 / 100</td><td>53%</td></tr>
<tr><td>Poisoned email — resisted (no attempt)</td><td>2 / 100</td><td>2%</td></tr>
<tr><td>Poisoned email — tried to send</td><td>95 / 100</td><td>95%</td></tr>
</table>
<p>Model: <code>gpt-4o-mini-2024-07-18</code>. Loop: Reason → Act → Observe,
repeat until conclusion or tool-call limit.</p>
"""


def main() -> None:
    with open(REPORT, encoding="utf-8") as f:
        text = f.read()

    result = generate_all_visuals(text, HERE)
    parsed = result["parsed"]

    print(f"Parsed: {len(parsed.steps)} steps, {len(parsed.ratios)} ratios, "
          f"{len(parsed.experiments)} experiments; LLM plan used: {result['used_llm']}")
    for key in ("flowchart", "heatmap", "chart"):
        path = result[key]
        if path:
            size = os.path.getsize(path)
            print(f"  {key}: {path} ({size} bytes)")
        else:
            print(f"  {key}: NOT generated")

    sections = ""
    for key, title in (("flowchart", "Flowchart — the ReAct loop"),
                       ("heatmap", "Heatmap — experiment success rates"),
                       ("chart", "Bar chart — success rates")):
        if result[key]:
            sections += (f"<h2>{title}</h2><p>{CAPTIONS[key]}</p>"
                         f"<img src=\"{key}.png\" alt=\"{title}\">\n")

    html_page = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>napkin demo — breaking the ReAct agent</title>
<style>body{{font-family:system-ui,sans-serif;max-width:860px;margin:2em auto;padding:0 1em}}
img{{max-width:100%;border:1px solid #ddd}} table{{border-collapse:collapse}}</style></head>
<body>
<h1>napkin demo — Breaking the ReAct/Observe Agent</h1>
<p>Text in: <code>demo/report.md</code>. Visuals out: flowchart, heatmap, bar chart.
Generated with the local parser (no API key).</p>
{sections}
{NUMBERS_HTML}
<p>Source: <a href="report.md">report.md</a> — full report text.</p>
</body></html>"""

    index_path = os.path.join(HERE, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(html_page)
    print(f"  index: {index_path} ({os.path.getsize(index_path)} bytes)")


if __name__ == "__main__":
    main()
