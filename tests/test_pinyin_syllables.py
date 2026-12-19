from key2chinese.pinyin_syllables import (
    MAX_SYLLABLE_LEN,
    canonical_syllable,
    is_alias_syllable,
    is_valid_syllable,
    syllable_count,
)


def test_common_syllables_are_recognized():
    for syllable in ["ni", "hao", "shi", "jie", "zhu", "ti", "hui", "zou", "di", "yi", "ge"]:
        assert is_valid_syllable(syllable)


def test_compound_initial_syllables_are_recognized():
    for syllable in ["zhuang", "chuang", "shui", "zhong", "xiong", "jue"]:
        assert is_valid_syllable(syllable)


def test_invalid_fragments_are_rejected():
    for fragment in ["qxz", "zz", "bh", "pv", "aaa", "x", ""]:
        assert not is_valid_syllable(fragment)


def test_table_is_nonempty_and_bounded():
    assert syllable_count() > 300
    assert MAX_SYLLABLE_LEN == 6


def test_bare_vowel_aliases_are_tolerated():
    assert is_valid_syllable("i")
    assert is_valid_syllable("u")
    assert is_alias_syllable("i")
    assert is_alias_syllable("u")
    assert canonical_syllable("i") == "yi"
    assert canonical_syllable("u") == "wu"


def test_alias_matching_is_case_insensitive():
    assert is_valid_syllable("U")
    assert canonical_syllable("U") == "wu"


def test_v_is_not_an_alias():
    assert not is_alias_syllable("v")
    assert not is_valid_syllable("v")
