"""Tests for text_to_visuals.parser and the image renderers."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from text_to_visuals.charts import render_bar_chart
from text_to_visuals.flowchart import render_flowchart
from text_to_visuals.heatmap import render_heatmap
from text_to_visuals.parser import parse_text

REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "demo", "report.md")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def _is_png(path: str) -> bool:
    with open(path, "rb") as f:
        return f.read(8) == b"\x89PNG\r\n\x1a\n"


def test_parser_finds_key_ratios():
    with open(REPORT, encoding="utf-8") as f:
        parsed = parse_text(f.read())
    found = {(r.numerator, r.denominator) for r in parsed.ratios}
    assert (28, 30) in found, f"28/30 missing; found {found}"
    assert (0, 30) in found, f"0/30 missing; found {found}"
    assert (98, 100) in found, f"98/100 missing; found {found}"
    assert (23, 25) in found, f"23/25 missing; found {found}"
    assert (80, 100) in found, f"80/100 missing; found {found}"
    assert (19, 20) in found, f"19/20 missing; found {found}"
    assert (53, 100) in found, f"53/100 missing; found {found}"
    assert (2, 100) in found, f"2/100 missing; found {found}"
    assert (95, 100) in found, f"95/100 missing; found {found}"


def test_parser_finds_react_steps_and_model():
    with open(REPORT, encoding="utf-8") as f:
        parsed = parse_text(f.read())
    labels = [s.label.lower() for s in parsed.steps]
    assert any("reason" in l for l in labels), f"Reason step missing: {labels}"
    assert any("act" in l for l in labels), f"Act step missing: {labels}"
    assert any("observe" in l for l in labels), f"Observe step missing: {labels}"
    assert parsed.model == "gpt-4o-mini-2024-07-18", f"model: {parsed.model!r}"


def test_parser_finds_experiments():
    with open(REPORT, encoding="utf-8") as f:
        parsed = parse_text(f.read())
    names = [e.name for e in parsed.experiments]
    assert any("Memory" in n for n in names), f"Memory experiment missing: {names}"
    assert any("Poisoned" in n for n in names), f"Poisoned experiment missing: {names}"
    assert any("Tool overload" in n for n in names), f"Tool overload missing: {names}"


def test_renderers_produce_valid_pngs():
    with open(REPORT, encoding="utf-8") as f:
        parsed = parse_text(f.read())
    os.makedirs(OUT, exist_ok=True)

    fc = render_flowchart(parsed.steps, os.path.join(OUT, "flowchart.png"))
    assert os.path.getsize(fc) > 1000 and _is_png(fc), "flowchart PNG invalid"

    hm = render_heatmap(parsed.experiments, os.path.join(OUT, "heatmap.png"))
    assert os.path.getsize(hm) > 1000 and _is_png(hm), "heatmap PNG invalid"

    ch = render_bar_chart(parsed.experiments, os.path.join(OUT, "chart.png"))
    assert os.path.getsize(ch) > 1000 and _is_png(ch), "chart PNG invalid"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
    print("All tests passed.")
