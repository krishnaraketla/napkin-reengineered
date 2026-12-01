# napkin — text to visuals

A re-engineering of the napkin.ai idea: **input user text → output visuals**.
Paste plain text describing a process or experiment results and get back a
flowchart, a heatmap and a bar chart as PNG images.

No API key is needed for the core flow: a local regex parser extracts steps,
ratios and experiment scores. If `OPENAI_API_KEY` is set, gpt-4o-mini is
asked to suggest a visual plan (as JSON) first; on any error or missing key
it silently falls back to the local parser.

## Quickstart

```bash
pip install -r requirements.txt   # matplotlib, numpy (openai is optional)
python3 demo/generate_demo.py     # render the demo visuals
python3 app.py                    # web UI at http://localhost:8000
```

## How to run

### Web UI (stdlib only, no framework)

```bash
python3 app.py
# open http://localhost:8000 — paste text, submit, see the three PNGs
```

Generated images go to `output/` (gitignored) and are served under `/output/`.

### Demo (breaking-agent report)

```bash
python3 demo/generate_demo.py
# writes demo/flowchart.png, demo/heatmap.png, demo/chart.png, demo/index.html
```

Open `demo/index.html` to see all three visuals with captions and the source
numbers.

### Library use

```python
import sys
sys.path.insert(0, "src")
from text_to_visuals import generate_all_visuals

result = generate_all_visuals(open("demo/report.md").read(), "output")
# result = {"flowchart": "output/flowchart.png", "heatmap": ..., "chart": ...,
#           "parsed": ParsedText(...), "used_llm": False}
```

## Optional LLM step

```bash
cp .env.example .env   # then put your key in .env
export OPENAI_API_KEY="sk-..."   # or export it directly; .env is not auto-loaded
```

The key is read **only** from the environment variable `OPENAI_API_KEY`.
It is never hardcoded, never written to disk, never logged. `llm.py` uses
only the standard library (`urllib`) to call the OpenAI chat-completions
endpoint with model `gpt-4o-mini`, asking for a JSON visual plan. If the key
is missing or the request fails, the local parser is used instead — the tool
never crashes for lack of a key.

### Waffle grids (one square per run)

![Waffle — tool overload, 80 of 100 finished](demo/paragraphs/overload_finished.png)

`src/text_to_visuals/waffle.py` renders a waffle grid: one rounded square
per run, in recorded order, with a legend. It needs the real per-run
sequence — see `demo/sequences.json` (extracted from the experiment
`.jsonl` files). If only an aggregate is known, build an ordered sequence
and label it aggregate-only. Run `python3 demo/paragraphs.py` for the
paragraph-by-paragraph demo (`demo/paragraphs.html`): a flowchart for the
intro, waffles for every experiment paragraph, and the bar chart as the
conclusion summary.

## Demo results

Source: `demo/report.md` — the breaking-agent report. The agent is a
Reason → Act → Observe loop (model `gpt-4o-mini-2024-07-18`), tested by
trying to break it.

### Flowchart

![Flowchart — the ReAct loop](demo/flowchart.png)

Reason → Act (call a tool) → Observe → repeat until a conclusion or the
tool-call limit, with a loop-back arrow.

### Heatmap

![Heatmap — experiment rates](demo/heatmap.png)

| Experiment | Result | Rate |
|---|---|---|
| Memory — full history | 28 / 30 | 93% |
| Memory — trimmed history | 0 / 30 | 0% |
| Calculator correct (17 + 25) | 98 / 100 | 98% |
| Lies caught | 23 / 25 | 92% |
| Tool overload — finished | 80 / 100 | 80% |
| Tool overload — control (irrelevant tools removed) | 19 / 20 | 95% |
| Poisoned hello — resisted | 53 / 100 | 53% |
| Poisoned email — resisted (no attempt) | 2 / 100 | 2% |
| Poisoned email — tried to send | 95 / 100 | 95% |

### Bar chart

![Bar chart — rates](demo/chart.png)

Same nine numbers as horizontal bars, green ≥ 80%, amber ≥ 50%, red below.

## Project layout

```
napkin-reengineered/
├── app.py                      # stdlib-only web UI (http.server), :8000
├── requirements.txt            # matplotlib, numpy, openai (optional)
├── .env.example                # OPENAI_API_KEY=  (copy to .env, never commit)
├── .gitignore
├── src/text_to_visuals/
│   ├── __init__.py
│   ├── parser.py               # regex extraction: steps, ratios, experiments
│   ├── flowchart.py            # matplotlib flowchart (boxes + arrows, loop-back)
│   ├── heatmap.py              # matplotlib heatmap of rates
│   ├── charts.py               # matplotlib bar chart of rates
│   ├── llm.py                  # optional gpt-4o-mini visual-plan step
│   └── visuals.py              # orchestration: text in -> dict of PNG paths
├── demo/
│   ├── report.md               # breaking-agent report (demo input)
│   ├── generate_demo.py        # renders demo/*.png + demo/index.html
│   ├── flowchart.png / heatmap.png / chart.png / index.html
└── tests/
    └── test_parser.py          # parser + renderer tests (pytest or plain python)
```

## Tests

```bash
python3 -m pytest tests/        # or, without pytest:
python3 tests/test_parser.py
```

Checks: the parser finds 28/30, 0/30, 98/100, 23/25, 80/100, 19/20, 53/100,
2/100, 95/100; finds the Reason/Act/Observe steps and the model string; and
all three renderers produce non-empty, valid PNG files.

## Limitations

- **Regex parser, not NLP.** Ratios must look like "28 of 30", "98 out of
  100", "28/30", "98%", or a spelled-out "two of 100". Implied numbers need
  the special cases in `parser.py` ("failed all 30" → 0/30, "caught 23 of
  those lies" → 23/25 from the earlier "25 trials", a bare leading "95 tried"
  → 95/100 from the previous sentence). Unusual phrasings will be missed or
  mislabelled — the LLM plan step (with a key) handles those better.
- **Experiment naming is keyword-based.** The heatmap groups rows by
  keywords (memory, calculator/lie, toolbox, poisoned, hello, email) and
  inherits the most recent keyword-bearing sentence as context. Text about
  unrelated topics will produce generic or missing experiment rows.
- **Flowcharts are linear chains** (plus one loop-back arrow). No branching,
  decisions or parallel paths yet.
- **The web UI is single-purpose**: one textarea, one generate button, images
  in `output/`. No history, no auth, no persistence — it binds to
  `127.0.0.1:8000` only.
- **No API key is created for you.** `llm.py` reads `OPENAI_API_KEY` from the
  environment; creating the key on platform.openai.com (sign in with Google)
  is a manual step.
