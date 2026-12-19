"""V0.2 pinyin recovery engine tests.

Covers: normal pinyin, repeated letters, irregular spaces, c/v anomaly
runs, digits and punctuation, competing segmentations, unrecognized
characters, and source traceability.
"""

from key2chinese.pinyin_engine import (
    OPAQUE,
    SYLLABLE,
    UNKNOWN,
    decode_text,
)
from key2chinese.pinyin_syllables import is_valid_syllable


def _candidate(result, name):
    return next(c for c in result.candidates if c.name == name)


def _syllables(candidate):
    return [t.text for t in candidate.tokens if t.kind == SYLLABLE]


# --------------------------------------------------------------------------- #
# 1. Normal pinyin
# --------------------------------------------------------------------------- #


def test_normal_pinyin_stream_is_recognized():
    result = decode_text("ni hao shi jie")
    cand = _candidate(result, "join_collapse_all")
    assert _syllables(cand) == ["ni", "hao", "shi", "jie"]


def test_attached_pinyin_without_spaces_is_recognized():
    result = decode_text("nihao")
    cand = _candidate(result, "join_collapse_all")
    assert _syllables(cand) == ["ni", "hao"]


# --------------------------------------------------------------------------- #
# 2. Repeated letters
# --------------------------------------------------------------------------- #


def test_repeated_letters_are_collapsed_under_aggressive_hypothesis():
    result = decode_text("n n i h h a o")
    cand = _candidate(result, "join_collapse_all")
    assert _syllables(cand) == ["ni", "hao"]


def test_repetition_is_kept_as_a_competing_hypothesis():
    # The conservative candidate must not silently collapse repeats.
    result = decode_text("n n i h h a o")
    raw = _candidate(result, "raw_keep_spaces")
    joined = _candidate(result, "join_collapse_all")
    assert _syllables(raw) != _syllables(joined)
    assert _syllables(joined) == ["ni", "hao"]


# --------------------------------------------------------------------------- #
# 3. Irregular spaces
# --------------------------------------------------------------------------- #


def test_irregular_whitespace_tokens_are_preserved():
    result = decode_text("ni  hao   shi")
    spaces = [t.text for t in result.candidates[0].tokens if t.kind == "whitespace"]
    assert "  " in spaces
    assert "   " in spaces


def test_irregular_spaces_can_be_joined_under_a_hypothesis():
    result = decode_text("ni  hao   shi")
    cand = _candidate(result, "join_collapse_all")
    assert _syllables(cand) == ["ni", "hao", "shi"]


# --------------------------------------------------------------------------- #
# 4. c/v anomaly sequences
# --------------------------------------------------------------------------- #


def test_pure_cv_run_is_flagged_and_not_deleted():
    source = "v v v c c"
    result = decode_text(source)
    cand = _candidate(result, "join_collapse_all")
    opaque = [t for t in cand.tokens if t.kind == OPAQUE]
    assert len(opaque) == 1
    assert opaque[0].text == "vvvcc"
    assert len(opaque[0].source_indices) == 5
    # Original characters are still present in the untouched source.
    assert result.original == source
    assert set(result.original) >= {"v", "c"}


def test_cv_mixed_with_letters_is_not_treated_as_pure_noise():
    result = decode_text("cv z h i")
    kinds = [t.kind for t in result.candidates[0].tokens]
    assert OPAQUE in kinds
    assert SYLLABLE in kinds or UNKNOWN in kinds


# --------------------------------------------------------------------------- #
# 5. Digits and punctuation
# --------------------------------------------------------------------------- #


def test_digits_and_punctuation_are_preserved_verbatim():
    result = decode_text("123, !?ni")
    cand = result.candidates[0]
    digits = [t.text for t in cand.tokens if t.kind == "digit"]
    punct = [t.text for t in cand.tokens if t.kind == "punct"]
    assert digits == ["123"]
    assert punct == [",", "!?"]


def test_digit_positions_are_mapped():
    result = decode_text("a 9 b")
    digit = next(t for t in result.candidates[0].tokens if t.kind == "digit")
    assert digit.source_indices == [2]


# --------------------------------------------------------------------------- #
# 6. Competing segmentations
# --------------------------------------------------------------------------- #


