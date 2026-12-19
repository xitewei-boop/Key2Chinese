"""Offline lexicon loaded from vendored JSON data.

No network access, no third-party dictionary package at runtime. The data is
built by ``tools/build_dict.py`` from public sources (Unihan readings and
CC-CEDICT); see ``README.md`` for attribution.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

_DATA_DIR = Path(__file__).resolve().parent / "data"


class Lexicon:
    """Read-only view over the vendored character and word dictionaries."""

    def __init__(
        self,
        chars: dict[str, list[str]],
        words: dict[str, list[str]],
    ) -> None:
        self._chars = chars
        self._words = words

    def chars_for(self, syllable: str) -> list[str]:
        """Common hanzi for one syllable, most common first."""
        return list(self._chars.get(syllable, ()))

    def word_for(self, syllables: tuple[str, ...]) -> list[str]:
        """Dictionary words matching an exact pinyin sequence."""
        return list(self._words.get(" ".join(syllables), ()))

    @property
    def syllable_count(self) -> int:
        return len(self._chars)

    @property
    def word_key_count(self) -> int:
        return len(self._words)


@lru_cache(maxsize=1)
def load_lexicon() -> Lexicon:
    """Load and cache the vendored lexicon."""
    chars = json.loads((_DATA_DIR / "chars.json").read_text(encoding="utf-8"))
    words = json.loads((_DATA_DIR / "words.json").read_text(encoding="utf-8"))
    return Lexicon(chars, words)
