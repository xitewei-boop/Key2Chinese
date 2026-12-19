"""Generate reversible, evidence-preserving normalization candidates.

This module deliberately does not claim that repeated letters are always noise.
It exposes competing hypotheses so later stages can compare them.

V0.1 notes (fixed in this revision):
- The previous ``collapse_except_c_v`` regex only excluded ``c``; repeated ``v``
  were still collapsed, and uppercase ``C/V`` were not handled at all.
  It is replaced by an explicit character-aware helper.
- A whitespace-preserving candidate is added so word boundaries are not lost.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import re

CV_CHARS = frozenset("cvCV")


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
    """Collapse repeated letters except c/C/v/V, which may encode a separate signal."""
    kept: list[str] = []
    for ch in text:
        if (
            kept
            and ch.isalpha()
            and ch not in CV_CHARS
            and kept[-1] == ch
        ):
            continue
        kept.append(ch)
    return "".join(kept)


def _compact_whitespace(text: str) -> str:
    """Remove whitespace only; preserve every non-whitespace character."""
    return re.sub(r"\s+", "", text)


def _normalize_whitespace(text: str) -> str:
    """Fold irregular whitespace into single spaces, keeping word boundaries."""
    return re.sub(r"\s+", " ", text).strip()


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
            name="normalize_spaces",
            text=_normalize_whitespace(text),
            explanation="Irregular whitespace folded into single spaces; original word boundaries are kept.",
        ),
        Candidate(
            name="collapse_all_letter_runs",
            text=_collapse_runs(compact),
            explanation="Adjacent identical ASCII letters are collapsed; this is an aggressive hypothesis.",
        ),
        Candidate(
            name="collapse_except_c_v",
            text=_collapse_runs_except_cv(compact),
            explanation=(
                "Repeated letters are collapsed except c/C and v/V, preserving "
                "possible secondary-code runs."
            ),
        ),
    ]
