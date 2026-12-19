"""V0.3 Chinese candidate generation over V0.2 pinyin tokens.

Pipeline
--------
1. For each V0.2 decoding hypothesis, group consecutive syllable tokens
   (spaces inside a line do not break a group; line breaks do).
2. Greedy longest-match against the offline word dictionary. A matched word
   supports its characters; unmatched syllables fall back to single-character
   candidates and are flagged as speculative.
3. Every token keeps its original source mapping. Non-pinyin spans
   (digits, punctuation, opaque c/v runs, unknown characters) are untouched.

Confidence is a heuristic, not a correctness guarantee. Characters chosen
without dictionary support are explicitly marked ``speculative``.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .lexicon import load_lexicon
from .pinyin_engine import (
    SYLLABLE,
    WHITESPACE,
    DecodeCandidate,
    DecodedText,
    Token,
)
from .segments import is_line_break

WORD_CONFIDENCE_2 = 0.75
WORD_CONFIDENCE_LONG = 0.70
ISOLATED_CONFIDENCE = 0.35
UNKNOWN_CONFIDENCE = 0.0


@dataclass
class HanziResult:
    """One hanzi-level reconstruction paired with its source hypothesis."""

    source_hypothesis: str
    tokens: list[Token]
    best_text: str
    speculative_count: int
    word_supported_count: int

    def to_dict(self) -> dict:
        return {
            "source_hypothesis": self.source_hypothesis,
            "best_text": self.best_text,
            "speculative_count": self.speculative_count,
            "word_supported_count": self.word_supported_count,
            "tokens": [t.to_dict() for t in self.tokens],
        }


def _syllable_groups(tokens: list[Token]) -> list[list[Token]]:
    """Group consecutive syllable tokens separated only by inline spaces.

    A line break or any structural token (digit, punctuation, opaque, unknown)
    closes the current group.
    """
    groups: list[list[Token]] = []
    current: list[Token] = []
    for token in tokens:
        if token.kind == SYLLABLE:
            current.append(token)
        elif token.kind == WHITESPACE:
            if is_line_break(token.text) and current:
                groups.append(current)
                current = []
        elif current:
            groups.append(current)
            current = []
    if current:
        groups.append(current)
    return groups


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _resolve_group(group: list[Token], lexicon) -> None:
    n = len(group)
    i = 0
    while i < n:
        matched: tuple[int, list[str]] | None = None
        for length in (4, 3, 2):
            if i + length <= n:
                syllables = tuple(
                    token.syllable or token.text for token in group[i : i + length]
                )
                words = lexicon.word_for(syllables)
                if words:
                    matched = (length, words)
                    break

        if matched is None:
            token = group[i]
            candidates = lexicon.chars_for(token.syllable or token.text)
            token.hanzi_candidates = candidates
            token.hanzi = candidates[0] if candidates else None
            token.word_supported = False
            token.speculative = True
            token.hanzi_confidence = (
                ISOLATED_CONFIDENCE if candidates else UNKNOWN_CONFIDENCE
            )
            i += 1
            continue

        length, words = matched
        word = words[0]
        for offset, token in enumerate(group[i : i + length]):
            token.hanzi = word[offset]
            token.hanzi_candidates = _dedupe(w[offset] for w in words)
            token.word_supported = True
            token.speculative = False
            token.hanzi_confidence = (
                WORD_CONFIDENCE_2 if length == 2 else WORD_CONFIDENCE_LONG
            )
        i += length


def _clone(token: Token) -> Token:
    return Token(**asdict(token))


def resolve_candidate(candidate: DecodeCandidate, lexicon=None) -> HanziResult:
    """Produce a hanzi-level result for one V0.2 hypothesis."""
    lexicon = lexicon or load_lexicon()
    tokens = [_clone(token) for token in candidate.tokens]
    for group in _syllable_groups(tokens):
        _resolve_group(group, lexicon)

    best_parts: list[str] = []
    speculative = 0
    supported = 0
    for token in tokens:
        if token.kind == SYLLABLE:
            best_parts.append(token.hanzi or token.text)
            if token.speculative:
                speculative += 1
            if token.word_supported:
                supported += 1
        else:
            best_parts.append(token.text)

    return HanziResult(
        source_hypothesis=candidate.name,
        tokens=tokens,
        best_text="".join(best_parts),
        speculative_count=speculative,
        word_supported_count=supported,
    )


def resolve_all(decoded: DecodedText) -> list[HanziResult]:
    """Resolve every decoding hypothesis in a :class:`DecodedText`."""
    lexicon = load_lexicon()
    return [resolve_candidate(candidate, lexicon) for candidate in decoded.candidates]


def reconstruct(text: str) -> dict:
    """Convenience one-shot entry: decode and generate hanzi candidates."""
    from .pinyin_engine import decode_text

    decoded = decode_text(text)
    results = resolve_all(decoded)
    return {
        "original": decoded.original,
        "original_length": len(decoded.original),
        "results": [result.to_dict() for result in results],
        "warning": (
            "Hanzi output is a best-effort hypothesis. Speculative characters "
            "are marked explicitly; word-supported characters are still not "
            "ground truth. The original input is never modified."
        ),
    }
