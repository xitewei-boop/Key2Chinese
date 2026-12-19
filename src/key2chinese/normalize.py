"""Generate reversible, evidence-preserving normalization candidates.

This module deliberately does not claim that repeated letters are always noise.
It exposes competing hypotheses so later stages can compare them.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import re


@dataclass(frozen=True)
class Candidate:
    """A normalized view and a short explanation of the hypothesis."""

    name: str
    text: str
    explanation: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def _collapse_runs(text: str) -> str:
    """Collapse adjacent identical ASCII letters, leaving other characters intact."""
    return re.sub(r"([A-Za-z])\1+", r"\1", text)


def _collapse_runs_except_cv(text: str) -> str:
    """Collapse repeated letters except c/v, which may encode a separate signal."""
    return re.sub(
        r"([A-Za-bd-su-zA-BD-SU-Z])\1+",
        r"\1",
        text,
    )


def _compact_whitespace(text: str) -> str:
    """Remove whitespace only; preserve every non-whitespace character."""
    return re.sub(r"\s+", "", text)


def analyze_text(text: str) -> list[Candidate]:
    """Return several candidate views without modifying the original input."""
    compact = _compact_whitespace(text)
    return [
        Candidate(
            name="compact_only",
            text=compact,
            explanation="Whitespace removed; every original non-whitespace character is retained.",
        ),
        Candidate(
            name="collapse_all_letter_runs",
            text=_collapse_runs(compact),
            explanation="Adjacent identical ASCII letters are collapsed; this is an aggressive hypothesis.",
        ),
        Candidate(
            name="collapse_except_c_v",
            text=_collapse_runs_except_cv(compact),
            explanation="Repeated letters are collapsed except c and v, preserving possible secondary-code runs.",
        ),
    ]
