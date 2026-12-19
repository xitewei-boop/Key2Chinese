"""Command-line interface for Key2Chinese.

Offline by design: the input file is read locally and the JSON report is
written locally; nothing is sent to a third-party service.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .anomaly import analyze
from .candidates import resolve_all
from .normalize import analyze_text
from .pinyin_engine import decode_text


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate explainable pinyin-recovery candidates from noisy text."
    )
    parser.add_argument("input", type=Path, help="UTF-8 text file to analyze")
    parser.add_argument("--output", type=Path, help="Optional JSON output path")
    args = parser.parse_args()

    source = args.input.read_text(encoding="utf-8")
    decoded = decode_text(source)

    payload = {
        "input_file": str(args.input),
        "original": source,
        "original_length": len(source),
        "normalization": [candidate.to_dict() for candidate in analyze_text(source)],
        "decoding": decoded.to_dict(),
        "hanzi": [result.to_dict() for result in resolve_all(decoded)],
        "anomaly": analyze(source).to_dict(),
        "warning": (
            "Candidates are competing hypotheses, not decoded Chinese. The "
            "original input is not modified and no candidate should be treated "
            "as ground truth. Speculative hanzi are marked explicitly."
        ),
    }
    rendered = json.dumps(payload, ensure_ascii=False, indent=2)

    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
