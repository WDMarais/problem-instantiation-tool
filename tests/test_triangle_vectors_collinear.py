"""
``triangle_vectors_collinear`` (Cambridge 0580 2025 Specimen P4 22). Numbers only.

The generator's answers are never trusted: the two ratios are read off the card's
stem and MQ off part (b), and the vectors are worked out in coordinates (a and b
as the axes) from those. Every engine mark is round-tripped through the verifier,
typed as a student types it; (b)'s marks are checked to be the hand's. The F1
predicate is exercised both ways.
"""

import re
from fractions import Fraction

import pytest
import sympy

from content.problems.triangle_vectors_collinear import (
    answers,
    triangle_vectors_collinear,
)
from content.scope.triangle_vectors_collinear import triangle_vectors_collinear_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE
from worksheets.grading import read_value
from worksheets.templates.analytic_geometry import (
    template_triangle_vectors_collinear,
    vec_tex,
)

_SEEDS = range(300)
_OM = re.compile(r"\$OM : MB = (\d+) : (\d+)\$")
_BN = re.compile(r"\$BN : NA = (\d+) : (\d+)\$")
_MQ = re.compile(r"\\overrightarrow\{MQ\} = ([^$]+)\$")
_TERM = re.compile(r"([+-]?)\s*(?:\\tfrac\{(\d+)\}\{(\d+)\}|(\d+))?\\mathbf\{([ab])\}")
a, b = sympy.symbols("a b")


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {triangle_vectors_collinear.id: triangle_vectors_collinear}
        )
    )


def _card(seed):
    inst = _eng().instantiate(triangle_vectors_collinear.id, seed=seed)
    return inst, template_triangle_vectors_collinear(inst.params, conv=CAMBRIDGE)


def _parts(card):
    return {sp.part: sp for sp in card.subparts}


def _read_vec(tex):
    """A printed combination of bold a and b, as (a, b) coefficients."""
    coef = {"a": Fraction(0), "b": Fraction(0)}
    terms = _TERM.findall(tex)
    assert terms, tex
    for sign, num, den, whole, sym in terms:
        c = Fraction(int(num), int(den)) if num else Fraction(int(whole or 1))
        coef[sym] += -c if sign == "-" else c
    return coef["a"], coef["b"]


def _solve(card):
    """AN, MN and OQ in coordinates, from the printed ratios and MQ."""
    om, mb = (int(v) for v in _OM.search(card.instruction).groups())
    bn, na = (int(v) for v in _BN.search(card.instruction).groups())
    A, B = (Fraction(1), Fraction(0)), (Fraction(0), Fraction(1))
    M = tuple(Fraction(om, om + mb) * v for v in B)
    N = tuple(bv + Fraction(bn, bn + na) * (av - bv) for av, bv in zip(A, B))
    an = tuple(n - x for n, x in zip(N, A))
    mn = tuple(n - m for n, m in zip(N, M))
    mq = _read_vec(_MQ.search(_parts(card)["show"].instruction)[1])
    oq = tuple(m + q for m, q in zip(M, mq))
    return an, mn, mq, oq


def _sym(pair):
    return (
        sympy.Rational(pair[0].numerator, pair[0].denominator) * a
        + sympy.Rational(pair[1].numerator, pair[1].denominator) * b
    )


def _rate(params, typed):
    chain = build_verifier_chain(triangle_vectors_collinear.verifier_spec, params)
    return chain.rate(
        SolutionAttempt(steps=[SubmittedStep(read_value(t)) for t in typed])
    )


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        an, mn, _, _ = _solve(card)
        assert sympy.expand(_sym(an) - inst.params["side"]) == 0, seed
        assert sympy.expand(_sym(mn) - inst.params["route"]) == 0, seed


def test_the_printed_mq_puts_q_on_oa_past_a_and_past_n():
    for seed in _SEEDS:
        _, card = _card(seed)
        _, mn, mq, oq = _solve(card)
        assert oq[1] == 0 and oq[0] > 1, seed  # on OA's line, beyond A
        lam = mq[0] / mn[0]
        assert mq[1] == lam * mn[1] and lam > 1, seed  # along MN, beyond N


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q22: ratios 2 : 1 and 2 : 1; memo
    # (a)(i) 1/3(t − p), (a)(ii) 2/3 p − 1/3 t, (b) KM = −2/3 t + 4/3 p, OM = 4/3 p
    # (our a for its p, our b for its t)
    r = answers(om=2, mb=1, bn=2, na=1)
    assert r["side"] == (b - a) / 3
    assert r["route"] == sympy.Rational(2, 3) * a - b / 3
    assert r["mq"] == sympy.Rational(4, 3) * a - sympy.Rational(2, 3) * b
    assert r["oq"] == sympy.Rational(4, 3) * a
    params = {"om": 2, "mb": 1, "bn": 2, "na": 1} | r
    assert _rate(params, ["1/3b - 1/3a", "2/3a - 1/3b"]).marks_awarded == 4
    assert _rate(params, ["(b-a)/3", "(2a-b)/3"]).marks_awarded == 4
    assert _rate(params, ["1/3(a-b)", "2/3a + 1/3b"]).marks_awarded == 0


