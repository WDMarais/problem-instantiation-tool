"""
An exponential through a point — ``exponential_point_image`` (2024 Nov P1 Q4).

The generator's answers are never trusted: q is read off the printed f, B off the
stem and C's height off 4.4. a is solved from B with SymPy's own solver (the
positive real root), C's x by solving a^x + q = y_C in logs, and the sketch's
intercepts by substitution. Every mark is round-tripped through the verifier, and
the F1 predicate is exercised both ways. Numbers only.
"""

import re
import types

import sympy

from content.problems import exponential_point_image as module
from content.problems.exponential_point_image import exponential_point_image
from content.scope.exponential_point_image import exponential_point_image_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.functions import template_exponential_point_image as template

_x, _a = sympy.symbols("x a")
R = sympy.Rational


def _all(n=200):
    eng = Engine(
        registry=InMemoryRegistry({exponential_point_image.id: exponential_point_image})
    )
    return [(s, eng.instantiate(exponential_point_image.id, seed=s)) for s in range(n)]


def _num(tex: str) -> sympy.Rational:
    """'- \\frac{5}{9}' → −5/9, '11' → 11."""
    tex = tex.replace(" ", "")
    m = re.fullmatch(r"(-?)\\frac\{(\d+)\}\{(\d+)\}", tex)
    if m:
        return R(int(m.group(2)), int(m.group(3))) * (-1 if m.group(1) else 1)
    return R(tex)


def _read(card):
    """(q, k, y_B, y_C) off the card."""
    q = int(re.fullmatch(r"f\(x\) = a\^x ([+-]) (\d+)", card.display_math).group(2))
    q = -q if "- " in card.display_math else q
    k, y_b = re.search(r"B\((-?\d+);\\ (.+?)\)\$", card.instruction).groups()
    y_c = re.search(r"where \$y = (.+?)\$", card.subparts[3].instruction).group(1)
    return q, int(k), _num(y_b), _num(y_c)


def _solve(card):
    """(a, x_C, C', y-intercept, x-intercept or None) recomputed from the card."""
    q, k, y_b, y_c = _read(card)
    (a,) = [r for r in sympy.solve(_a**k + q - y_b, _a) if r.is_real and r > 0]
    x_c = sympy.nsimplify(sympy.log(y_c - q) / sympy.log(a))
    x_int = sympy.nsimplify(sympy.log(-q) / sympy.log(a)) if q < 0 else None
    return a, x_c, (y_c, x_c), 1 + q, x_int


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        card = template(p)
        a, x_c, image, y0, x_int = _solve(card)
        assert p["a"] == a, seed
        assert p["x_c"] == x_c, seed
        assert tuple(p["image"]) == image, seed
        assert p["range"] == sympy.Interval.open(_read(card)[0], sympy.oo), seed
        assert p["y_intercept"] == y0, seed
        assert p.get("x_intercept") == x_int, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2024 Nov P1 Q4: f(x) = a^x − 1, B(2; −5/9): a = 2/3; y > −1; (0; 0), y = −1;
    # C at y = 19/8: x = −3, C' = (19/8; −3)
    p = module.source_params()
    assert p["a"] == R(2, 3)
    assert p["range"] == sympy.Interval.open(-1, sympy.oo)
    assert (p["y_intercept"], p["asymptote"], p["x_intercept"]) == (0, -1, 0)
    assert p["x_c"] == -3 and tuple(p["image"]) == (R(19, 8), -3)
    card = template(p)
    assert card.display_math == "f(x) = a^x - 1"
    assert card.subparts[3].memo_steps[-1] == r"C'(\frac{19}{8};\ -3)"


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {p["a"] for p in ps} == set(module.BASES)
    assert {p["B"][0] for p in ps} == set(module.B_AT)
    assert {p["x_c"] for p in ps} == set(module.C_AT)
    above = sum(p["q"] > 0 for p in ps)
    assert 60 < above < 140  # a quarter with no x-intercept
    assert any(p["q"] < -1 for p in ps)  # an x-intercept off the origin


_KEYS = ("a", "range", "x_c", "image")


def _rate(inst, **over):
    vals = {k: inst.params[k] for k in _KEYS} | over
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[k]) for k in _KEYS])
    )


def test_all_correct_scores_full_and_each_slip_loses_its_mark():
    for seed, inst in _all(60):
        p = inst.params
        full = _rate(inst)
        assert full.marks_awarded == 4 == full.marks_possible, seed
        # a^k for a: the root not taken
        k = p["B"][0]
        assert _rate(inst, a=p["a"] ** k).marks_awarded == 3, seed
        # the range on the wrong side of the asymptote
        wrong = sympy.Interval.open(-sympy.oo, p["q"])
        assert _rate(inst, range=wrong).marks_awarded == 3, seed
        # C itself, not its image
        if p["x_c"] != p["y_c"]:
            assert _rate(inst, image=(p["x_c"], p["y_c"])).marks_awarded == 3, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert exponential_point_image_in_scope(inst) == [], seed


def _fake(**over):
    return types.SimpleNamespace(params=module.source_params() | over)


def test_predicate_accepts_the_source_and_a_shift_above():
    assert exponential_point_image_in_scope(_fake()) == []
    other = module.draw(3, 2, -2, 1)
    assert exponential_point_image_in_scope(types.SimpleNamespace(params=other)) == []


def test_predicate_rejects_bad_numbers():
    # B on the asymptote's wrong side, a C whose x is not whole, a base of 1
    assert exponential_point_image_in_scope(_fake(B=(2, -2)))
    assert exponential_point_image_in_scope(_fake(y_c=R(5, 2)))
    assert exponential_point_image_in_scope(_fake(B=(2, 0)))
    # an x-intercept that is a log: q = −2 with a = 2/3
    assert exponential_point_image_in_scope(_fake(q=-2, B=(2, R(4, 9) - 2)))


def test_the_card_shows_the_method():
    for _, inst in _all(40):
        card = template(inst.params)
        assert [sp.suffix for sp in card.subparts] == ["1", "2", "3", "4"]
        assert [sp.auto_marks for sp in card.subparts] == [1, 1, 0, 2]
        sketch = card.subparts[2]
        assert sketch.memo_svg and "<svg" in sketch.memo_svg
        assert any("asymptote" in line for line in sketch.memo_steps)
        # 4.4 writes both sides with base a
        assert card.subparts[3].memo_steps[1].count("^") == 2


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[exponential_point_image.id].template is template
