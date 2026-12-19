"""In-scope predicates (F1) for the problems in
``content.problems.double_angle_tan_graph``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.double_angle_tan_graph import double_angle_tan_graph
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(double_angle_tan_graph)
def double_angle_tan_graph_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = a·fn(2x) drawn on [−135°; 135°], g(x) = tan 2x ± 1 to
    sketch; f's period, f shifted to h, h's range, and where (tan 2x ± 1)·f(x)
    (or (∓1 − tan 2x)·f(x)) is ≥ 0 or ≤ 0 on one half. The tutee reads the period,
    reduces the shift, and splits the half at the zeros and asymptotes. In scope
    when the period is 180°, h is one ±sin or ±cos of 2x (no phase left) equal to
    f moved the printed way, the range is [−|a|; |a|], the zeros are exactly the
    x in the half where tan 2x = ∓1, and the set holds exactly the half-degrees
    where the product is defined and has the sign — checked in floats on a
    half-degree scan, independently of the generator."""
    p = instance.params
    reasons = []
    fn, a, q, sigma = p["fn"], p["a"], p["q"], p["sigma"]
    lo, hi = {"pos": (0, 135), "neg": (-135, 0)}[p["half"]]
    if p["answer_period"] != 180:
        reasons.append(f"the period is {p['answer_period']}, not 180°")
    if abs(q) != 1:
        reasons.append(f"q = {q}: tan 2x = {-q} has no half-degree roots")
    x = sympy.Symbol("x")
    h = sympy.sympify(p["answer_shift"])
    if h.has(sympy.pi) or len(h.atoms(sympy.sin, sympy.cos)) != 1:
        reasons.append(f"h = {h} is not one ratio of 2x")

    def f_at(deg: float) -> float:
        r = math.radians(2 * deg)
        return a * (math.cos(r) if fn == "cos" else math.sin(r))

    for deg in (7.0, 31.0, 58.0, 100.0):
        got = float(h.subs(x, math.radians(deg)))
        if not math.isclose(got, f_at(deg + p["shift"]), abs_tol=1e-9):
            reasons.append(f"h({deg}°) = {got:.6f}, not f({deg}° + {p['shift']}°)")
            break
    if p["answer_range"] != sympy.Interval(-abs(a), abs(a)):
        reasons.append(f"the range is {p['answer_range']}, not [−{abs(a)}; {abs(a)}]")
    roots = [
        step / 2
        for step in range(2 * lo, 2 * hi + 1)
        if (step / 2 * 2) % 180 != 90
        and math.isclose(math.tan(math.radians(step)), -q, abs_tol=1e-9)
    ]
    if sorted(float(z) for z in p["answer_zeros"]) != roots:
        reasons.append(f"the zeros are {p['answer_zeros']}, the scan gives {roots}")
    want = 1 if p["rel"] == "ge" else -1
    answer = p["answer_sign"]
    pieces = answer.args if isinstance(answer, sympy.Union) else (answer,)
    spans = []
    for i in pieces:  # a lone point is a closed span of no width
        if isinstance(i, sympy.FiniteSet):
            spans += [(float(v), float(v), False, False) for v in i]
        else:
            spans.append((float(i.start), float(i.end), i.left_open, i.right_open))

    def in_set(deg: float) -> bool:
        return any(
            (s < deg if l_open else s <= deg) and (deg < e if r_open else deg <= e)
            for s, e, l_open, r_open in spans
        )

    for step in range(2 * lo, 2 * hi + 1):
        deg = step / 2
        defined = (2 * deg) % 180 != 90
        if defined:
            prod = sigma * (math.tan(math.radians(2 * deg)) + q) * f_at(deg)
            holds = want * prod >= -1e-9
        else:
            holds = False
        if in_set(deg) != holds:
            reasons.append(f"x = {deg}°: in the set is wrong (defined: {defined})")
            break
    return reasons
