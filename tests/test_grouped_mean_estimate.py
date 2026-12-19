"""
``grouped_mean_estimate`` (Cambridge 0580 2025 Specimen P4 12). Numbers only.

The generator's answers are never trusted: the classes and frequencies are read
off the card's table, and the estimate is worked out from those mid-values. Every
mark is round-tripped through the verifier, typed as a student types it, and the
F1 predicate is exercised both ways.
"""

import re

import pytest
import sympy

from content.problems.grouped_mean_estimate import answers, grouped_mean_estimate
from content.scope.grouped_mean_estimate import grouped_mean_estimate_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE, NSC
from worksheets.grading import grade, read_value
from worksheets.templates.statistics import template_grouped_mean_estimate

_SEEDS = range(300)
_ROW = re.compile(r"(\d+) < h \\leqslant (\d+) & (\d+)")
_COUNT = re.compile(r"of (\d+) students")


def _eng():
    return Engine(
        registry=InMemoryRegistry({grouped_mean_estimate.id: grouped_mean_estimate})
    )


def _card(seed, conv=CAMBRIDGE):
    inst = _eng().instantiate(grouped_mean_estimate.id, seed=seed)
    return inst, template_grouped_mean_estimate(inst.params, conv=conv)


def _table(card):
    return [tuple(int(v) for v in row) for row in _ROW.findall(card.display_math)]


def _solve(card):
    """The estimate from the printed table: Σ f × mid-value ÷ Σ f."""
    rows = _table(card)
    total = sum(f for _, _, f in rows)
    assert total == int(_COUNT.search(card.instruction)[1])
    return sum(sympy.Rational(lo + hi, 2) * f for lo, hi, f in rows) / total


def _rate(params, typed):
    chain = build_verifier_chain(grouped_mean_estimate.verifier_spec, params)
    return chain.rate(SolutionAttempt(steps=[SubmittedStep(read_value(typed))]))


def _dec(q):
    return format(sympy.Float(q, 30), "f").rstrip("0").rstrip(".")


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert len(_table(card)) == 4, seed
        assert _solve(card) == inst.params["mean"], seed


def test_every_estimate_is_a_decimal_of_at_most_three_places():
    for seed in _SEEDS:
        mean = _eng().instantiate(grouped_mean_estimate.id, seed=seed).params["mean"]
        assert (mean * 1000).is_integer, seed


def test_the_classes_join_up_and_stay_a_students_height():
    for seed in _SEEDS:
        _, card = _card(seed)
        rows = _table(card)
        assert all(a[1] == b[0] for a, b in zip(rows, rows[1:])), seed
        assert 90 <= rows[0][0] and rows[-1][1] <= 200, seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q12: boundaries 100, 150, 160, 165, 185;
    # frequencies 7, 30, 41, 22; memo 160.375
    a = answers([100, 150, 160, 165, 185], [7, 30, 41, 22])
    assert a["mean"] == sympy.Rational("160.375")
    params = {"bounds": [100, 150, 160, 165, 185], "freqs": [7, 30, 41, 22]} | a
    assert _rate(params, "160.375").marks_awarded == 4
    assert _rate(params, "160.4").marks_awarded == 0  # exact, so given exactly
    assert _rate(params, "160.38").marks_awarded == 0


def test_every_answer_typed_as_a_decimal_scores_and_a_slip_does_not():
    for seed in _SEEDS:
        p = _eng().instantiate(grouped_mean_estimate.id, seed=seed).params
        assert _rate(p, _dec(p["mean"])).marks_awarded == 4, seed
        assert _rate(p, _dec(p["mean"] + sympy.Rational(1, 1000))).marks_awarded == 0


def test_the_reveal_gives_the_estimate_as_a_decimal():
    for seed in range(1, 41):
        p = _eng().instantiate(grouped_mean_estimate.id, seed=seed).params
        out = grade(grouped_mean_estimate.id, seed, [{"value": "0"}], reveal=True)
        assert [s["expected_value"] for s in out["steps"]] == [_dec(p["mean"])], seed


def test_the_memo_shows_the_method_and_its_ticks():
    for seed in range(40):
        inst, card = _card(seed)
        p = inst.params
        lines = card.worked_steps
        assert [line.engine for line in lines if isinstance(line, MemoLine)] == [
            1,
            1,
            1,
            1,
        ], seed
        mids = [
            _dec(sympy.Rational(a + b, 2)) for a, b in zip(p["bounds"], p["bounds"][1:])
        ]
        assert lines[0].endswith(r",\ ".join(mids)), seed
        assert lines[1].endswith(f"= {_dec(p['sum_fx'])}"), seed
        assert rf"= {_dec(p['mean'])}\ \text{{cm}}" == lines[-1], seed


def test_the_short_memo_keeps_the_division_and_the_answer():
    inst = _eng().instantiate(grouped_mean_estimate.id, seed=1)
    full = template_grouped_mean_estimate(inst.params, conv=CAMBRIDGE)
    short = template_grouped_mean_estimate(inst.params, "short", conv=CAMBRIDGE)
    assert short.worked_steps == full.worked_steps[-2:]


def test_the_table_takes_the_conventions_inequality():
    _, card = _card(1, conv=NSC)
    assert r"< h \leq " in card.display_math or r"< h \le " in card.display_math


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        inst = _eng().instantiate(grouped_mean_estimate.id, seed=seed)
        assert grouped_mean_estimate_in_scope(inst) == [], seed


def _instance(**params):
    inst = _eng().instantiate(grouped_mean_estimate.id, seed=1)
    base = {"bounds": [100, 150, 160, 165, 185], "freqs": [7, 30, 41, 22]}
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **base, **params}}
    )


@pytest.mark.parametrize(
    "params",
    [
        {"bounds": [80, 130, 140, 145, 165]},
        {"bounds": [150, 160, 170, 180, 190]},
        {"bounds": [100, 150, 160, 165, 205]},
        {"bounds": [100, 150, 150, 165, 185]},
        {"bounds": [100, 160, 170, 175, 195]},
        {"bounds": [100, 150, 157, 165, 185]},
        {"bounds": [100, 150, 160, 185]},
        {"bounds": [100.0, 150, 160, 165, 185]},
        {"freqs": [7, 30, 41, 21]},
        {"freqs": [0, 37, 41, 22]},
        {"freqs": [7, 30, 41]},
        {"freqs": [7, 30, 41, True]},
    ],
)
def test_the_predicate_names_a_draw_out_of_scope(params):
    assert grouped_mean_estimate_in_scope(_instance(**params))


def test_the_predicate_passes_the_source_numbers():
    assert grouped_mean_estimate_in_scope(_instance()) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[grouped_mean_estimate.id].template is template_grouped_mean_estimate
