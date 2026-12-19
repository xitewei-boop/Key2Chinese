from key2chinese import analyze_text


def test_original_non_whitespace_characters_are_preserved_in_compact_candidate():
    source = "w w o   c c v v  1 2 !"
    candidate = analyze_text(source)[0]
    assert candidate.text == "wwo" + "ccvv12!"


def test_aggressive_candidate_collapses_repeated_letters():
    candidates = {item.name: item for item in analyze_text("w w o z z h i")}
    assert candidates["collapse_all_letter_runs"].text == "wozhi"


def test_c_and_v_can_be_preserved_as_a_separate_signal():
    candidates = {item.name: item for item in analyze_text("c c v v z z h i")}
    assert candidates["collapse_except_c_v"].text == "ccvvzhi"


def test_uppercase_c_and_v_are_preserved_as_well():
    candidates = {item.name: item for item in analyze_text("C C V V z z h i")}
    assert candidates["collapse_except_c_v"].text == "CCVVzhi"


def test_digits_and_punctuation_survive_all_candidates():
    source = "a a 2 0 2 5 , !"
    for candidate in analyze_text(source):
        for ch in ["2", "0", "5", ",", "!"]:
            assert ch in candidate.text


def test_normalize_spaces_keeps_word_boundaries():
    candidates = {item.name: item for item in analyze_text("ni   hao\tshi jie")}
    assert candidates["normalize_spaces"].text == "ni hao shi jie"


def test_original_text_is_not_mutated():
    source = "a a 1 !"
    analyze_text(source)
    assert source == "a a 1 !"
