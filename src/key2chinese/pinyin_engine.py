"""V0.2 pinyin recovery engine.

Goals
-----
- Recognize legal pinyin syllables inside contaminated letter streams.
- Keep several competing decoding hypotheses instead of committing to one rule.
- Preserve irregular whitespace, digits, punctuation, hanzi and unknown spans.
- Never delete c/v runs; opaque sequences are flagged for later analysis.
- Trace every decoded token back to original character indices.

The engine stops at the pinyin layer. Generating Chinese characters is V0.3;
this version does not guess hanzi and does not "smooth" a sentence into fluency.

Hypothesis matrix
-----------------
Each candidate combines two independent choices:

* Whitespace: keep spaces as boundaries, or join letter runs across spaces
  (spaces in the sample are often inserted between individual letters).
* Repetition: keep raw letters, collapse all adjacent duplicates, or collapse
  while keeping c/C/v/V runs.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from .pinyin_syllables import (
    canonical_syllable,
    is_alias_syllable,
    is_valid_syllable,
    MAX_SYLLABLE_LEN,
)
from .segments import (
    CV_CHARS,
    DIGIT,
    HANZI,
    LETTER,
    PUNCT,
    RawSegment,
    WHITESPACE,
    is_line_break,
    segment_text,
)

# Token kinds
SYLLABLE = "syllable"
OPAQUE = "opaque"
UNKNOWN = "unknown"
DIGIT_TOKEN = DIGIT
PUNCT_TOKEN = PUNCT
SPACE_TOKEN = WHITESPACE
HANZI_TOKEN = HANZI

# Candidate definitions: (name, join_spaces, collapse, explanation)
HYPOTHESES: list[tuple[str, bool, str, str]] = [
    (
        "raw_keep_spaces",
        False,
        "none",
        "Keep spaces as boundaries and keep every repeated letter (most conservative).",
    ),
    (
        "collapse_all_keep_spaces",
        False,
        "all",
        "Keep spaces as boundaries; collapse every adjacent repeated letter.",
    ),
    (
        "collapse_keep_cv_keep_spaces",
        False,
        "keep_cv",
        "Keep spaces as boundaries; collapse repeats but preserve c/C/v/V runs.",
    ),
    (
        "join_collapse_all",
        True,
        "all",
        "Join letter runs across inserted spaces, then collapse all repeats.",
    ),
    (
        "join_collapse_keep_cv",
        True,
        "keep_cv",
        "Join letter runs across inserted spaces, collapse repeats, keep c/C/v/V.",
    ),
]


@dataclass
class Token:
    """One decoded or preserved span with its source mapping."""

    kind: str
    text: str
    source_start: int
    source_end: int
    source_indices: list[int]
    syllable: str | None = None
    alternatives: list[str] = field(default_factory=list)
    confidence: float | None = None
    note: str = ""
    # V0.3 hanzi candidate fields (populated by the candidate resolver).
    hanzi_candidates: list[str] = field(default_factory=list)
    hanzi: str | None = None
    word_supported: bool = False
    speculative: bool = False
    hanzi_confidence: float | None = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class DecodeCandidate:
    """A complete decoding hypothesis over the whole input."""

    name: str
    explanation: str
    score: float
    tokens: list[Token]

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "explanation": self.explanation,
            "score": self.score,
            "tokens": [t.to_dict() for t in self.tokens],
        }


@dataclass
class DecodedText:
    """Result container; ``original`` is the untouched source text."""

    original: str
    candidates: list[DecodeCandidate]

    def to_dict(self) -> dict:
        return {
            "original": self.original,
            "original_length": len(self.original),
            "candidates": [c.to_dict() for c in self.candidates],
        }


# --------------------------------------------------------------------------- #
# Clustering: group letters that may belong to the same inserted-space stream
# --------------------------------------------------------------------------- #


def _build_clusters(
    segments: list[RawSegment], join_spaces: bool
) -> list[tuple[list[tuple[str, int]], list[RawSegment]]]:
    """Return letter clusters plus the whitespace segments attached to each.

    When ``join_spaces`` is False, every letter segment is its own cluster.
    When True, letter segments separated only by whitespace are merged, and the
    joining whitespace segments are returned alongside for traceability.
    """
    clusters: list[tuple[list[tuple[str, int]], list[RawSegment]]] = []
    i = 0
    n = len(segments)
    while i < n:
        seg = segments[i]
        if seg.kind != LETTER:
            clusters.append(([], [seg]))
            i += 1
            continue

        letters: list[tuple[str, int]] = list(zip(seg.text, seg.indices))
        spaces: list[RawSegment] = []
        j = i + 1
        while join_spaces and j < n and segments[j].kind in (WHITESPACE, LETTER):
            if segments[j].kind == WHITESPACE:
                # Hard line breaks are paragraph boundaries, not inserted spaces.
                if is_line_break(segments[j].text):
                    break
                if j + 1 < n and segments[j + 1].kind == LETTER:
                    spaces.append(segments[j])
                    j += 1
                else:
                    break
            else:
                letters.extend(zip(segments[j].text, segments[j].indices))
                j += 1
        clusters.append((letters, spaces))
        i = j
    return clusters


# --------------------------------------------------------------------------- #
# Repetition alignment
# --------------------------------------------------------------------------- #


def _collapse_align(
    letters: list[tuple[str, int]], mode: str
) -> tuple[str, list[list[int]]]:
    """Collapse adjacent duplicates, keeping source indices aligned.

    Dropped duplicate characters are still attached to the kept token's index
    list, so nothing about provenance is lost.
    """
    out_chars: list[str] = []
    out_align: list[list[int]] = []
    for ch, idx in letters:
        if out_chars and ch == out_chars[-1] and not (
            mode == "keep_cv" and ch in CV_CHARS
        ):
            out_align[-1].append(idx)
        else:
            out_chars.append(ch)
            out_align.append([idx])
    return "".join(out_chars), out_align


# --------------------------------------------------------------------------- #
# Syllable segmentation
# --------------------------------------------------------------------------- #


def _enumerate_parses(
    letters: str, align: list[list[int]], max_parses: int
) -> list[list[tuple[str, int, int, list[list[int]]]]]:
    """Return all full-valid syllable parses, bounded by ``max_parses``."""
    parses: list[list[tuple[str, int, int, list[list[int]]]]] = []

    def dfs(pos: int, acc: list[tuple[str, int, int, list[list[int]]]]) -> None:
        if len(parses) >= max_parses:
            return
        if pos == len(letters):
            parses.append(list(acc))
            return
        upper = min(MAX_SYLLABLE_LEN, len(letters) - pos)
        for length in range(1, upper + 1):
            frag = letters[pos : pos + length]
            if is_valid_syllable(frag):
                acc.append((frag, pos, pos + length, align[pos : pos + length]))
                dfs(pos + length, acc)
                acc.pop()

    dfs(0, [])
    return parses


def _rank(
    parses: list[list[tuple[str, int, int, list[list[int]]]]],
) -> list[list[tuple[str, int, int, list[list[int]]]]]:
    """Prefer fewer syllables (longer matches), then a longer leading syllable."""
    return sorted(
        parses,
        key=lambda p: (len(p), -max(len(syllable) for syllable, _, _, _ in p)),
    )


def _syllable_token(
    frag: str,
    subalign: list[list[int]],
    confidence: float,
    note: str,
    alternatives: list[str] | None = None,
) -> Token:
    """Build a syllable token, resolving aliases to the canonical syllable."""
    indices = [i for group in subalign for i in group]
    alias = is_alias_syllable(frag)
    if alias:
        note = (
            "Bare vowel shorthand: the leading y/w may have been dropped; "
            "this is a weak competing hypothesis. " + note
        )
        confidence = min(confidence, 0.4)
    return Token(
        kind=SYLLABLE,
        text=frag,
        source_start=indices[0],
        source_end=indices[-1] + 1,
        source_indices=indices,
        syllable=canonical_syllable(frag),
        alternatives=alternatives or [],
        confidence=confidence,
        note=note,
    )


def _best_effort_tokens(
    letters: str, align: list[list[int]], contains_cv: bool
) -> list[Token]:
    """Greedy longest-match fallback; residue is kept as unknown tokens."""
    tokens: list[Token] = []
    pos = 0
    while pos < len(letters):
        hit = 0
        for length in range(min(MAX_SYLLABLE_LEN, len(letters) - pos), 0, -1):
            if is_valid_syllable(letters[pos : pos + length]):
                hit = length
                break
        span = align[pos : pos + (hit or 1)]
        indices = [i for group in span for i in group]
        if hit:
            frag = letters[pos : pos + hit]
            note = "Partial segmentation: surrounding letters could not be parsed."
            if contains_cv:
                note += " Span also contains c/v letters; see V0.4 analysis."
            tokens.append(_syllable_token(frag, span, 0.5, note))
            pos += hit
        else:
            tokens.append(
                Token(
                    kind=UNKNOWN,
                    text=letters[pos],
                    source_start=indices[0],
                    source_end=indices[-1] + 1,
                    source_indices=indices,
                    confidence=0.0,
                    note="Not a legal pinyin syllable; original character preserved.",
                )
            )
            pos += 1
    return tokens


def _space_tokens(spaces: list[RawSegment], joined: bool) -> list[Token]:
    tokens: list[Token] = []
    for seg in spaces:
        tokens.append(
            Token(
                kind=SPACE_TOKEN,
                text=seg.text,
                source_start=seg.start,
                source_end=seg.end,
                source_indices=list(seg.indices),
                note=(
                    "Space joined into the letter stream under this hypothesis; "
                    "original position preserved."
                    if joined
                    else "Original whitespace preserved as a boundary signal."
                ),
            )
        )
    return tokens


def _cluster_tokens(
    letters: list[tuple[str, int]],
    spaces: list[RawSegment],
    collapse: str,
    joined: bool,
    max_parses: int,
) -> list[Token]:
    if not letters:
        # Non-letter structural segment carried through unchanged.
        return _structural_tokens(spaces[0]) if spaces else []

    raw_text = "".join(ch for ch, _ in letters)

    # Pure c/v runs are treated as a possibly separate code, never discarded.
    if all(ch in CV_CHARS for ch, _ in letters):
        indices = [idx for _, idx in letters]
        return [
            Token(
                kind=OPAQUE,
                text=raw_text,
                source_start=indices[0],
                source_end=indices[-1] + 1,
                source_indices=indices,
                confidence=0.0,
                note=(
                    "Pure c/v run: likely a separate encoding layer. Kept "
                    "verbatim on purpose; deferred to V0.4 anomaly analysis."
                ),
            )
        ] + _space_tokens(spaces, joined)

    if collapse == "none":
        transformed = raw_text
        align: list[list[int]] = [[idx] for _, idx in letters]
    else:
        transformed, align = _collapse_align(letters, collapse)

    contains_cv = any(ch in CV_CHARS for ch, _ in letters)
    parses = _enumerate_parses(transformed, align, max_parses)

    if not parses:
        return _best_effort_tokens(transformed, align, contains_cv) + _space_tokens(
            spaces, joined
        )

    ranked = _rank(parses)
    best = ranked[0]
    alternatives = [
        " ".join(syllable for syllable, _, _, _ in parse) for parse in ranked[1:]
    ]
    ambiguous = len(ranked) > 1

    tokens: list[Token] = []
    for k, (frag, _start, _end, subalign) in enumerate(best):
        note = (
            "Competing segmentations exist; see alternatives."
            if ambiguous
            else "Unique legal segmentation."
        )
        tokens.append(
            _syllable_token(
                frag,
                subalign,
                0.65 if ambiguous else 0.9,
                note,
                alternatives if k == 0 else [],
            )
        )
    return tokens + _space_tokens(spaces, joined)


def _structural_tokens(seg: RawSegment) -> list[Token]:
    if seg.kind == DIGIT:
        return [
            Token(
                kind=DIGIT_TOKEN,
                text=seg.text,
                source_start=seg.start,
                source_end=seg.end,
                source_indices=list(seg.indices),
                note="Digit sequence; meaning deferred to V0.4 anomaly analysis.",
            )
        ]
    if seg.kind == PUNCT:
        return [
            Token(
                kind=PUNCT_TOKEN,
                text=seg.text,
                source_start=seg.start,
                source_end=seg.end,
                source_indices=list(seg.indices),
                note="Punctuation or symbol preserved verbatim.",
            )
        ]
    if seg.kind == WHITESPACE:
        return _space_tokens([seg], joined=False)
    if seg.kind == HANZI:
        return [
            Token(
                kind=HANZI_TOKEN,
                text=seg.text,
                source_start=seg.start,
                source_end=seg.end,
                source_indices=list(seg.indices),
                confidence=1.0,
                note="Hanzi already present in the source.",
            )
        ]
    return [
        Token(
            kind=UNKNOWN,
            text=seg.text,
            source_start=seg.start,
            source_end=seg.end,
            source_indices=list(seg.indices),
            confidence=0.0,
            note="Unrecognized character class; preserved verbatim.",
        )
    ]


def _score(tokens: list[Token]) -> float:
    values = [t.confidence for t in tokens if t.confidence is not None]
    if not values:
        return 0.0
    return round(sum(values) / len(values), 4)


def decode_text(text: str, max_parses: int = 20) -> DecodedText:
    """Decode ``text`` under every competing hypothesis.

    The source string is returned untouched inside :class:`DecodedText`.
    """
    segments = segment_text(text)
    candidates: list[DecodeCandidate] = []
    for name, join_spaces, collapse, explanation in HYPOTHESES:
        clusters = _build_clusters(segments, join_spaces)
        tokens: list[Token] = []
        for letters, spaces in clusters:
            if letters:
                tokens.extend(
                    _cluster_tokens(letters, spaces, collapse, join_spaces, max_parses)
                )
            elif spaces:
                tokens.extend(_structural_tokens(spaces[0]))
        candidates.append(
            DecodeCandidate(
                name=name,
                explanation=explanation,
                score=_score(tokens),
                tokens=tokens,
            )
        )
    return DecodedText(original=text, candidates=candidates)
