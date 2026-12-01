"""Optional LLM step: ask gpt-4o-mini to suggest a visual plan as JSON.

This module is fully optional. The key is read ONLY from the environment
variable ``OPENAI_API_KEY`` — it is never hardcoded, never written to disk,
and never logged. If the key is missing, the ``openai`` package is missing,
or any request fails, the caller gets ``None`` and falls back to the local
regex parser. Nothing here ever raises for a missing key.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

MODEL = "gpt-4o-mini"
API_URL = "https://api.openai.com/v1/chat/completions"
TIMEOUT_SECONDS = 20

SYSTEM_PROMPT = (
    "You turn plain text into a plan for visuals. Reply with JSON only, "
    "no markdown fences, in this shape:\n"
    '{"flowchart_steps": [{"label": "...", "detail": "..."}], '
    '"chart_items": [{"label": "...", "numerator": 28, "denominator": 30}], '
    '"heatmap_rows": [{"name": "...", "numerator": 28, "denominator": 30}]}\n'
    "flowchart_steps: the process described, in order, max 8 steps. "
    "chart_items: every success ratio in the text, with a short label. "
    "heatmap_rows: one row per experiment/condition, e.g. 'Memory (full history)' "
    "vs 'Memory (trimmed history)'. Use only numbers actually in the text."
)


def get_api_key() -> str | None:
    """Read the key from the environment only. Returns None if unset."""
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    return key or None


def suggest_visual_plan(text: str) -> dict | None:
    """Ask the LLM for a visual plan. Returns None on any failure.

    Uses only the standard library (urllib) so the ``openai`` package is
    not required. Never raises.
    """
    key = get_api_key()
    if not key or not text.strip():
        return None

    payload = json.dumps(
        {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text[:6000]},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        API_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"]
        plan = json.loads(content)
        if not isinstance(plan, dict):
            return None
        return plan
    except (urllib.error.URLError, urllib.error.HTTPError, KeyError, IndexError,
            json.JSONDecodeError, ValueError, TimeoutError, OSError):
        return None
