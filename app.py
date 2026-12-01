#!/usr/bin/env python3
"""Tiny stdlib-only web UI for text_to_visuals.

Run:  python3 app.py
Then open http://localhost:8000 — paste text, submit, and see the
flowchart / heatmap / chart PNGs on the results page.

No third-party web framework: plain http.server. Generated images live in
``output/`` (gitignored) and are served under /output/.
"""

from __future__ import annotations

import html
import os
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from text_to_visuals import generate_all_visuals  # noqa: E402

HOST = "127.0.0.1"
PORT = 8000
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")

FORM_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>napkin — text to visuals</title>
<style>
body{font-family:system-ui,sans-serif;max-width:760px;margin:2em auto;padding:0 1em}
textarea{width:100%;height:220px;font:14px/1.5 monospace}
button{padding:.6em 1.4em;font-size:16px;cursor:pointer}
.note{color:#555;font-size:14px}
</style></head><body>
<h1>napkin — text to visuals</h1>
<p class="note">Paste text describing a process or experiment results.
You get a flowchart, a heatmap and a bar chart back.
No API key needed for the local parser; set <code>OPENAI_API_KEY</code> to
let gpt-4o-mini suggest the visual plan.</p>
<form method="post" action="/generate">
<textarea name="text" placeholder="Paste your text here…"></textarea><br><br>
<button type="submit">Generate visuals</button>
</form>
<p class="note">Demo: the breaking-agent report is in <code>demo/report.md</code> —
run <code>python3 demo/generate_demo.py</code> to render its visuals.</p>
</body></html>"""

RESULT_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>napkin — results</title>
<style>
body{font-family:system-ui,sans-serif;max-width:860px;margin:2em auto;padding:0 1em}
img{max-width:100%;border:1px solid #ddd;margin:.5em 0}
.missing{color:#a00}
</style></head><body>
<h1>Your visuals</h1>
<p>{llm_note}</p>
<p>Parsed: {n_steps} flowchart steps, {n_ratios} ratios, {n_exp} experiments.</p>
{sections}
<p><a href="/">← Back</a></p>
</body></html>"""


def _section(title: str, rel_path: str | None) -> str:
    if rel_path:
        return f"<h2>{title}</h2><img src=\"/{rel_path}\" alt=\"{title}\">"
    return f"<h2>{title}</h2><p class=\"missing\">Not generated — no data found in the text for this visual.</p>"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # keep stdout quiet
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _send_html(self, body: str, status: int = 200) -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send_html(FORM_HTML)
            return
        if self.path.startswith("/output/"):
            name = os.path.basename(self.path)
            path = os.path.join(OUTPUT_DIR, name)
            if os.path.isfile(path) and name.endswith(".png"):
                with open(path, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
        self.send_error(404, "Not found")

    def do_POST(self):
        if self.path != "/generate":
            self.send_error(404, "Not found")
            return
        length = int(self.headers.get("Content-Length", 0) or 0)
        body = self.rfile.read(length).decode("utf-8", "replace")
        fields = urllib.parse.parse_qs(body)
        text = (fields.get("text") or [""])[0].strip()
        if not text:
            self._send_html("<p>No text given.</p><p><a href=\"/\">← Back</a></p>", 400)
            return
        result = generate_all_visuals(text, OUTPUT_DIR)
        parsed = result["parsed"]
        sections = "".join([
            _section("Flowchart", "output/flowchart.png" if result["flowchart"] else None),
            _section("Heatmap", "output/heatmap.png" if result["heatmap"] else None),
            _section("Bar chart", "output/chart.png" if result["chart"] else None),
        ])
        llm_note = ("Visual plan suggested by gpt-4o-mini (OPENAI_API_KEY was set)."
                    if result["used_llm"] else
                    "Local parser used (no OPENAI_API_KEY — set it to let gpt-4o-mini suggest the plan).")
        page = (RESULT_HTML
                .replace("{llm_note}", html.escape(llm_note))
                .replace("{n_steps}", str(len(parsed.steps)))
                .replace("{n_ratios}", str(len(parsed.ratios)))
                .replace("{n_exp}", str(len(parsed.experiments)))
                .replace("{sections}", sections))
        self._send_html(page)


def main() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"napkin running at http://{HOST}:{PORT}  (Ctrl-C to stop)")
    print("No API key needed — the local parser works offline. "
          "Set OPENAI_API_KEY to enable the LLM plan step.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping.")
        server.shutdown()


if __name__ == "__main__":
    main()
