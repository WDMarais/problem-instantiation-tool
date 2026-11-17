"""FSRS state folded from evidence, and a day's route from it (numbers only)."""

from __future__ import annotations

from problem_instantiation_tool.evidence import Evidence
from route.items import BOOKKEEPING, item_skills, programme
from route.schedule import DayConfig, fold, plan_day


def _ev(skill: str, day: int, outcome: str = "pass") -> Evidence:
    return Evidence(skill, "p", "a", 1, day, outcome, "check", "correct")


def _attempt(key: str, day: int, outcome: str = "pass") -> list[Evidence]:
    return [_ev(s, day, outcome) for s in item_skills(key)]


def test_passes_lengthen_the_interval_and_a_fail_shortens_it():
    good = fold([_ev("x", 0), _ev("x", 2)])["x"]
    lapsed = fold([_ev("x", 0), _ev("x", 2, "fail")])["x"]
    assert good.due_day > lapsed.due_day > 2
    assert (good.reviews, good.lapses) == (2, 0)
    assert (lapsed.reviews, lapsed.lapses) == (2, 1)


def test_one_fail_on_a_day_makes_the_day_a_fail_and_one_review():
    s = fold([_ev("x", 0), _ev("x", 0, "fail"), _ev("x", 0)])["x"]
    assert (s.reviews, s.lapses) == (1, 1)


def test_fold_does_not_depend_on_ledger_order():
    ledger = [_ev("x", 5, "fail"), _ev("x", 0), _ev("x", 2)]
    assert (
        fold(ledger)["x"].due_day
        == fold(sorted(ledger, key=lambda e: e.day))["x"].due_day
    )


def test_a_first_day_is_new_items_from_the_front_of_the_programme():
    r = plan_day([], 0, DayConfig(max_items=6, new_items=2))
    assert (r.due, r.reviews, r.uncovered) == ((), (), ())
    first = programme()[0].key
    assert r.new[0] == first
    assert len(r.new) == 2
    # the second new item brings a skill the first didn't
    assert set(item_skills(r.new[1])) - set(item_skills(first))


def test_a_due_skill_is_covered_by_an_item_that_exercises_it():
    key = "arith_seq_find_n/which_term"
    ledger = _attempt(key, 0)
    r = plan_day(ledger, 30)
    assert set(r.due) == set(item_skills(key))
    covered = {s for k in r.reviews for s in item_skills(k)}
    assert set(r.due) <= covered
    assert r.uncovered == ()
    # one item covers all three; the route doesn't serve three
    assert len(r.reviews) == 1


def test_nothing_is_due_before_its_day():
    ledger = _attempt("arith_seq_find_n/which_term", 0)
    assert plan_day(ledger, 1).due == ()


def test_a_full_day_says_what_did_not_fit():
    ledger = [e for it in programme() for e in _attempt(it.key, 0)]
    r = plan_day(ledger, 60, DayConfig(max_items=2, new_items=2))
    assert len(r.reviews) == 2 and r.new == ()
    covered = {s for k in r.reviews for s in item_skills(k)}
    assert set(r.uncovered) == set(r.due) - covered
    assert r.uncovered


def test_bookkeeping_skills_are_never_due_for_their_own_sake():
    ledger = [e for it in programme() for e in _attempt(it.key, 0)]
    r = plan_day(ledger, 60, DayConfig(max_items=50))
    assert BOOKKEEPING and not BOOKKEEPING & set(r.due)


def test_the_most_fragile_skill_comes_first():
    a, b = "arith_seq_find_term/term", "geo_seq_find_term/term"
    ledger = _attempt(a, 0) + _attempt(b, 0) + _attempt(b, 3, "fail")
    r = plan_day(ledger, 40)
    assert r.due[0] in item_skills(b)
    assert r.reviews[0] == b
