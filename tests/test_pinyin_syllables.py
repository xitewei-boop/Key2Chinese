from key2chinese.pinyin_syllables import (
    MAX_SYLLABLE_LEN,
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