def test_every_answer_typed_as_printed_scores_and_a_sign_slip_does_not():
    for seed in _SEEDS:
        p = _eng().instantiate(triangle_vectors_collinear.id, seed=seed).params
        typed = [sympy.sstr(p["side"]), sympy.sstr(p["route"])]
        assert _rate(p, typed).marks_awarded == 4, seed
        slipped = [sympy.sstr(-p["side"]), sympy.sstr(p["route"].subs(b, -b))]
        assert _rate(p, slipped).marks_awarded == 0, seed


def test_the_parts_are_numbered_and_split_as_the_source():
    _, card = _card(1)
    parts = _parts(card)
    assert [sp.suffix for sp in card.subparts] == ["(a)(i)", "(a)(ii)", "(b)"]
    assert {k: (sp.marks, sp.auto_marks) for k, sp in parts.items()} == {
        "side": (2, 2),
        "route": (2, 2),
        "show": (2, 0),
    }


def test_the_memo_shows_the_method_and_its_ticks():
    for seed in range(40):
        inst, card = _card(seed)
        p = inst.params
        parts = _parts(card)
        ticks = {
            k: (
                sum(x.engine for x in sp.memo_steps if isinstance(x, MemoLine)),
                sum(x.hand for x in sp.memo_steps if isinstance(x, MemoLine)),
            )
            for k, sp in parts.items()
        }
        assert ticks == {"side": (2, 0), "route": (2, 0), "show": (0, 2)}, seed
        assert parts["side"].memo_steps[-1].endswith(vec_tex(p["side"])), seed
        assert parts["route"].memo_steps[-1] == f"= {vec_tex(p['route'])}", seed
        assert vec_tex(p["oq"]) in parts["show"].memo_steps[-1], seed


@pytest.mark.parametrize(
    ("expr", "tex"),
    [
        (a + b, r"\mathbf{a} + \mathbf{b}"),
        (-a - b, r"-\mathbf{a} - \mathbf{b}"),
        (2 * a - b / 3, r"2\mathbf{a} - \tfrac{1}{3}\mathbf{b}"),
        (sympy.Rational(4, 3) * a, r"\tfrac{4}{3}\mathbf{a}"),
        (-sympy.Rational(1, 2) * b, r"-\tfrac{1}{2}\mathbf{b}"),
    ],
)
def test_a_vector_prints_a_first_in_bold(expr, tex):
    assert vec_tex(expr) == tex


def test_the_diagram_places_m_and_n_and_labels_the_triangle():
    for seed in range(20):
        _, card = _card(seed)
        svg = card.graph_svg
        for name in ("O", "A", "B", "M", "N", "a", "b"):
            assert re.search(rf">{name}</text>", svg), (seed, name)
        for name in ("a", "b"):  # a vector's name upright and bold
            label = re.search(rf"<text [^>]*>{name}</text>", svg)[0]
            assert 'font-weight="bold"' in label and "italic" not in label, seed


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        inst = _eng().instantiate(triangle_vectors_collinear.id, seed=seed)
        assert triangle_vectors_collinear_in_scope(inst) == [], seed


def _instance(**params):
    inst = _eng().instantiate(triangle_vectors_collinear.id, seed=1)
    base = {"om": 2, "mb": 1, "bn": 2, "na": 1}
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **base, **params}}
    )


@pytest.mark.parametrize(
    "params",
    [
        {"om": 0},
        {"mb": 6},
        {"bn": 1.5},
        {"na": True},
        {"om": 2, "mb": 4},
        {"bn": 3, "na": 3},
        {"om": 1, "mb": 1, "bn": 1, "na": 1},  # MN parallel to OA
        {"om": 1, "mb": 3, "bn": 1, "na": 2},  # meets OA behind O
    ],
)
def test_the_predicate_names_a_draw_out_of_scope(params):
    assert triangle_vectors_collinear_in_scope(_instance(**params))


def test_the_predicate_passes_the_source_numbers():
    assert triangle_vectors_collinear_in_scope(_instance()) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[triangle_vectors_collinear.id].template
        is template_triangle_vectors_collinear
    )
