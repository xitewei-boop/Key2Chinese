from key2chinese.segments import (
    DIGIT,
    HANZI,
    LETTER,
    PUNCT,
    WHITESPACE,
    segment_text,
)


def test_segments_letters_digits_punctuation_and_space():
    segments = segment_text("ni 12!ab")
    kinds = [seg.kind for seg in segments]
    assert kinds == [LETTER, WHITESPACE, DIGIT, PUNCT, LETTER]


def test_segment_indices_are_inclusive_exclusive_and_complete():
    segments = segment_text("a1 b")
    assert segments[0].start == 0 and segments[0].end == 1
    assert segments[1].start == 1 and segments[1].end == 2
    assert segments[2].start == 2 and segments[2].end == 3
    # Every original index is covered exactly once.
    covered = [idx for seg in segments for idx in seg.indices]
    assert covered == list(range(4))


def test_hanzi_is_classified_separately():
    segments = segment_text("你好ni")
    assert segments[0].kind == HANZI
    assert segments[0].text == "你好"
    assert segments[1].kind == LETTER


def test_cv_only_flag():
    letter_segments = [seg for seg in segment_text("cv vx") if seg.kind == LETTER]
    assert letter_segments[0].is_cv_only is True
    assert letter_segments[1].is_cv_only is False
