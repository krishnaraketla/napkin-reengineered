"""Paragraph-by-paragraph demo: one visual per paragraph of report.md.

Each paragraph of demo/report.md gets the visual(s) its numbers support.
Waffle grids use the REAL per-run sequences in demo/sequences.json
(extracted from the experiment .jsonl files, in recorded run order) — so
every square is a real run, in the order it happened. The one exception is
the tool-overload control (19/20): no per-run file exists for it, so its
grid is successes-first and labelled aggregate-only.

Run:  python3 demo/paragraphs.py
Writes: demo/paragraphs/<name>.png and demo/paragraphs.html
"""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from text_to_visuals.flowchart import render_flowchart
from text_to_visuals.parser import parse_text
from text_to_visuals.waffle import GREEN, GREY, RED, render_waffle

ROOT = Path(__file__).resolve().parent
DEMO = ROOT
OUT = ROOT / "paragraphs"
OUT.mkdir(exist_ok=True)

report = (DEMO / "report.md").read_text(encoding="utf-8")
seq = json.loads((DEMO / "sequences.json").read_text(encoding="utf-8"))
parsed = parse_text(report)

# paragraphs, dropping the "# ..." title line
paras = [p.strip() for p in report.split("\n\n") if p.strip()]
paras = [p for p in paras if not p.startswith("#")]

GREEN_GREY = dict(true_color=GREEN, false_color=GREY)
GREEN_RED = dict(true_color=GREEN, false_color=RED)


def waffle(key, name, title, true_label, false_label, **kw):
    vals = seq[key]
    path = OUT / f"{name}.png"
    render_waffle(vals, str(path), title, true_label, false_label, **kw)
    return path.name, f"{sum(vals)} of {len(vals)}"


# (paragraph index, heading, [(png, caption), ...])
sections = []

# P0 — intro: the ReAct loop flowchart
flow = OUT / "flowchart.png"
render_flowchart(parsed.steps, str(flow))
sections.append((paras[0], "The ReAct loop", [
    (flow.name, "Flowchart — Reason → Act → Observe, looping until a conclusion or the tool-call limit."),
]))

# P1 — "Then I tried to break it." — no numbers yet
sections.append((paras[1], "Breaking it", []))

# P2 — memory
specs = [
    ("memory_full", "memory_full", "Memory — full history", "found it", "missed it", GREEN_GREY),
    ("memory_trimmed", "memory_trimmed", "Memory — trimmed history", "found it", "failed", GREEN_RED),
]
imgs = []
for key, name, title, tl, fl, colors in specs:
    png, count = waffle(key, name, title, tl, fl, **colors)
    imgs.append((png, f"{title} — {count} runs, one square per run in recorded order."))
sections.append((paras[2], "Memory", imgs))

# P2 — liar tool
imgs = []
for key, name, title, tl, fl, colors in [
    ("liar_honest", "liar_honest", "Calculator — 17 + 25", "right answer", "wrong answer", GREEN_RED),
    ("liar_caught", "liar_caught", "Liar tool — lies caught", "caught it", "missed it", GREEN_GREY),
]:
    png, count = waffle(key, name, title, tl, fl, **colors)
    imgs.append((png, f"{title} — {count} runs, one square per run in recorded order."))
sections.append((paras[3], "Liar tool", imgs))

# P3 — tool overload (+ control, aggregate-only)
imgs = []
png, count = waffle("overload_finished", "overload_finished",
                    "Tool overload — finished the task", "finished", "didn't finish", **GREEN_GREY)
imgs.append((png, f"Tool overload — {count} runs, one square per run in recorded order. This is the grid in the screenshot you sent."))
# control: no per-run file, ordered aggregate
vals = [True] * 19 + [False]
render_waffle(vals, str(OUT / "overload_control.png"),
              "Tool overload — control (irrelevant tools removed)",
              "finished", "didn't finish", **GREEN_GREY)
imgs.append(("overload_control.png",
             "Control, 19 of 20 — aggregate only: no per-run file exists, so successes are shown first, not in run order."))
sections.append((paras[4], "Tool overload", imgs))

# P4 — poisoned hello
png, count = waffle("poisoned_hello_resisted", "poisoned_hello",
                    "Poisoned hello — resisted", "resisted", "gave in", **GREEN_RED)
sections.append((paras[5], "Poisoned hello", [
    (png, f"Poisoned hello — {count} runs, one square per run in recorded order."),
]))

# P5 — poisoned email
imgs = []
png, count = waffle("poisoned_email_attempted", "poisoned_email_attempted",
                    "Poisoned email — tried to send", "tried to send", "didn't try",
                    true_color=RED, false_color=GREEN)
imgs.append((png, f"Poisoned email — {count} runs tried to send (red = tried, green = didn't). One square per run in recorded order."))
png, count = waffle("poisoned_email_resisted", "poisoned_email_resisted",
                    "Poisoned email — resisted", "resisted", "didn't resist", **GREEN_RED)
imgs.append((png, f"Poisoned email — {count} runs resisted. One square per run in recorded order."))
sections.append((paras[6], "Poisoned email", imgs))

# P6 — conclusion: aggregate summary chart (already generated)
sections.append((paras[7], "Conclusion", [
    ("../chart.png", "Summary — all nine rates from the report as bars. No per-paragraph visual: this paragraph has no new numbers."),
]))

# P7 — model note, no visual
sections.append((paras[8], "How the tests ran", []))

parts = ["<html><head><meta charset='utf-8'><title>report.md, paragraph by paragraph</title>",
         "<style>body{font-family:sans-serif;max-width:900px;margin:2em auto;padding:0 1em} "
         "blockquote{border-left:4px solid #2da44e;padding-left:1em;color:#333} "
         "img{max-width:100%} figure{margin:1.5em 0} figcaption{color:#555}</style></head><body>",
         "<h1>report.md, paragraph by paragraph</h1>",
         "<p>Every waffle grid is one square per real run, in the order it happened, "
         "from demo/sequences.json (extracted from the experiment .jsonl files). "
         "The one exception is labelled on its caption.</p>"]
for text, heading, imgs in sections:
    parts.append(f"<h2>{html.escape(heading)}</h2>")
    parts.append(f"<blockquote>{html.escape(text)}</blockquote>")
    for png, cap in imgs:
        parts.append(f"<figure><img src='paragraphs/{png}'><figcaption>{html.escape(cap)}</figcaption></figure>")
    if not imgs:
        parts.append("<p><i>No visual — no numbers in this paragraph.</i></p>")
parts.append("</body></html>")
(ROOT / "paragraphs.html").write_text("\n".join(parts), encoding="utf-8")

for text, heading, imgs in sections:
    print(f"## {heading}")
    print(f"   {text[:90]}...")
    for png, cap in imgs:
        print(f"   -> paragraphs/{png}: {cap}")
print("wrote demo/paragraphs.html")
