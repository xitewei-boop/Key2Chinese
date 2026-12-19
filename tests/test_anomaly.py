"""V0.4 anomaly encoding analysis tests."""

from key2chinese.anomaly import analyze


# --------------------------------------------------------------------------- #
# c/v sequences
# --------------------------------------------------------------------------- #


def test_cv_run_is_recorded_and_not_deleted():
    source = "v v v c c"
    report = analyze(source)
    assert len(report.cv_runs) == 1
    run = report.cv_runs[0]
    assert run.text == "vvvcc"
    assert run.v_count == 3
    assert run.c_count == 2
    assert len(run.source_indices) == 5
    assert report.original == source


def test_cv_chars_are_counted_in_summary():
    report = analyze("v v c")
    assert report.summary["cv_run_count"] == 1
    assert report.summary["cv_char_count"] == 3


# --------------------------------------------------------------------------- #
# Digit sequences
# --------------------------------------------------------------------------- #


def test_digit_sequences_are_aggregated_across_spaces():
    report = analyze("1 2 3 1 5 9")
    assert [d.text for d in report.digit_runs] == ["123159"]
    assert report.digit_runs[0].value == 123159
    assert report.summary["digit_char_count"] == 6


def test_long_digit_sequence_value_is_optional():
    report = analyze("1234567890123456")
    assert report.digit_runs[0].value is None


# --------------------------------------------------------------------------- #
# Special symbols
# --------------------------------------------------------------------------- #


def test_symbol_inventory_is_preserved():
    report = analyze("ni hao !?@#")
    assert [s.text for s in report.symbol_runs] == ["!?@#"]
    assert report.summary["symbol_char_count"] == 4


# --------------------------------------------------------------------------- #
# Repeated-letter patterns
# --------------------------------------------------------------------------- #


def test_repetition_rle_is_computed_over_joined_letters():
    report = analyze("d d i y i g e e")
    repeated = {(run.char, run.length) for run in report.repetition.repeated_runs}
    assert ("d", 2) in repeated
    assert ("e", 2) in repeated
    assert report.repetition.max_run_length == 2
    assert report.repetition.letter_char_count == 8
    assert 0 < report.repetition.repeated_char_ratio <= 1


def test_clean_letters_have_no_repeated_runs():
    report = analyze("ni hao")
    assert report.repetition.repeated_runs == []
    assert report.repetition.max_run_length == 0


# --------------------------------------------------------------------------- #
# Stray letter profile
# --------------------------------------------------------------------------- #


def test_stray_letter_profile_excludes_cv_and_counts_frequency():
    report = analyze("ni hao vv c x")
    profile = report.letter_profile
    assert profile.stray_char_count == 6  # n i h a o x
    assert profile.cv_char_count == 3  # v v c
    assert profile.frequency["x"] == 1
    assert profile.frequency["n"] == 1
    assert "v" not in profile.frequency
    assert "c" not in profile.frequency
    assert report.summary["stray_letter_count"] == 6
    assert report.summary["stray_letter_types"] == len(profile.frequency)


def test_letter_profile_is_sorted_by_frequency_desc():
    report = analyze("bb a ccc dd")
    frequency = report.letter_profile.frequency
    assert list(frequency.items())[0] == ("b", 2)
    assert "c" not in frequency  # c/v family excluded


# --------------------------------------------------------------------------- #
# Region classification
# --------------------------------------------------------------------------- #


def test_regions_are_classified_by_dominant_pattern():
    report = analyze("123\nvvv\nni hao")
    kinds = [region.kind for region in report.regions]
    assert kinds == ["digit_run", "cv_run", "pinyin"]
    assert report.summary["heterogeneous"] is True
    assert report.summary["dominant_kind"] == "pinyin"


def test_mixed_region_keeps_all_classes():
    report = analyze("ni123")
    region = report.regions[0]
    assert region.kind == "mixed"
    assert set(region.classes) == {"pinyin", "digit_run"}


def test_line_break_closes_region():
    report = analyze("ni hao\nzhu ti")
    assert len(report.regions) == 2
    assert all(region.kind == "pinyin" for region in report.regions)


def test_unknown_character_class_is_preserved():
    report = analyze("ni ★ hao")
    region = report.regions[0]
    assert "unknown" in region.classes
    assert "★" in region.text


# --------------------------------------------------------------------------- #
# Traceability and non-mutation
# --------------------------------------------------------------------------- #


def test_all_indices_are_in_range_and_source_is_untouched():
    source = "ni 9 hao! vv"
    report = analyze(source)
    runs = report.cv_runs + report.digit_runs + report.symbol_runs
    for run in runs:
        assert all(0 <= idx < len(source) for idx in run.source_indices)
    assert report.original == source


def test_region_spans_are_in_range():
    source = "123 vvv ni"
    report = analyze(source)
    for region in report.regions:
        assert 0 <= region.start < region.end <= len(source)
        assert source[region.start : region.end] == region.text
