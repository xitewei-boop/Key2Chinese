"""View model assembling the V0.5 interface data.

This module has no Streamlit dependency: it combines the V0.2 pinyin engine,
V0.3 hanzi candidates and V0.4 anomaly report into plain dictionaries that the
GUI (and CLI / tests) can render directly.
"""

from __future__ import annotations

import json

from .anomaly import analyze
from .candidates import resolve_all
from .pinyin_engine import OPAQUE, SYLLABLE, UNKNOWN, decode_text

UNDECODED_KINDS = {UNKNOWN, OPAQUE}


def _token_view(token) -> dict:
    return {
        "kind": token.kind,
        "text": token.text,
        "source_start": token.source_start,
        "source_end": token.source_end,
        "syllable": token.syllable,
        "hanzi": token.hanzi,
        "hanzi_candidates": token.hanzi_candidates,
        "pinyin_confidence": token.confidence,
        "hanzi_confidence": token.hanzi_confidence,
        "word_supported": token.word_supported,
        "speculative": token.speculative,
        "undecoded": token.kind in UNDECODED_KINDS,
        "note": token.note,
    }


def _result_view(result) -> dict:
    syllable_tokens = [t for t in result.tokens if t.kind == SYLLABLE]
    return {
        "hypothesis": result.source_hypothesis,
        "best_text": result.best_text,
        "syllable_count": len(syllable_tokens),
        "word_supported_count": result.word_supported_count,
        "speculative_count": result.speculative_count,
        "tokens": [_token_view(token) for token in result.tokens],
    }


def build_view(text: str) -> dict:
    """Assemble the full interface payload for ``text``."""
    decoded = decode_text(text)
    hanzi_results = resolve_all(decoded)
    anomaly = analyze(text)

    results = [_result_view(result) for result in hanzi_results]
    comparison = [
        {
            "hypothesis": result["hypothesis"],
            "best_text": result["best_text"],
            "syllable_count": result["syllable_count"],
            "word_supported": result["word_supported_count"],
            "speculative": result["speculative_count"],
        }
        for result in results
    ]

    return {
        "original": text,
        "original_length": len(text),
        "comparison": comparison,
        "results": results,
        "anomaly": anomaly.to_dict(),
    }


def to_json(view: dict) -> str:
    """Serialize a view payload for download / inspection."""
    return json.dumps(view, ensure_ascii=False, indent=2)


def to_txt(view: dict, hypothesis: str | None = None) -> str:
    """Render a plain-text report.

    If ``hypothesis`` is given, only that result is included; otherwise all
    hypotheses are listed.
    """
    lines: list[str] = ["Key2Chinese 解码报告", "=" * 24, f"原文：{view['original']}", ""]
    for result in view["results"]:
        if hypothesis and result["hypothesis"] != hypothesis:
            continue
        lines.append(f"【策略】{result['hypothesis']}")
        lines.append(f"复原：{result['best_text']}")
        lines.append(
            f"词支持：{result['word_supported_count']}　"
            f"推测片段：{result['speculative_count']}"
        )
        lines.append("")
    anomaly = view["anomaly"]
    lines.append("【异常分析】")
    lines.append(
        f"区域数：{anomaly['summary']['region_count']}　"
        f"是否异质：{anomaly['summary']['heterogeneous']}　"
        f"主导类型：{anomaly['summary']['dominant_kind']}　"
        f"零散字母：{anomaly['summary'].get('stray_letter_count', 0)}"
    )
    profile = anomaly.get("letter_profile") or {}
    if profile.get("frequency"):
        top = "、".join(f"{ch}×{count}" for ch, count in list(profile["frequency"].items())[:15])
        lines.append(f"零散字母频次：{top}")
    for region in anomaly["regions"]:
        lines.append(f"- [{region['kind']}] {region['text']}")
    return "\n".join(lines) + "\n"
