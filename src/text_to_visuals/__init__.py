"""text_to_visuals: turn plain text into flowchart / heatmap / chart visuals.

Input user text -> output visuals. Re-engineering of the napkin.ai idea:
a user pastes text, and the tool produces shareable figures.

Public API lives in :mod:`text_to_visuals.visuals`.
"""

__version__ = "0.1.0"

from .visuals import generate_all_visuals  # noqa: F401
