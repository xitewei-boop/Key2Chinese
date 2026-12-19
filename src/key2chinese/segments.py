"""Structural segmentation of the raw input stream.

The original text is never rewritten here. Every segment keeps its inclusive
character indices so any later decode can be traced back to the source.
"""

from __future__ import annotations

from dataclasses import dataclass

LETTER = "letter"
DIGIT = "digit"
PUNCT = "punct"
WHITESPACE = "whitespace"
HANZI = "hanzi"
OTHER = "other"

CV_CHARS = frozenset("cvCV")


def _is_hanzi(ch: str) -> bool:
    code = ord(ch)
    return (
        0x4E00 <= code <= 0x9FFF
        or 0x3400 <= code <= 0x4DBF
        or 0xF900 <= code <= 0xFAFF
    )


def categorize(ch: str) -> str:
    """Assign a coarse category to a single character."""
    if ch.isspace():
        return WHITESPACE
    if ch.isascii() and ch.isalpha():
        return LETTER
    if ch.isdigit():
        return DIGIT
    if _is_hanzi(ch):
        return HANZI
    if ch.isascii():
        return PUNCT
    return OTHER


@dataclass(frozen=True)
class RawSegment:
    """A maximal run of characters sharing one category."""

    kind: str
    start: int  # inclusive, index into the original text
    end: int  # exclusive
    text: str
    indices: tuple[int, ...]

    @property
    def is_cv_only(self) -> bool:
        """True when every letter in the run belongs to the c/v family."""
        return bool(self.text) and all(ch in CV_CHARS for ch in self.text)


def is_line_break(text: str) -> bool:
    """True when the whitespace segment contains a hard line break."""
    return any(ch in "\r\n" for ch in text)


def segment_text(text: str) -> list[RawSegment]:
    """Split ``text`` into category runs without altering it."""
    segments: list[RawSegment] = []
    n = len(text)
    i = 0
    while i < n:
        kind = categorize(text[i])
        j = i
        while j < n and categorize(text[j]) == kind:
            j += 1
        segments.append(
            RawSegment(
                kind=kind,
                start=i,
                end=j,
                text=text[i:j],
                indices=tuple(range(i, j)),
            )
        )
        i = j
    return segments