def test_competing_syllable_parses_are_retained_as_alternatives():
    result = decode_text("xian")
    cand = _candidate(result, "join_collapse_all")
    first = next(t for t in cand.tokens if t.kind == SYLLABLE)
    assert first.text == "xian"
    assert "xi an" in first.alternatives


def test_every_hypothesis_is_present():
    result = decode_text("ni hao")
    names = {c.name for c in result.candidates}
    assert names == {
        "raw_keep_spaces",
        "collapse_all_keep_spaces",
        "collapse_keep_cv_keep_spaces",
        "join_collapse_all",
        "join_collapse_keep_cv",
    }


# --------------------------------------------------------------------------- #
# 7. Unrecognized characters
# --------------------------------------------------------------------------- #


def test_unrecognized_fragment_is_kept_as_unknown():
    result = decode_text("qxz")
    cand = _candidate(result, "join_collapse_all")
    unknown = [t for t in cand.tokens if t.kind == UNKNOWN]
    assert [t.text for t in unknown] == ["q", "x", "z"]
    assert all(t.confidence == 0.0 for t in unknown)


def test_unknown_fragment_keeps_original_characters():
    result = decode_text("qxz")
    unknown = [t for t in result.candidates[0].tokens if t.kind == UNKNOWN]
    assert "".join(t.text for t in unknown) == "qxz"


# --------------------------------------------------------------------------- #
# 8. Traceability and non-mutation
# --------------------------------------------------------------------------- #


def test_source_indices_are_in_range_and_cover_the_original():
    source = "ni 9 hao!"
    result = decode_text(source)
    for cand in result.candidates:
        covered: list[int] = []
        for token in cand.tokens:
            for idx in token.source_indices:
                assert 0 <= idx < len(source)
                covered.append(idx)
        assert sorted(covered) == list(range(len(source)))


def test_original_text_is_returned_untouched():
    source = "d d i y i g e e 123 !"
    result = decode_text(source)
    assert result.original == source


def test_no_syllable_token_is_an_invalid_fragment():
    result = decode_text("ni hao zhu ti qxz")
    for cand in result.candidates:
        for token in cand.tokens:
            if token.kind == SYLLABLE:
                assert is_valid_syllable(token.text)


# --------------------------------------------------------------------------- #
# 8b. Bare vowel aliases and case insensitivity
# --------------------------------------------------------------------------- #


def test_bare_vowel_alias_is_kept_as_weak_hypothesis():
    result = decode_text("i")
    cand = _candidate(result, "join_collapse_all")
    token = next(t for t in cand.tokens if t.kind == SYLLABLE)
    assert token.text == "i"
    assert token.syllable == "yi"
    assert token.confidence <= 0.4
    assert "shorthand" in token.note.lower()


def test_alias_in_mixed_cluster_is_resolved_to_canonical_syllable():
    result = decode_text("ki")
    cand = _candidate(result, "join_collapse_all")
    unknown = [t.text for t in cand.tokens if t.kind == UNKNOWN]
    syl = [t for t in cand.tokens if t.kind == SYLLABLE]
    assert unknown == ["k"]
    assert len(syl) == 1
    assert syl[0].syllable == "yi"


def test_syllable_matching_is_case_insensitive():
    result = decode_text("Ni Hao")
    cand = _candidate(result, "join_collapse_all")
    assert _syllables(cand) == ["Ni", "Hao"]
    assert [t.syllable for t in cand.tokens if t.kind == SYLLABLE] == ["ni", "hao"]


# --------------------------------------------------------------------------- #
# 9. Prompt sample end-to-end
# --------------------------------------------------------------------------- #


def test_prompt_sample_under_aggressive_join_hypothesis():
    sample = (
        "1 2 3 1 5 9\n"
        "v v v v v v v v\n"
        "d d i y i g e e\n"
        "z z h u t i\n"
        "h u i z z z o u"
    )
    result = decode_text(sample)
    cand = _candidate(result, "join_collapse_all")
    assert _syllables(cand) == ["di", "yi", "ge", "zhu", "ti", "hui", "zou"]
    opaque = [t for t in cand.tokens if t.kind == OPAQUE]
    assert len(opaque) == 1
    assert len(opaque[0].source_indices) == 8
