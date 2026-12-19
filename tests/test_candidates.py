"""V0.3 hanzi candidate generation tests."""

from key2chinese.candidates import reconstruct, resolve_all
from key2chinese.lexicon import load_lexicon
from key2chinese.pinyin_engine import decode_text


def _result(text: str, hypothesis: str = "join_collapse_all"):
    decoded = decode_text(text)
    return next(
        r for r in resolve_all(decoded) if r.source_hypothesis == hypothesis
    )


def _syllables(result):
    return [t for t in result.tokens if t.kind == "syllable"]


# --------------------------------------------------------------------------- #
# Lexicon sanity
# --------------------------------------------------------------------------- #


def test_lexicon_covers_common_syllables_and_words():
    lex = load_lexicon()
    assert lex.syllable_count > 400
    assert lex.word_key_count > 10_000
    assert "你" in lex.chars_for("ni")
    assert "你好" in lex.word_for(("ni", "hao"))


# --------------------------------------------------------------------------- #
# Character candidates
# --------------------------------------------------------------------------- #


def test_single_syllable_yields_ordered_hanzi_candidates():
    result = _result("ni")
    token = _syllables(result)[0]
    assert token.hanzi == "你"
    assert "你" in token.hanzi_candidates
    assert len(token.hanzi_candidates) > 1


def test_word_sequence_is_word_supported():
    result = _result("ni hao")
    syllables = _syllables(result)
    assert len(syllables) == 2
    assert all(t.word_supported for t in syllables)
    assert not any(t.speculative for t in syllables)
    assert result.best_text.replace(" ", "") == "你好"


def test_word_alternatives_are_kept_per_position():
    result = _result("zhu ti")
    by_text = {t.text: t for t in _syllables(result)}
    assert {"主", "柱", "猪"} <= set(by_text["zhu"].hanzi_candidates)
    assert {"题", "体", "蹄"} <= set(by_text["ti"].hanzi_candidates)


def test_bare_vowel_alias_resolves_against_canonical_lexicon():
    result = _result("i")
    token = _syllables(result)[0]
    assert token.syllable == "yi"
    assert token.hanzi_candidates
    assert token.speculative is True
    assert token.word_supported is False


def test_isolated_guess_is_flagged_speculative():
    result = _result("hui zou")
    for token in _syllables(result):
        assert token.speculative is True
        assert token.word_supported is False
        assert token.hanzi_confidence == 0.35
        assert token.hanzi is not None


# --------------------------------------------------------------------------- #
# Preservation of non-pinyin content
# --------------------------------------------------------------------------- #


def test_unknown_fragment_kept_without_hanzi():
    result = _result("qxz ni")
    unknown = [t for t in result.tokens if t.kind == "unknown"]
    assert [t.text for t in unknown] == ["q", "x", "z"]
    assert all(t.hanzi is None and t.hanzi_candidates == [] for t in unknown)


def test_digits_punctuation_and_opaque_run_are_untouched():
    result = _result("v v v 123, !")
    opaque = [t for t in result.tokens if t.kind == "opaque"]
    digits = [t for t in result.tokens if t.kind == "digit"]
    punct = [t for t in result.tokens if t.kind == "punct"]
    assert len(opaque) == 1
    assert len(opaque[0].source_indices) == 3
    assert digits[0].text == "123"
    assert [t.text for t in punct] == [",", "!"]
    for token in result.tokens:
        if token.kind != "syllable":
            assert token.hanzi is None
            assert token.hanzi_confidence is None


def test_source_mapping_survives_hanzi_resolution():
    decoded = decode_text("ni 9 hao!")
    before = [
        (t.kind, t.text, tuple(t.source_indices))
        for candidate in decoded.candidates
        for t in candidate.tokens
    ]
    results = resolve_all(decoded)
    after = [
        (t.kind, t.text, tuple(t.source_indices))
        for result in results
        for t in result.tokens
    ]
    assert before == after


def test_line_break_keeps_boundary_in_output():
    result = _result("ni hao\nhao ni")
    assert "\n" in result.best_text


def test_reconstruct_leaves_original_untouched():
    source = "ni hao 123"
    output = reconstruct(source)
    assert output["original"] == source


# --------------------------------------------------------------------------- #
# Confidence levels
# --------------------------------------------------------------------------- #


def test_word_supported_confidence_is_higher_than_isolated():
    word_result = _result("ni hao")
    isolated_result = _result("hui zou")
    word_conf = [t.hanzi_confidence for t in _syllables(word_result)]
    isolated_conf = [t.hanzi_confidence for t in _syllables(isolated_result)]
    assert min(word_conf) > max(isolated_conf)
    assert set(word_conf) == {0.75}
