"""V0.4 anomaly encoding analysis.

This module studies the *shape* of the contaminated stream without deleting
anything. It collects statistics for:

- pure ``c/v`` runs (possible separate encoding layer);
- digit sequences;
- punctuation / special symbols;
- repeated-letter run-length patterns (inserted inline spaces are ignored);
- contiguous regions classified by their dominant contamination pattern.

No assumption is made that repeats are noise, and no ``c/v`` character is
removed. Regions are described competitively; classification labels are
hypotheses, not ground truth.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from .segments import (
    CV_CHARS,
    DIGIT,
    HANZI,
    LETTER,
    OTHER,
    PUNCT,
    WHITESPACE,
    RawSegment,
    is_line_break,
    segment_text,
)

# Region / segment class labels
CLASS_CV = "cv_run"
CLASS_DIGIT = "digit_run"
CLASS_SYMBOL = "symbol"
CLASS_PINYIN = "pinyin"
CLASS_HANZI = "hanzi"
CLASS_UNKNOWN = "unknown"
CLASS_MIXED = "mixed"


@dataclass
class CvRun:
    text: str
    length: int
    c_count: int
    v_count: int
    source_start: int
    source_end: int
    source_indices: list[int]
    line: int
    note: str


@dataclass
class DigitRun:
    text: str
    length: int
    value: int | None
    source_indices: list[int]
    line: int


@dataclass
class SymbolRun:
    text: str
    length: int
    source_indices: list[int]
    line: int


@dataclass
class RepetitionRun:
    char: str
    length: int
    source_indices: list[int]


@dataclass
class RepetitionStats:
    letter_char_count: int
    repeated_runs: list[RepetitionRun]
    max_run_length: int
    mean_run_length: float
    repeated_char_ratio: float


@dataclass
class LetterProfile:
    """Frequency profile of stray letters that are not c/v code characters."""

    total_letter_chars: int
    cv_char_count: int
    stray_char_count: int
    frequency: dict[str, int]


@dataclass
class Region:
    kind: str
    start: int
    end: int
    text: str
    classes: list[str]
    note: str


@dataclass
class AnomalyReport:
    original: str
    total_length: int
    cv_runs: list[CvRun]
    digit_runs: list[DigitRun]
    symbol_runs: list[SymbolRun]
    repetition: RepetitionStats
    letter_profile: LetterProfile
    regions: list[Region]
    summary: dict

    def to_dict(self) -> dict:
        return asdict(self)


def _line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def _classify(segment: RawSegment) -> str:
    if segment.kind == LETTER:
        return CLASS_CV if segment.is_cv_only else CLASS_PINYIN
    if segment.kind == DIGIT:
        return CLASS_DIGIT
    if segment.kind == PUNCT:
        return CLASS_SYMBOL
    if segment.kind == HANZI:
        return CLASS_HANZI
    return CLASS_UNKNOWN


def _rle(letters: list[tuple[str, int]]) -> list[tuple[str, int, list[int]]]:
    """Run-length encode joined letters, preserving original indices."""
    runs: list[tuple[str, int, list[int]]] = []
    start = 0
    for i in range(1, len(letters) + 1):
        if i == len(letters) or letters[i][0] != letters[start][0]:
            runs.append(
                (letters[start][0], i - start, [idx for _, idx in letters[start:i]])
            )
            start = i
    return runs


def _region_note(kind: str, classes: list[str]) -> str:
    notes = {
        CLASS_CV: "Pure c/v run: likely a separate encoding layer; preserved, not deleted.",
        CLASS_DIGIT: "Digit sequence; semantics deferred to further analysis.",
        CLASS_SYMBOL: "Punctuation or special symbol preserved verbatim.",
        CLASS_PINYIN: "Letter stream consistent with contaminated pinyin.",
        CLASS_HANZI: "Hanzi already present in the source.",
        CLASS_UNKNOWN: "Unrecognized character class; preserved verbatim.",
        CLASS_MIXED: "Region mixes several patterns; competing rules may co-occur here.",
    }
    suffix = f" Classes present: {', '.join(classes)}." if kind == CLASS_MIXED else ""
    return notes[kind] + suffix


def analyze(text: str) -> AnomalyReport:
    """Produce an anomaly report without modifying ``text``."""
    segments = segment_text(text)

    cv_runs: list[CvRun] = []
    digit_runs: list[DigitRun] = []
    symbol_runs: list[SymbolRun] = []
    repeated: list[RepetitionRun] = []
    letter_char_count = 0
    letter_buf: list[tuple[str, int]] = []
    digit_buf: list[RawSegment] = []
    stray_freq: dict[str, int] = {}
    stray_count = 0
    cv_char_count = 0

    def flush_letters() -> None:
        nonlocal letter_char_count
        if not letter_buf:
            return
        letter_char_count += len(letter_buf)
        for char, length, indices in _rle(letter_buf):
            if length >= 2:
                repeated.append(RepetitionRun(char, length, indices))
        if all(ch in CV_CHARS for ch, _ in letter_buf):
            joined = "".join(ch for ch, _ in letter_buf)
            indices = [idx for _, idx in letter_buf]
            cv_runs.append(
                CvRun(
                    text=joined,
                    length=len(joined),
                    c_count=joined.count("c") + joined.count("C"),
                    v_count=joined.count("v") + joined.count("V"),
                    source_start=indices[0],
                    source_end=indices[-1] + 1,
                    source_indices=indices,
                    line=_line_of(text, indices[0]),
                    note="Pure c/v run: possible separate encoding layer; kept verbatim.",
                )
            )
        letter_buf.clear()

    def flush_digits() -> None:
        if not digit_buf:
            return
        joined = "".join(seg.text for seg in digit_buf)
        indices = [idx for seg in digit_buf for idx in seg.indices]
        value = int(joined) if len(joined) <= 12 else None
        digit_runs.append(
            DigitRun(
                text=joined,
                length=len(joined),
                value=value,
                source_indices=indices,
                line=_line_of(text, digit_buf[0].start),
            )
        )
        digit_buf.clear()

    for seg in segments:
        if seg.kind == LETTER:
            flush_digits()
            letter_buf.extend(zip(seg.text, seg.indices))
            for ch in seg.text:
                if ch in CV_CHARS:
                    cv_char_count += 1
                else:
                    stray_count += 1
                    key = ch.lower()
                    stray_freq[key] = stray_freq.get(key, 0) + 1
        elif seg.kind == DIGIT:
            flush_letters()
            digit_buf.append(seg)
        elif seg.kind == WHITESPACE:
            if is_line_break(seg.text):
                flush_letters()
                flush_digits()
        elif seg.kind == PUNCT:
            flush_letters()
            flush_digits()
            symbol_runs.append(
                SymbolRun(
                    text=seg.text,
                    length=len(seg.text),
                    source_indices=list(seg.indices),
                    line=_line_of(text, seg.start),
                )
            )
        else:
            flush_letters()
            flush_digits()
    flush_letters()
    flush_digits()

    # Regions: consecutive non-whitespace segments of the same class merge.
    # Inline spaces are separators only; line breaks already split clusters.
    regions: list[Region] = []
    current: list[RawSegment] = []

    def flush() -> None:
        nonlocal current
        if not current:
            return
        classes: list[str] = []
        for seg in current:
            label = _classify(seg)
            if label not in classes:
                classes.append(label)
        region_kind = classes[0] if len(classes) == 1 else CLASS_MIXED
        region_text = text[current[0].start : current[-1].end]
        regions.append(
            Region(
                kind=region_kind,
                start=current[0].start,
                end=current[-1].end,
                text=region_text,
                classes=classes,
                note=_region_note(region_kind, classes),
            )
        )
        current = []

    for seg in segments:
        if seg.kind == WHITESPACE:
            # Hard line break closes the current region; inline spaces do not.
            if is_line_break(seg.text):
                flush()
            continue
        current.append(seg)
    flush()

    max_run = max((run.length for run in repeated), default=0)
    repeated_chars = sum(run.length for run in repeated)
    repetition = RepetitionStats(
        letter_char_count=letter_char_count,
        repeated_runs=repeated,
        max_run_length=max_run,
        mean_run_length=round(repeated_chars / len(repeated), 4) if repeated else 0.0,
        repeated_char_ratio=(
            round(repeated_chars / letter_char_count, 4) if letter_char_count else 0.0
        ),
    )

    ordered_freq = dict(
        sorted(stray_freq.items(), key=lambda kv: (-kv[1], kv[0]))
    )
    letter_profile = LetterProfile(
        total_letter_chars=letter_char_count,
        cv_char_count=cv_char_count,
        stray_char_count=stray_count,
        frequency=ordered_freq,
    )

    region_kinds = [region.kind for region in regions]
    kind_counts: dict[str, int] = {}
    for kind in region_kinds:
        kind_counts[kind] = kind_counts.get(kind, 0) + 1

    # Dominant kind is decided by total characters per class, not region count.
    char_counts: dict[str, int] = {}
    for region in regions:
        for label in region.classes:
            char_counts[label] = char_counts.get(label, 0) + len(region.text)

    summary = {
        "region_count": len(regions),
        "region_kind_counts": kind_counts,
        "heterogeneous": len(set(region_kinds)) > 1,
        "dominant_kind": max(char_counts, key=char_counts.get) if char_counts else None,
        "cv_run_count": len(cv_runs),
        "cv_char_count": sum(run.length for run in cv_runs),
        "stray_letter_count": stray_count,
        "stray_letter_types": len(stray_freq),
        "digit_char_count": sum(run.length for run in digit_runs),
        "symbol_char_count": sum(run.length for run in symbol_runs),
    }

    return AnomalyReport(
        original=text,
        total_length=len(text),
        cv_runs=cv_runs,
        digit_runs=digit_runs,
        symbol_runs=symbol_runs,
        repetition=repetition,
        letter_profile=letter_profile,
        regions=regions,
        summary=summary,
    )
