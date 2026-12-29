from guesser.breaks import HARD, fits

LOST = ("", 2)


def test_surviving_signs_and_count():
    assert fits(("A", "B", "C"), (("A", 0), LOST, ("C", 0)), .2, True) == 1
    assert fits(("A", "B", "D"), (("A", 0), LOST, ("C", 0)), .2, True) == HARD
    assert fits(("A", "B", "D"), (("A", 0), LOST, ("C", 1)), .2, True) == .2
    assert fits(("A", "B", "B", "C"), (("A", 0), LOST, ("C", 0)), .2, True) == 0


def test_without_count_any_length_but_not_nothing():
    p = (("A", 0), LOST, ("C", 0)); assert fits(("A", "B", "B", "C"), p, .2, False) == 1 and fits(("A", "C"), p, .2, False) == 0
