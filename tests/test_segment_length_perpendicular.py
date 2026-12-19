"""
``segment_length_perpendicular`` (Cambridge 0580 2025 specimen P4 16). Numbers only.

The generator's answers are never trusted: the three points are read back off the
card, the length checked by squaring it back against the coordinates, and the line
checked by what it must do — pass through the printed point, at right angles to
AB. Every mark is round-tripped through the verifier (with the paper's 3 sf
accuracy), the model is replayed, and the F1 predicate is exercised both ways.
"""

import re
from fractions import Fraction

import pytest
import sympy

from content.problems.segment_length_perpendicular import (
    model,
    segment_length_perpendicular,
)
from content.scope.segment_length_perpendicular import (
    segment_length_perpendicular_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.analytic_geometry import (
    template_segment_length_perpendicular,
)

_SEEDS = range(200)
_PT = re.compile(r"\((-?\d+), (-?\d+)\)")
x = sympy.Symbol("x")


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {segment_length_perpendicular.id: segment_length_perpendicular}
        )
    )


def _card(p):
    return template_segment_length_perpendicular(p, conv=CAMBRIDGE)


def _read(card):
    """A, B and P as the card prints them."""
    a, b = (tuple(map(int, m)) for m in _PT.findall(card.instruction))
    (pt,) = (tuple(map(int, m)) for m in _PT.findall(card.subparts[1].instruction))
    return a, b, pt


def test_the_length_squares_back_to_the_coordinates():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(segment_length_perpendicular.id, seed=seed).params
        (ax, ay), (bx, by), _ = _read(_card(p))
        assert p["length"] > 0, seed
        assert p["length"] ** 2 == (ax - bx) ** 2 + (ay - by) ** 2, seed


def test_the_line_is_perpendicular_to_ab_through_the_point():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(segment_length_perpendicular.id, seed=seed).params
        (ax, ay), (bx, by), (px, py) = _read(_card(p))
        line = sympy.sympify(p["line"])
        m = line.diff(x)
        assert m.free_symbols == set(), seed
        # direction (1, m) dotted with AB is zero: at right angles
        assert (bx - ax) + m * (by - ay) == 0, seed
        assert line.subs(x, px) == py, seed


def test_the_memo_prints_the_answers_it_grades():
    eng = _eng()
    for seed in range(60):
        p = eng.instantiate(segment_length_perpendicular.id, seed=seed).params
        a, b = _card(p).subparts
        assert rf"\sqrt{{{p['d2']}}}" in a.memo_steps[0], seed
        if not p["length"].is_Integer:
            sf = a.memo_steps[-1].split("=")[1].split(r"\quad")[0].strip()
            assert float(sf) == float(f"{float(p['length']):.3g}"), seed
            assert len(sf.replace(".", "").lstrip("0")) == 3, seed
        assert b.memo_steps[-1] == "y = " + b.memo_steps[-1].split("y = ")[1], seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 specimen P4 Q16: A(7, 2), B(−5, 8), through (−1, 3)
    # → AB = 13.4 (3 sf), y = 2x + 5
    g = {"A": (7, 2), "B": (-5, 8), "P": (-1, 3)}
    blank = {k: None for k in ("d2", "length", "m_ab", "m_perp", "c", "line")}
    from content.problems.segment_length_perpendicular import OPS, _asks
    from problem_instantiation_tool.model import ProblemModel, replay

    r = replay(ProblemModel("s", g, _asks(blank)), OPS)
    assert r["d2"] == 180 and f"{float(r['length']):.1f}" == "13.4"
    assert r["m_ab"] == Fraction(-1, 2) and sympy.expand(r["line"] - (2 * x + 5)) == 0


def test_the_model_replays_to_the_graded_values():
    eng = _eng()
    for seed in range(50):
        p = eng.instantiate(segment_length_perpendicular.id, seed=seed).params
        m = model(p)
        assert [(a.key, list(a.answers)) for a in m.asks] == [
            ("length", ["d2", "length"]),
            ("line", ["m_ab", "m_perp", "c", "line"]),
        ]
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


def _rate(inst, *answers):
    steps = [SubmittedStep(str(a)) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def _first_surd(eng):
    for seed in _SEEDS:
        inst = eng.instantiate(segment_length_perpendicular.id, seed=seed)
        if not inst.params["length"].is_Integer:
            return inst
    raise AssertionError("no surd length in the seeds")


def test_marks_round_trip_through_the_verifier():
    inst = _first_surd(_eng())
    p = inst.params
    keys = ("d2", "length", "m_ab", "m_perp", "c", "line")
    assert _rate(inst, *(p[k] for k in keys)).marks_awarded == 7
    # a correct answer earns its part's method marks (Cambridge: full marks)
    assert _rate(inst, -1, p["length"], -1, -1, -1, p["line"]).marks_awarded == 7
    # method alone earns its marks when the answer goes wrong
    assert _rate(inst, p["d2"], -1, p["m_ab"], p["m_perp"], -1, -1).marks_awarded == 3


def test_the_length_takes_three_significant_figures():
    inst = _first_surd(_eng())
    v = float(inst.params["length"])
    sf = float(f"{v:.3g}")
    assert _rate(inst, -1, sf).marks_awarded == 3
    assert _rate(inst, -1, round(v, 1) + 0.2).marks_awarded == 0
    assert _rate(inst, -1, round(v)).marks_awarded == 0 or round(v) == sf


def test_the_parts_split_their_marks_as_the_source_does():
    p = _eng().instantiate(segment_length_perpendicular.id, seed=1).params
    a, b = _card(p).subparts
    assert [(s.marks, s.auto_marks) for s in (a, b)] == [(3, 3), (4, 4)]


def test_integer_lengths_and_integer_lines_occur():
    eng = _eng()
    whole, integral = False, False
    for seed in range(1000):
        p = eng.instantiate(segment_length_perpendicular.id, seed=seed).params
        whole |= p["length"].is_Integer
        integral |= p["m_perp"].is_Integer and p["c"].is_Integer
    assert whole and integral


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(segment_length_perpendicular.id, seed=seed)
        assert segment_length_perpendicular_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"A": (3, 4), "B": (3, -2)}, "vertical"),
        ({"A": (3, 4), "B": (-1, 4)}, "horizontal"),
        ({"P": (11, 0)}, "P = (11, 0)"),
        ({"A": (1.5, 2)}, "A = (1.5, 2)"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(segment_length_perpendicular.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in segment_length_perpendicular_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[segment_length_perpendicular.id].template
        is template_segment_length_perpendicular
    )
