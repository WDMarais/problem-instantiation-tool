"""
Independent oracle for the two determine-the-equation parabola problems
(``parabola_from_graph``, ``parabola_from_turning_point``).

The generators build the answer *forward* from chosen features (intercepts+a, or
vertex+a). These tests re-read the features *back* out of the baked, expanded
polynomial with SymPy — a different computation — and assert they match what the
sketch would label. Agreement corroborates that the graph a student sees and the
answer the verifier grades describe the same parabola (the display-only contract).

They also pin the wire-only well-posedness invariant (``a`` is always recoverable)
and that each template emits an inline graph plus a full show-the-method memo.
"""

from __future__ import annotations

import sympy

from content.problems.parabola_from_graph import parabola_from_graph
from content.problems.parabola_from_turning_point import parabola_from_turning_point
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.functions import (
    template_parabola_from_graph,
    template_parabola_from_turning_point,
)

_x = sympy.Symbol("x")
_ENGINE = Engine(
    registry=InMemoryRegistry(
        {p.id: p for p in (parabola_from_graph, parabola_from_turning_point)}
    )
)


def _rate(inst, expr) -> tuple[int, int]:
    attempt = SolutionAttempt(steps=[SubmittedStep(expr)])
    r = inst.verifier.rate(attempt)
    return r.marks_awarded, r.marks_possible


# ── parabola_from_graph (intercepts sketch) ─────────────────────────────────────


def test_from_graph_answer_matches_the_labelled_features():
    for seed in range(80):
        inst = _ENGINE.instantiate("parabola_from_graph", seed=seed)
        p = inst.params
        poly = sympy.Poly(p["answer"], _x)
        r1, r2, a = p["root1"], p["root2"], p["a"]
        # the expanded polynomial vanishes at both labelled x-intercepts …
        assert poly.eval(r1) == 0, (seed, p)
        assert poly.eval(r2) == 0, (seed, p)
        # … its y-intercept is the labelled one, and its lead coeff is a
        assert poly.eval(0) == p["y_intercept"], (seed, p)
        assert poly.all_coeffs()[0] == a, (seed, p)


def test_from_graph_is_always_well_posed():
    # wire-only claim: distinct nonzero roots ⇒ y-intercept a·r1·r2 ≠ 0, so a is
    # always recoverable from f(0); no draw is degenerate.
    for seed in range(80):
        p = _ENGINE.instantiate("parabola_from_graph", seed=seed).params
        assert p["root1"] != p["root2"]
        assert p["root1"] != 0 and p["root2"] != 0
        assert p["y_intercept"] != 0


def test_from_graph_verifier_accepts_baked_rejects_wrong():
    for seed in range(30):
        inst = _ENGINE.instantiate("parabola_from_graph", seed=seed)
        p = inst.params
        assert _rate(inst, p["answer"]) == (3, 3)
        # drop the leading coefficient: correct iff a really is 1
        forgot_a = sympy.expand((_x - p["root1"]) * (_x - p["root2"]))
        awarded, _ = _rate(inst, forgot_a)
        assert (awarded == 3) == (p["a"] == 1)


# ── parabola_from_turning_point (vertex sketch) ─────────────────────────────────


def test_from_turning_point_answer_matches_the_labelled_features():
    for seed in range(80):
        inst = _ENGINE.instantiate("parabola_from_turning_point", seed=seed)
        p = inst.params
        expr, vx, vy, a = p["answer"], p["vertex_x"], p["vertex_y"], p["a"]
        # vertex: f(p) = q and the derivative vanishes there
        assert sympy.expand(expr.subs(_x, vx)) == vy, (seed, p)
        assert sympy.diff(expr, _x).subs(_x, vx) == 0, (seed, p)
        # y-intercept and lead coeff match the labels
        assert expr.subs(_x, 0) == p["y_intercept"], (seed, p)
        assert sympy.Poly(expr, _x).all_coeffs()[0] == a, (seed, p)


def test_from_turning_point_is_always_well_posed():
    # wire-only claim: vertex off the y-axis (p ≠ 0) ⇒ f(0) = a·p² + q ≠ q, so a
    # is always recoverable.
    for seed in range(80):
        p = _ENGINE.instantiate("parabola_from_turning_point", seed=seed).params
        assert p["vertex_x"] != 0
        assert p["y_intercept"] != p["vertex_y"]


def test_from_turning_point_verifier_accepts_baked_rejects_wrong():
    for seed in range(30):
        inst = _ENGINE.instantiate("parabola_from_turning_point", seed=seed)
        p = inst.params
        assert _rate(inst, p["answer"]) == (3, 3)
        forgot_a = sympy.expand((_x - p["vertex_x"]) ** 2 + p["vertex_y"])
        awarded, _ = _rate(inst, forgot_a)
        assert (awarded == 3) == (p["a"] == 1)


# ── templates emit a graph + a full memo ────────────────────────────────────────


