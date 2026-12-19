"""Build offline JSON dictionaries vendored into the package (maintainer tool).

Runtime code only reads ``src/key2chinese/data/*.json``; this script rebuilds
them from downloaded upstream sources under ``tools/_source/``.

Sources
-------
- ``mozillazg/pinyin-data``: Unihan Mandarin readings (single characters).
- ``edvardsr/cc-cedict``: CC-CEDICT mirror (words, CC-BY-SA).

Output
------
- ``chars.json``: ``syllable -> [hanzi, ...]``, common characters first.
- ``words.json``: ``"syl1 syl2 ..." -> [word, ...]``, 2-4 character words.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "tools" / "_source"
DATA = ROOT / "src" / "key2chinese" / "data"
DATA.mkdir(parents=True, exist_ok=True)

MAX_CHARS_PER_SYLLABLE = 30
MAX_WORDS_PER_KEY = 16

# Tone-mark diacritics -> plain letters.
_TONE_MAP = {
    "ā": "a", "á": "a", "ǎ": "a", "à": "a",
    "ē": "e", "é": "e", "ě": "e", "è": "e",
    "ī": "i", "í": "i", "ǐ": "i", "ì": "i",
    "ō": "o", "ó": "o", "ǒ": "o", "ò": "o",
    "ū": "u", "ú": "u", "ǔ": "u", "ù": "u",
    "ǖ": "v", "ǘ": "v", "ǚ": "v", "ǜ": "v", "ü": "v",
}

_HANZI_RE = re.compile(r"^[\u4e00-\u9fff]+$")


def strip_tone_diacritics(syllable: str) -> str:
    return "".join(_TONE_MAP.get(ch, ch) for ch in syllable)


def strip_tone_number(syllable: str) -> str:
    return re.sub(r"\d+$", "", syllable)


def parse_kmandarin(line: str) -> tuple[str, str] | None:
    """Return ``(syllable, hanzi)`` from a kMandarin.txt line."""
    line = line.strip()
    if not line or line.startswith("#") or ":" not in line:
        return None
    _, _, rest = line.partition(":")
    rest = rest.strip()
    if "#" not in rest:
        return None
    reading, _, chars = rest.partition("#")
    # First reading only when several are listed.
    first = reading.strip().split(",")[0].strip()
    first = strip_tone_diacritics(first)
    chars = chars.strip()
    if not first or len(chars) != 1:
        return None
    return first, chars


def build_chars() -> dict[str, list[str]]:
    chars: dict[str, list[str]] = {}
    seen: set[str] = set()

    # Common 8105 characters first, then supplementary Unihan readings.
    for filename in ["kMandarin_8105.txt", "kMandarin.txt"]:
        path = SOURCE / filename
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            parsed = parse_kmandarin(line)
            if not parsed:
                continue
            syllable, hanzi = parsed
            if hanzi in seen:
                continue
            seen.add(hanzi)
            chars.setdefault(syllable, []).append(hanzi)

    for syllable in chars:
        chars[syllable] = chars[syllable][:MAX_CHARS_PER_SYLLABLE]
    return chars


def parse_cedict_pinyin(field: str) -> list[str]:
    return [strip_tone_number(s) for s in field.split()]


def build_words() -> dict[str, list[str]]:
    path = SOURCE / "cccedict.json"
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    entries = raw.get("all", [])

    words: dict[str, list[str]] = {}
    for entry in entries:
        if not isinstance(entry, list) or len(entry) < 3:
            continue
        _traditional, simplified, pinyin_field = entry[0], entry[1], entry[2]
        if not _HANZI_RE.match(simplified):
            continue
        if not 2 <= len(simplified) <= 4:
            continue
        syllables = parse_cedict_pinyin(pinyin_field)
        if len(syllables) != len(simplified):
            continue
        key = " ".join(syllables)
        bucket = words.setdefault(key, [])
        if simplified not in bucket and len(bucket) < MAX_WORDS_PER_KEY:
            bucket.append(simplified)
    return words


def main() -> None:
    chars = build_chars()
    words = build_words()

    (DATA / "chars.json").write_text(
        json.dumps(chars, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    (DATA / "words.json").write_text(
        json.dumps(words, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    print(f"chars: {len(chars)} syllables, "
          f"{sum(len(v) for v in chars.values())} entries")
    print(f"words: {len(words)} pinyin keys, "
          f"{sum(len(v) for v in words.values())} entries")


if __name__ == "__main__":
    main()
