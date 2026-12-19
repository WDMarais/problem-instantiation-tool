"""
A flagpole over a horizontal triangle, two show-thats in letters —
``flagpole_sine_rule_show`` (2026 May/June P2 8.2).

The generator's answers are never trusted: the figure is built in coordinates
(B at the origin, A straight above it, C placed by θ where the card puts it, D
found where the angle at D is α), BC and DC are measured, and every printed
expression, the two targets and each memo line, is read back from its LaTeX and
evaluated at the measured angles. It is wholly hand-marked, so there is no
verifier round-trip; the F1 predicate is exercised both ways.
"""

import math
import re
import types

import pytest
import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from content.problems.flagpole_sine_rule_show import flagpole_sine_rule_show
from content.scope.flagpole_sine_rule_show import flagpole_sine_rule_show_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry

_SEEDS = range(200)
_ANGLES = ((20, 35), (35, 80), (50, 60), (70, 25), (15, 120))
_FRAC = re.compile(r"\\frac\{([^{}]*)\}\{([^{}]*)\}")
_T, _A = sympy.symbols("theta alpha")


def _eng():
    return Engine(
        registry=InMemoryRegistry({flagpole_sine_rule_show.id: flagpole_sine_rule_show})
    )


def _angle(v, p, q):
    u = [p[i] - v[i] for i in range(3)]
    w = [q[i] - v[i] for i in range(3)]
    dot = sum(a * b for a, b in zip(u, w))
    return math.acos(dot / (math.hypot(*u) * math.hypot(*w)))


def _figure(h, at, theta, alpha):
    """B, A, C, D in coordinates, with BC and DC measured."""
    t = math.radians(theta)
    B, A = (0.0, 0.0, 0.0), (0.0, 0.0, float(h))
    C = (h * math.tan(t) if at == "top" else h / math.tan(t), 0.0, 0.0)
    # D on the ray from C at θ to CB, as far out as makes the angle at D equal α
    ray = (-math.cos(t), math.sin(t), 0.0)

    def d_at(s):
        return tuple(C[i] + s * ray[i] for i in range(3))

    lo, hi = 1e-9, 1e6  # the angle at D falls as D runs out along the ray
    for _ in range(200):
        mid = (lo + hi) / 2
        if _angle(d_at(mid), B, C) > math.radians(alpha):
            lo = mid
        else:
            hi = mid
    D = d_at(lo)
    corner = A if at == "top" else C
    far = C if at == "top" else A
    assert math.isclose(_angle(corner, B, far), t)
    assert math.isclose(_angle(C, B, D), t)
    return math.dist(B, C), math.dist(D, C)


def _evaluate(latex, theta, alpha):
    s = latex.replace(r"\left(", "(").replace(r"\right)", ")").replace(r"\,", " ")
    while _FRAC.search(s):
        s = _FRAC.sub(r"((\1)/(\2))", s)
    # a ratio of one letter takes it as its argument: \cos \theta → cos(theta)
    s = re.sub(r"\\(sin|cos|tan) \\(theta|alpha)", r" \1(\2) ", s)
    for name in ("sin", "cos", "tan", "theta", "alpha"):
        s = s.replace("\\" + name, " " + name + " ")
    expr = parse_expr(
        s,
        transformations=standard_transformations
        + (implicit_multiplication_application,),
        local_dict={"theta": _T, "alpha": _A},
    )
    return float(expr.subs({_T: math.radians(theta), _A: math.radians(alpha)}))


def test_both_targets_match_the_measured_figure():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(flagpole_sine_rule_show.id, seed=seed).params
        for theta, alpha in _ANGLES:
            bc, dc = _figure(p["h"], p["at"], theta, alpha)
            assert math.isclose(_evaluate(p["bc_latex"], theta, alpha), bc), seed
            assert math.isclose(
                _evaluate(p["dc_latex"], theta, alpha), dc, rel_tol=1e-7
            ), seed


def test_every_memo_line_of_dc_keeps_its_value():
    eng = _eng()
    for seed in range(60):
        p = eng.instantiate(flagpole_sine_rule_show.id, seed=seed).params
        assert p["bc_steps"][-1] == f"BC={p['bc_latex']}", seed
        assert p["dc_steps"][-1] == f"={p['dc_latex']}", seed
        pieces = [
            piece
            for line in p["dc_steps"][2:]
            for piece in line.split("=")
            if piece and "DC" not in piece and "BC" not in piece
        ]
        assert len(pieces) == 4, seed
        for theta, alpha in _ANGLES:
            _, dc = _figure(p["h"], p["at"], theta, alpha)
            for piece in pieces:
                got = _evaluate(piece, theta, alpha)
                assert math.isclose(got, dc, rel_tol=1e-7), (seed, piece)


def test_the_source_numbers_reproduce_its_statements():
    # 2026 May/June P2 Q8.2: AB = 4, θ at A; BC = 4 tan θ and
    # DC = 4 sin θ (1 + tan θ / tan α) (numbers only)
    eng = _eng()
    for seed in range(200):
        p = eng.instantiate(flagpole_sine_rule_show.id, seed=seed).params
        if p["h"] == 4 and p["at"] == "top":
            break
    else:
        pytest.fail("the source's h and placement are never drawn")
    assert p["bc_latex"] == r"4\tan \theta"
    assert (
        p["dc_latex"] == r"4\sin \theta\left(1+\frac{\tan \theta}{\tan \alpha}\right)"
    )


def test_both_placements_and_every_height_are_drawn():
    eng = _eng()
    ps = [eng.instantiate(flagpole_sine_rule_show.id, seed=s).params for s in _SEEDS]
    assert {p["at"] for p in ps} == {"top", "elevation"}
    assert {p["h"] for p in ps} == set(range(2, 13))


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(flagpole_sine_rule_show.id, seed=seed)
        assert flagpole_sine_rule_show_in_scope(inst) == [], seed


def _source(**changes):
    p = {
        "h": 4,
        "theta_at_latex": r"B\hat{A}C",
        "bc_latex": r"4\tan \theta",
        "dc_latex": r"4\sin \theta\left(1+\frac{\tan \theta}{\tan \alpha}\right)",
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_the_predicate_accepts_the_source():
    assert flagpole_sine_rule_show_in_scope(_source()) == []


@pytest.mark.parametrize(
    "change, match",
    [
        ({"h": 1, "bc_latex": r"\tan \theta"}, "whole number"),
        ({"theta_at_latex": r"A\hat{C}B"}, "BC at"),
        (
            {"dc_latex": r"4\sin \theta\left(1+\frac{\tan \alpha}{\tan \theta}\right)"},
            "DC at",
        ),
        ({"theta_at_latex": r"A\hat{D}B"}, "θ is at"),
    ],
    ids=["h-1", "wrong-placement", "wrong-dc", "unknown-placement"],
)
def test_the_predicate_rejects_an_ill_posed_draw(change, match):
    reasons = flagpole_sine_rule_show_in_scope(_source(**change))
    assert any(match in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.trigonometry import template_flagpole_sine_rule_show

    assert (
        PROBLEMS[flagpole_sine_rule_show.id].template
        is template_flagpole_sine_rule_show
    )
