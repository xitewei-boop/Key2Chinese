"""V0.5 view-model tests (Streamlit-free)."""

import json

from key2chinese.view import build_view, to_json, to_txt


def test_build_view_assembles_all_layers():
    view = build_view("ni hao zhu ti")
    assert view["original"] == "ni hao zhu ti"
    assert len(view["results"]) == 5
    assert len(view["comparison"]) == 5
    assert "anomaly" in view
    assert view["anomaly"]["summary"]["region_count"] >= 1


def test_comparison_rows_carry_counts():
    view = build_view("ni hao")
    row = view["comparison"][0]
    assert set(row) == {
        "hypothesis",
        "best_text",
        "syllable_count",
        "word_supported",
        "speculative",
    }
    assert row["syllable_count"] == 2


def test_token_rows_mark_undecoded_and_speculative():
    view = build_view("qxz ni hao\nvv")
    result = next(r for r in view["results"] if r["hypothesis"] == "join_collapse_all")
    by_kind = {token["kind"]: token for token in result["tokens"]}
    assert by_kind["unknown"]["undecoded"] is True
    assert by_kind["opaque"]["undecoded"] is True
    assert not by_kind["syllable"]["undecoded"]


def test_original_text_is_untouched():
    source = "ni 9 hao!"
    view = build_view(source)
    assert view["original"] == source


def test_to_json_round_trips():
    view = build_view("ni hao")
    payload = json.loads(to_json(view))
    assert payload["original"] == "ni hao"
    assert len(payload["results"]) == 5


def test_to_txt_lists_hypotheses_and_anomaly():
    view = build_view("123\nvvv\nni hao")
    report = to_txt(view)
    assert "【策略】" in report
    assert "【异常分析】" in report
    assert "digit_run" in report and "cv_run" in report


def test_to_txt_can_filter_one_hypothesis():
    view = build_view("ni hao")
    filtered = to_txt(view, hypothesis="join_collapse_all")
    assert "join_collapse_all" in filtered
    assert "raw_keep_spaces" not in filtered