def test_templates_emit_inline_graph_and_full_memo():
    specs = [
        ("parabola_from_graph", template_parabola_from_graph),
        ("parabola_from_turning_point", template_parabola_from_turning_point),
    ]
    for pid, template in specs:
        params = _ENGINE.instantiate(pid, seed=3).params
        full = template(params, detail="full")
        short = template(params, detail="short")
        assert full.graph_svg and full.graph_svg.lstrip().startswith("<svg")
        assert len(full.worked_steps) == 3, pid  # method, pin a, expand
        assert len(short.worked_steps) == 1, pid  # answer only
        # the coefficient-pinning step is always present (the a = 1 lesson)
        assert any(r"\Rightarrow\; a =" in s for s in full.worked_steps), pid


# ── the problem models ──────────────────────────────────────────────────────────

_FAMILIES = ("parabola_from_graph", "parabola_from_turning_point")
_TERMS = ("square_coeff", "x_coeff", "const")


def _model(pid, seed):
    from content.problems.parabola_from_graph import model as roots_model
    from content.problems.parabola_from_turning_point import model as vertex_model

    model = {"parabola_from_graph": roots_model}.get(pid, vertex_model)
    return model(_ENGINE.instantiate(pid, seed=seed).params)


def _fresh_curve(pid, p):
    # numbers only: the curve through the labelled features with a solved afresh
    # from the y-intercept
    a = sympy.Symbol("a")
    if pid == "parabola_from_graph":
        curve = a * (_x - p["root1"]) * (_x - p["root2"])
    else:
        curve = a * (_x - p["vertex_x"]) ** 2 + p["vertex_y"]
    (a_val,) = sympy.solve(curve.subs(_x, 0) - p["y_intercept"], a)
    return curve.subs(a, a_val)


def test_model_answer_matches_the_labelled_features():
    for pid in _FAMILIES:
        for seed in range(60):
            p = _ENGINE.instantiate(pid, seed=seed).params
            got = _model(pid, seed).answers()
            assert tuple(got) == _TERMS
            f = sum(c * _x**n for c, n in zip(got.values(), (2, 1, 0)))
            assert sympy.expand(f - _fresh_curve(pid, p)) == 0, (pid, seed)


def test_the_one_ask_answers_the_coefficients_of_the_graded_expression():
    # the verifier's one step (3 marks) takes the whole expression; the model holds
    # its coefficients, so that the brackets are not their own expansion
    for pid, problem in zip(
        _FAMILIES, (parabola_from_graph, parabola_from_turning_point)
    ):
        assert [(a.key, a.answers) for a in _model(pid, 1).asks] == [
            ("equation", _TERMS)
        ]
        assert problem.verifier_spec["param_key"] == "answer"


def test_every_named_move_input_resolves():
    for pid in _FAMILIES:
        for seed in range(40):
            m = _model(pid, seed)
            known = set(m.givens)
            for ask in m.asks:
                known |= set(ask.givens)
                for move in ask.moves:
                    for value in move.inputs.values():
                        names = value if isinstance(value, tuple) else (value,)
                        for name in names:
                            if isinstance(name, str):
                                assert name in known, (pid, seed, move.op, name)
                    known |= set(move.results)


def test_replaying_the_shared_ops_gives_every_stored_result():
    # the draw spaces are small (168 and 288 draws), so 600 seeds cover nearly all
    from content.steps.parabola import OPS
    from problem_instantiation_tool.model import replay, same

    for pid in _FAMILIES:
        for seed in range(600):
            m = _model(pid, seed)
            got = replay(m, OPS)
            for name, value in m.results().items():
                assert same(got[name], value), (pid, seed, name, got[name], value)


def test_a_left_as_1_is_followed_through_to_the_equation():
    # numbers only: the student skips pinning a and takes a = 1, then writes and
    # expands that curve honestly
    from content.steps.parabola import OPS
    from problem_instantiation_tool.model import check

    for pid in _FAMILIES:
        for seed in range(40):
            p = _ENGINE.instantiate(pid, seed=seed).params
            if p["a"] == 1:
                continue
            if pid == "parabola_from_graph":
                f = (_x - p["root1"]) * (_x - p["root2"])
            else:
                f = (_x - p["vertex_x"]) ** 2 + p["vertex_y"]
            slipped = sympy.Poly(f, _x).all_coeffs()
            typed = {"a": 1, "f": f, **dict(zip(_TERMS, slipped))}
            status = {v.name: v.status for v in check(_model(pid, seed), OPS, typed)}
            # opposite roots leave no x term, whatever a is
            no_x_term = p.get("root1", 0) == -p.get("root2", 1)
            assert status == {
                "a": "wrong",
                "f": "follow_through",
                "square_coeff": "follow_through",
                "x_coeff": "correct" if no_x_term else "follow_through",
                "const": "follow_through",
            }, (pid, seed)
