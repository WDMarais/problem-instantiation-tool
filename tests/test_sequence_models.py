"""
Step models for ten sequence problems that had none: the two classification questions,
the five with the type word withheld, ``geo_series_in_t``, ``arith_sigma_lower_limit``
and ``quad_pattern_context_max``.

Each replays from its givens and answers exactly what is graded. The new ops are checked
against sums and terms added one at a time, and a slip is followed through.
Numbers only.
"""

import functools

import pytest
import sympy

from content.model_catalogue import MODELS
from content.steps import sequences
from problem_instantiation_tool.model import check, replay, same
from worksheets.generate import PROBLEMS
from worksheets.variants import _engine

_UNLABELED = {
    "arith_seq_nth_term_unlabeled": "arithmetic",
    "arith_seq_find_term_unlabeled": "arithmetic",
    "geo_seq_nth_term_unlabeled": "geometric",
    "geo_seq_find_term_unlabeled": "geometric",
    "quad_seq_nth_term_unlabeled": "quadratic",
}
_COMPOUND = ("geo_series_in_t", "arith_sigma_lower_limit", "quad_pattern_context_max")
_CLASSIFY = ("identify_sequence_type", "possible_sequence_types")


@functools.cache
def _draws(pid):
    return [_engine().instantiate(pid, seed=s).params for s in range(1, 61)]


def _models(pid):
    return [(p, MODELS[pid].model(p)) for p in _draws(pid)]


def _status(pid, p, typed):
    fam = MODELS[pid]
    return {v.name: v.status for v in check(fam.model(p), fam.ops, typed)}


@pytest.mark.parametrize("pid", (*_UNLABELED, *_COMPOUND, *_CLASSIFY))
def test_the_model_replays(pid):
    for i, (_, m) in enumerate(_models(pid)):
        got = replay(m, MODELS[pid].ops)
        assert all(same(got[k], v) for k, v in m.results().items()), i


@pytest.mark.parametrize("pid", _COMPOUND)
def test_the_model_answers_what_is_graded(pid):
    graded: dict = {}
    for s in PROBLEMS[pid].problem.verifier_spec:
        graded.setdefault(s["part"], []).append(s["param_key"])
    for _, m in _models(pid)[:5]:
        assert {a.key: list(a.answers) for a in m.asks if a.answers} == graded


@pytest.mark.parametrize("pid, kind", _UNLABELED.items())
def test_the_type_comes_first_then_the_labelled_method(pid, kind):
    name = pid.removesuffix("_unlabeled")
    labeled = MODELS[name if name in MODELS else f"{name}_formula"]
    for p, m in _models(pid):
        (ask,), (known,) = m.asks, labeled.model(p).asks
        assert ask.moves[0].op == "type_of"
        assert m.results()["type"] == kind
        assert ask.moves[1:] == known.moves and ask.answers == known.answers


def test_the_type_is_read_off_the_terms():
    # worked by hand: constant first differences, ratios, second differences, none
    for terms, one, every in (
        ((3, 7, 11, 15), "arithmetic", {"arithmetic"}),
        ((3, 6, 12, 24), "geometric", {"geometric"}),
        ((2, 5, 10, 17), "quadratic", {"quadratic"}),
        ((1, 2, 4, 9), "neither", set()),
        ((0, 0, 4, 9), "neither", set()),
        ((2, 6, 18), "geometric", {"geometric", "quadratic"}),
        ((0, 1, 4), "quadratic", {"quadratic"}),
        ((5, 5, 5), "arithmetic", {"arithmetic", "geometric"}),
    ):
        d = sequences.differences_of(terms)
        tests = (d, sequences.ratios(terms), sequences.differences_of(d))
        assert sequences.type_of(terms) == one, terms
        assert sequences.types_that_fit(*tests) == every, terms


def test_a_wrong_difference_is_followed_to_the_type_it_would_give():
    p = next(p for p in _draws("identify_sequence_type") if p["answer"] == "arithmetic")
    m = MODELS["identify_sequence_type"].model(p).results()
    d, q = m["differences"], m["quotients"]
    slip = (*d[:-1], d[-1] + 1)
    second = tuple(b - a for a, b in zip(slip, slip[1:]))
    typed = {"differences": slip, "quotients": q, "second": second, "answer": "neither"}
    got = _status("identify_sequence_type", p, typed)
    assert got["differences"] == "wrong"
    assert got["second"] == got["answer"] == "follow_through"


def test_the_three_terms_in_t_are_geometric_at_the_value_found():
    for p, m in _models("geo_series_in_t"):
        got = m.results()
        (t,) = got["t_values"]
        a, b, c = (t + u for u in p["u"])
        assert (a, b, c) == got["numbers"] and b * b == a * c and 0 not in (a, b, c)


def test_the_lower_limit_gives_the_printed_sum_term_by_term():
    for p, m in _models("arith_sigma_lower_limit"):
        got = m.results()
        run = [p["alpha"] * i + p["beta"] for i in range(got["k"], p["upper"] + 1)]
        assert sum(run) == p["S"]
        assert run[-1] == got["last"]
        assert len(run) == got["n_terms"].subs(sympy.Symbol("k"), got["k"])


def test_the_pattern_turns_at_its_largest_value_and_mirrors_about_it():
    for p, m in _models("quad_pattern_context_max"):
        got, n = m.results(), sympy.Symbol("n")
        run = [got["T_n"].subs(n, i) for i in range(1, 2 * got["n_max"])]
        assert run[:3] == list(p["terms"])
        assert max(run) == got["max"] == run[got["n_max"] - 1]
        assert [i for i, v in enumerate(run, 1) if v == run[p["i"] - 1]] == [
            p["i"],
            got["again"],
        ]


def test_a_wrong_turning_point_is_followed_to_the_second_time():
    p = _draws("quad_pattern_context_max")[0]
    typed = {"n_max": p["n_max"] + 1, "again": p["again"] + 2}
    got = _status("quad_pattern_context_max", p, typed)
    assert (got["n_max"], got["again"]) == ("wrong", "follow_through")


def test_the_new_ops_refuse_what_they_cannot_do():
    k, t = sympy.symbols("k t")
    with pytest.raises(sequences.NotATermError):
        sequences.lower_limit(11 - k, 2 * k, 20, 7)  # no whole k
    with pytest.raises(sequences.NoUniqueXError):
        sequences.equal_ratios((k, t, 1))  # two letters
