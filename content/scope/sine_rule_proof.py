"""In-scope predicates (F1) for the problems in
``content.problems.sine_rule_proof``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import re

from content.problems.sine_rule_proof import sine_rule_proof
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_SINE_FORM = re.compile(r"\\frac\{\\sin ([A-Z])\}\{([a-z])\}")
_SIDE_FORM = re.compile(r"\\frac\{([a-z])\}\{\\sin ([A-Z])\}")


@in_scope_of(sine_rule_proof)
def sine_rule_proof_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a triangle on the axes, one vertex at the origin, one on the
    positive x-axis and the apex above, with the two sides from the apex labelled;
    prove the sine rule for the two base angles. The tutee drops the height and
    equates its two expressions. In scope when the letters are three, distinct and
    clear of the axes' and the height's, each labelled side is named by the vertex
    it is opposite, the statement pairs each base angle with its own opposite side
    (in either form), and the apex is over the base so the height's foot lies on it
    — independently of the generator."""
    p = instance.params
    o, a, r = p["origin"], p["axis"], p["apex"]
    reasons = []
    if len({o, a, r}) != 3:
        reasons.append(f"the vertices {o}, {a}, {r} are not distinct")
    if {o, a, r} & set("HIOXY"):
        reasons.append("a vertex takes the axes' or the height's letter")
    if p["foot"] in (o, a, r):
        reasons.append(f"the foot {p['foot']} is a vertex")
    want = {r + o: a.lower(), r + a: o.lower()}
    if p["side_labels"] != want:
        reasons.append(f"the sides are labelled {p['side_labels']}, not {want}")
    lhs, _, rhs = p["statement_latex"].partition("=")
    pairs = []
    for half in (lhs, rhs):
        if m := _SINE_FORM.fullmatch(half):
            pairs.append(("sin", m[1], m[2]))
        elif m := _SIDE_FORM.fullmatch(half):
            pairs.append(("side", m[2], m[1]))
        else:
            reasons.append(f"cannot read {half}")
    if len(pairs) == 2:
        if pairs[0][0] != pairs[1][0]:
            reasons.append("the two sides of the statement mix forms")
        if {v for _, v, _ in pairs} != {o, a}:
            reasons.append("the statement is not about the two base angles")
        if any(v.lower() != side for _, v, side in pairs):
            reasons.append("an angle is paired with a side not opposite it")
    x, y = p["apex_xy"]
    if not (0 < x < p["base"] and y > 0):
        reasons.append(f"the apex ({x}; {y}) is not over the base")
    return reasons
