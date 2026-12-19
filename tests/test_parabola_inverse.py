"""
First principles and the inverse of y = ax² — ``parabola_inverse`` (2024 Nov P1
8.3).

The generator's answers are never trusted: a is read off the printed f(x) and the
branch off 8.3.3's instruction. The quotient is built from the limit definition
by hand here, f′ by SymPy's own derivative, and f⁻¹ by solving x = ay² and keeping
the root of the branch's sign. Every mark is round-tripped through the verifier,
and the F1 predicate is exercised both ways. Numbers only.
"""

import re
import types

import sympy

from content.problems import parabola_inverse as module
from content.problems.parabola_inverse import parabola_inverse
from content.scope.parabola_inverse import parabola_inverse_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.calculus import template_parabola_inverse as template

_x, _y, _h = sympy.symbols("x y h")


def _all(n=200):
    eng = Engine(registry=InMemoryRegistry({parabola_inverse.id: parabola_inverse}))
    return [(s, eng.instantiate(parabola_inverse.id, seed=s)) for s in range(n)]


def _read(card):
    """(a, f⁻¹ ≤ 0?) off the card: "f(x) = -6x^2", "f^{-1}(x) \\leq 0"."""
    lead = re.fullmatch(r"f\(x\) = (-?\d*)x\^2", card.display_math).group(1)
    a = {"": 1, "-": -1}.get(lead) or int(lead)
    return a, r"\leq 0" in card.subparts[2].instruction


def _solve(card):
    """(quotient, f′, f⁻¹) recomputed from the card."""
    a, le = _read(card)
    f = a * _x**2
    quotient = sympy.expand((f.subs(_x, _x + _h) - f) / _h)
    roots = sympy.solve(sympy.Eq(_x, a * _y**2), _y)
    # f⁻¹ at x = a is ±1: keep the root with the branch's sign there
    (inverse,) = [r for r in roots if bool(r.subs(_x, a) < 0) is le]
    return quotient, sympy.diff(f, _x), inverse.subs(_y, _x)


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        quotient, derivative, inverse = _solve(template(p))
        assert sympy.expand(p["quotient"] - quotient) == 0, seed
        assert sympy.expand(p["derivative"] - derivative) == 0, seed
        assert sympy.simplify(p["inverse"] - inverse) == 0, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2024 Nov P1 Q8.3: f(x) = −6x²; f′(x) = −12x; x ≥ 0 or x ≤ 0;
    # f⁻¹ ≤ 0 gives y = −√(−x/6), x ≤ 0
    p = module.source_params()
    assert p["derivative"] == -12 * _x
    assert sympy.simplify(p["inverse"] + sympy.sqrt(-_x / 6)) == 0
    card = template(p)
    assert card.display_math == "f(x) = -6x^2"
    first, restrict, inverse = (sp.memo_steps for sp in card.subparts)
    assert first[-1].endswith("= -12x")
    assert restrict[0].startswith(r"x \geq 0 \quad \text{or} \quad x \leq 0")
    assert inverse[-1].startswith(r"y = -\sqrt{-\dfrac{x}{6}}, \quad x \leq 0")


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {p["a"] for p in ps} == set(module.COEFFICIENTS)
    assert {p["branch"] for p in ps} == {"le", "ge"}
    pairs = {(p["a"] > 0, p["branch"]) for p in ps}
    assert len(pairs) == 4


_KEYS = ("quotient", "derivative", "inverse")


def _rate(inst, **over):
    vals = {k: inst.params[k] for k in _KEYS} | over
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[k]) for k in _KEYS])
    )


def test_all_correct_scores_full_and_each_slip_loses_its_marks():
    for seed, inst in _all(60):
        p = inst.params
        full = _rate(inst)
        assert full.marks_awarded == 6 == full.marks_possible, seed
        # the power rule straight to f′: no quotient in x and h
        assert _rate(inst, quotient=p["derivative"]).marks_awarded == 3, seed
        # the other branch's root
        assert _rate(inst, inverse=-p["inverse"]).marks_awarded == 5, seed
        # √(ax) for √(x/a): the coefficient on the wrong side
        if abs(p["a"]) != 1:
            wrong = p["inverse"].subs(_x, p["a"] ** 2 * _x)
            assert _rate(inst, inverse=wrong).marks_awarded == 5, seed


def test_an_equivalent_surd_form_gets_the_mark():
    # √(x/a) rationalised is √(ax)/|a|: −√(−6x)/6 for the source's −√(−x/6)
    for seed, inst in _all(60):
        a, sign = inst.params["a"], 1 if inst.params["branch"] == "ge" else -1
        other = sign * sympy.sqrt(a * _x) / abs(a)
        assert _rate(inst, inverse=other).marks_awarded == 6, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert parabola_inverse_in_scope(inst) == [], seed


def _fake(**over):
    return types.SimpleNamespace(params=module.source_params() | over)


def test_predicate_accepts_the_source_and_the_other_branch():
    assert parabola_inverse_in_scope(_fake()) == []
    other = module.solve({"a": 4, "branch": "ge"})
    assert parabola_inverse_in_scope(types.SimpleNamespace(params=other)) == []


def test_predicate_rejects_bad_numbers_and_wrong_answers():
    p = module.source_params()
    assert parabola_inverse_in_scope(_fake(a=0))
    assert parabola_inverse_in_scope(_fake(branch="lt"))
    assert parabola_inverse_in_scope(_fake(inverse=-p["inverse"]))
    assert parabola_inverse_in_scope(_fake(derivative=-6 * _x))


def test_the_card_shows_the_method():
    for _, inst in _all(40):
        card = template(inst.params)
        assert [sp.suffix for sp in card.subparts] == ["1", "2", "3"]
        assert [sp.auto_marks for sp in card.subparts] == [5, 0, 1]
        first, _, inverse = (sp.memo_steps for sp in card.subparts)
        assert first[0].startswith(r"f'(x) = \lim_{h \to 0}")
        assert any(r"\dfrac{h(" in line for line in first)
        assert r"swap" in inverse[0] and r"\pm" in inverse[2]


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[parabola_inverse.id].template is template
