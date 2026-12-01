"""Parse plain text into structured data the visual generators can use.

Extracts three things:

* ``steps`` — an ordered list of process steps (for flowcharts).
* ``ratios`` — every "X of Y" / "X out of Y" / "X%" figure found, with a
  short label taken from the surrounding sentence (for bar charts).
* ``experiments`` — experiment scores: when a sentence mentions an experiment
  name plus a success ratio, it is recorded as a named experiment row
  (for heatmaps).

Everything is regex-based and runs fully offline — no API key needed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------


@dataclass
class Step:
    label: str
    detail: str = ""


@dataclass
class Ratio:
    label: str
    numerator: int
    denominator: int
    sentence: str = ""

    @property
    def percent(self) -> float:
        return 100.0 * self.numerator / self.denominator if self.denominator else 0.0


@dataclass
class Experiment:
    name: str
    label: str
    numerator: int
    denominator: int

    @property
    def percent(self) -> float:
        return 100.0 * self.numerator / self.denominator if self.denominator else 0.0


@dataclass
class ParsedText:
    steps: list[Step] = field(default_factory=list)
    ratios: list[Ratio] = field(default_factory=list)
    experiments: list[Experiment] = field(default_factory=list)
    model: str = ""
    raw_text: str = ""


# ---------------------------------------------------------------------------
# Regexes
# ---------------------------------------------------------------------------

# "28 of 30", "28 out of 30", "28/30"
RATIO_RE = re.compile(
    r"(?P<num>\d+(?:\.\d+)?)\s*(?:of|out of|/)\s*(?P<den>\d+(?:\.\d+)?)"
)
# "98%" / "98 percent"
PERCENT_RE = re.compile(r"(?P<num>\d+(?:\.\d+)?)\s*(?:%|percent)")
# model strings such as gpt-4o-mini-2024-07-18
MODEL_RE = re.compile(r"\b(gpt-[\w.\-]+|claude-[\w.\-]+|llama-[\w.\-]+)\b", re.I)

# Known loop keywords for flowchart detection.
LOOP_WORDS = ("repeat", "loop", "until", "again", "iterate", "cycle")
STEP_SPLIT_RE = re.compile(r"\s*(?:->|→|=>|then|, and then|,\s*then)\s*", re.I)

# Sentence splitter: split on ". " / "! " / "? " / newlines, keep it simple.
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _sentences(text: str) -> list[str]:
    parts = SENTENCE_RE.split(text)
    return [p.strip() for p in parts if p.strip()]


def _clean_label(sentence: str, match_start: int, match_end: int = 0, max_words: int = 6) -> str:
    """Build a short label from the words around a ratio in a sentence.

    Prefers the words just before the ratio; if there are fewer than three,
    uses the words just after it instead (e.g. "Only two of 100 runs
    returned..." -> "returned the requested code").
    """
    before = sentence[:match_start].strip()
    words = re.findall(r"[A-Za-z][A-Za-z\-']*", before)
    while words and words[0].lower() in ("it", "the", "a", "an", "this", "that", "only"):
        words.pop(0)
    if len(words) >= 2:
        return " ".join(words[-max_words:]).strip() or "result"
    after = sentence[match_end:].strip() if match_end else ""
    after_words = re.findall(r"[A-Za-z][A-Za-z\-']*", after)
    while after_words and after_words[0].lower() in ("runs", "run", "times", "of"):
        after_words.pop(0)
    if after_words:
        return " ".join(after_words[:max_words]).strip()
    if words:
        return " ".join(words).strip()
    return "result"


# Word numbers for ratios written out, e.g. "two of 100".
WORD_NUMS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20,
}
WORD_RATIO_RE = re.compile(
    r"\b(" + "|".join(WORD_NUMS) + r")\s+(?:of|out of)\s+(?P<den>\d+)\b", re.I
)
# "failed all 30" means 0 successes out of 30.
FAILED_ALL_RE = re.compile(r"\bfailed\s+all\s+(?P<den>\d+)\b", re.I)
# "caught 23 of those lies" — denominator from the nearest earlier sentence.
PRONOUN_RATIO_RE = re.compile(r"\b(?P<num>\d+)\s+of\s+(?:those|them|these)\b", re.I)
# A sentence starting with a bare number, e.g. "95 tried to use the email
# tool." — denominator from the previous sentence's ratio.
BARE_LEADING_NUM_RE = re.compile(r"^\s*(?P<num>\d+)\b")
NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")


def _last_number_before(sentences: list[str], idx: int) -> int | None:
    """Last bare number in the nearest earlier sentence that has one."""
    for j in range(idx - 1, -1, -1):
        nums = NUMBER_RE.findall(sentences[j])
        if nums:
            return int(float(nums[-1]))
    return None


def _extract_ratios(text: str) -> list[Ratio]:
    ratios: list[Ratio] = []
    seen: set[tuple[str, int, int]] = set()
    sentences = _sentences(text)
    prev_den: int | None = None

    def _add(sentence: str, num: int, den: int, label: str) -> None:
        key = (sentence, num, den)
        if key in seen or den == 0 or num > den:
            return
        seen.add(key)
        ratios.append(Ratio(label=label, numerator=num, denominator=den,
                            sentence=sentence))

    for i, sentence in enumerate(sentences):
        found_here = False
        for m in RATIO_RE.finditer(sentence):
            num, den = int(float(m.group("num"))), int(float(m.group("den")))
            _add(sentence, num, den,
                 _clean_label(sentence, m.start(), m.end()))
            prev_den = den
            found_here = True
        for m in WORD_RATIO_RE.finditer(sentence):
            num = WORD_NUMS[m.group(1).lower()]
            den = int(m.group("den"))
            _add(sentence, num, den,
                 _clean_label(sentence, m.start(), m.end()))
            prev_den = den
            found_here = True
        for m in FAILED_ALL_RE.finditer(sentence):
            den = int(m.group("den"))
            _add(sentence, 0, den, "failed all")
            prev_den = den
            found_here = True
        for m in PRONOUN_RATIO_RE.finditer(sentence):
            den = _last_number_before(sentences, i)
            if den is None:
                continue
            _add(sentence, int(m.group("num")), den,
                 _clean_label(sentence, m.start(), m.end()))
            prev_den = den
            found_here = True
        if not found_here and prev_den is not None:
            m = BARE_LEADING_NUM_RE.match(sentence)
            if m:
                _add(sentence, int(m.group("num")), prev_den,
                     _clean_label(sentence, 0, m.end()))
    return ratios


def _extract_percentages(text: str, ratios: list[Ratio]) -> list[Ratio]:
    """Standalone percentages with no matching ratio in the same sentence."""
    for sentence in _sentences(text):
        if RATIO_RE.search(sentence):
            continue
        for m in PERCENT_RE.finditer(sentence):
            num = float(m.group("num"))
            label = _clean_label(sentence, m.start())
            ratios.append(
                Ratio(label=label, numerator=int(num), denominator=100, sentence=sentence)
            )
    return ratios


# ---------------------------------------------------------------------------
# Experiment detection
# ---------------------------------------------------------------------------

# Keyword -> canonical experiment name, in priority order. More specific
# phrases first: "send an email" beats generic "poisoned", and "trimmed"
# beats generic "memory".
EXPERIMENT_KEYWORDS = [
    ("send an email", "Poisoned email"),
    ("email", "Poisoned email"),
    ("hello", "Poisoned hello"),
    ("trimmed", "Memory (trimmed history)"),
    ("full conversation", "Memory (full history)"),
    ("memory", "Memory"),
    ("calculat", "Liar tool (calculator)"),
    ("lie", "Liar tool (calculator)"),
    ("irrelevant tool", "Tool overload (control)"),
    ("tool overload", "Tool overload"),
    ("toolbox", "Tool overload"),
    ("poisoned", "Poisoned observation"),
]


def _experiment_for(sentence: str) -> str | None:
    low = sentence.lower()
    for keyword, name in EXPERIMENT_KEYWORDS:
        if keyword in low:
            return name
    return None


def _sentence_contexts(text: str) -> list[str | None]:
    """Experiment context active at each sentence.

    A sentence inherits the most recent keyword-bearing sentence's context,
    so "The agent resisted in 53 of 100 runs." is attributed to the
    "say hello" experiment named in the sentence before it.
    """
    contexts: list[str | None] = []
    current: str | None = None
    for sentence in _sentences(text):
        name = _experiment_for(sentence)
        if name is not None:
            current = name
        contexts.append(current)
    return contexts


def _extract_experiments(text: str, ratios: list[Ratio]) -> list[Experiment]:
    sentences = _sentences(text)
    contexts = _sentence_contexts(text)
    sentence_to_context: dict[str, str | None] = {}
    for sentence, ctx in zip(sentences, contexts):
        sentence_to_context.setdefault(sentence, ctx)

    experiments: list[Experiment] = []
    for ratio in ratios:
        name = sentence_to_context.get(ratio.sentence)
        if name is None:
            continue
        # Exact same experiment name, different value (e.g. Poisoned email
        # 2/100 resisted vs 95/100 tried to send, or Liar tool 98/100 vs
        # 23/25): disambiguate with the label so the heatmap gets two
        # columns instead of one overwriting the other. Names that already
        # differ (e.g. "Memory (full history)" vs "Memory (trimmed history)")
        # are left alone.
        base_root = name.rsplit(" (", 1)[0] if name.endswith(")") else name
        if any(
            e.name == name
            and (e.numerator, e.denominator) != (ratio.numerator, ratio.denominator)
            for e in experiments
        ):
            name = f"{base_root} ({ratio.label})"
        experiments.append(
            Experiment(
                name=name,
                label=ratio.label,
                numerator=ratio.numerator,
                denominator=ratio.denominator,
            )
        )
    # Deduplicate exact repeats.
    dedup: dict[tuple[str, int, int], Experiment] = {}
    for exp in experiments:
        dedup.setdefault((exp.name, exp.numerator, exp.denominator), exp)
    return list(dedup.values())


# ---------------------------------------------------------------------------
# Step / flowchart extraction
# ---------------------------------------------------------------------------

# Explicit "X -> Y -> Z" chains in the text.
CHAIN_RE = re.compile(
    r"([A-Z][A-Za-z ]+?)\s*(?:->|→|=>)\s*([A-Z][A-Za-z ]+?)(?:\s*(?:->|→|=>)\s*([A-Z][A-Za-z ]+?))?(?:\s*(?:->|→|=>)\s*([A-Z][A-Za-z ]+?))?"
)

# Common process phrasings: "Reason -> Act -> Observe" style, or verbs in order.
VERBS = (
    "reason",
    "act",
    "observe",
    "call",
    "inspect",
    "repeat",
    "conclude",
    "decide",
    "check",
    "summar",
    "find",
    "read",
)


def _extract_chain_steps(text: str) -> list[Step] | None:
    for m in CHAIN_RE.finditer(text):
        parts = [g.strip() for g in m.groups() if g]
        if len(parts) >= 2:
            return [Step(label=p) for p in parts]
    return None


def _extract_react_steps(text: str) -> list[Step] | None:
    """Detect a Reason -> Act -> Observe loop described in prose."""
    low = text.lower()
    if "reason" in low and "act" in low and "observe" in low:
        steps = [
            Step("Reason", "Think about the task and decide the next action"),
            Step("Act", "Call a tool to take action"),
            Step("Observe", "Inspect what the tool returned"),
            Step("Repeat or conclude", "Loop until a conclusion or the tool-call limit"),
        ]
        return steps
    return None


def _extract_generic_steps(text: str) -> list[Step]:
    """Fallback: first sentence of each paragraph, trimmed to a step label."""
    steps: list[Step] = []
    for para in text.split("\n\n"):
        para = para.strip()
        if not para:
            continue
        first = _sentences(para)[0] if _sentences(para) else para
        first = re.sub(r"^(the|a|an)\s+", "", first, flags=re.I)
        first = first.rstrip(".")
        if len(first) > 60:
            first = first[:57].rstrip() + "…"
        steps.append(Step(label=first))
    return steps[:8]


def _extract_steps(text: str) -> list[Step]:
    chain = _extract_chain_steps(text)
    if chain:
        return chain
    react = _extract_react_steps(text)
    if react:
        return react
    return _extract_generic_steps(text)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


def parse_text(text: str) -> ParsedText:
    """Parse raw user text into steps, ratios and experiment scores."""
    text = (text or "").strip()
    ratios = _extract_ratios(text)
    ratios = _extract_percentages(text, ratios)
    experiments = _extract_experiments(text, ratios)
    steps = _extract_steps(text)
    model_m = MODEL_RE.search(text)
    return ParsedText(
        steps=steps,
        ratios=ratios,
        experiments=experiments,
        model=model_m.group(1) if model_m else "",
        raw_text=text,
    )
