"""Download upstream dictionaries for offline vendoring (maintainer tool).

Runtime code never downloads anything; this script only stages sources under
``tools/_source/`` so ``build_dict.py`` can regenerate the JSON data.
"""

from __future__ import annotations

import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "tools" / "_source"
SOURCE.mkdir(parents=True, exist_ok=True)

PINYIN_DATA = "https://raw.githubusercontent.com/mozillazg/pinyin-data/master/"
CEDICT = (
    "https://raw.githubusercontent.com/edvardsr/cc-cedict/"
    "main/data/dictionary.json"
)


def main() -> None:
    for name in ["kMandarin_8105.txt", "kMandarin.txt"]:
        urllib.request.urlretrieve(PINYIN_DATA + name, SOURCE / name)
        print("fetched", name)
    urllib.request.urlretrieve(CEDICT, SOURCE / "cccedict.json")
    print("fetched cccedict.json")


if __name__ == "__main__":
    main()
