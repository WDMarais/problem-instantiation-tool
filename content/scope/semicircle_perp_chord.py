"""In-scope predicates (F1) for the problems in
``content.problems.semicircle_perp_chord``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.semicircle_perp_chord import semicircle_perp_chord
from content.scope import in_scope_of
from content.scope._shared import angle_at
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(semicircle_perp_chord)
def semicircle_perp_chord_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a diameter, a chord perpendicular to it, R the midpoint of the
    chord BS, and one angle given as a letter. The tutee writes three angles in
    terms of the letter. In scope when the figure is the geometry the text states
    and the answers are the drawn angles: BD is a diameter, AS ⟂ BD meeting it
    between O and D, every numbered angle has room for its numeral, and each answer,
    at the drawn size of the given, is the drawn angle it names — checked from the
    positions alone, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    pos = p["pos"]
    pt = {
        k: (math.cos(math.radians(v)), math.sin(math.radians(v)))
        for k, v in pos.items()
    }
    pt["O"] = (0.0, 0.0)
    (ax, ay), (bx, by), (dx, dy), (sx, sy) = pt["A"], pt["B"], pt["D"], pt["S"]
    if not math.isclose(math.dist(pt["B"], pt["D"]), 2.0):
        reasons.append("BD is not a diameter")
        return reasons
    if not math.isclose((sx - ax) * (dx - bx) + (sy - ay) * (dy - by), 0, abs_tol=1e-9):
        reasons.append("AS is not perpendicular to BD")
        return reasons
    # K, where AS crosses BD: the projection of A onto the diameter
    t = ax * dx + ay * dy  # along O → D, in radii
    if not 0 < t < 1:
        reasons.append(f"AS crosses BD at {t:.3f} radii from O, not between O and D")
        return reasons
    pt["K"] = (t * dx, t * dy)
    pt["R"] = ((bx + sx) / 2, (by + sy) / 2)

    numbered = [
        angle_at(pt, "A", "B", "S"),
        angle_at(pt, "A", "S", "D"),
        angle_at(pt, "B", "A", "D"),
        angle_at(pt, "B", "D", "S"),
        angle_at(pt, "O", "B", "R"),
        angle_at(pt, "O", "R", "S"),
        angle_at(pt, "O", "K", "S"),
        angle_at(pt, "S", "K", "O"),
        angle_at(pt, "S", "O", "B"),
    ]
    if min(numbered) < 18:
        reasons.append(f"a numbered angle is {min(numbered):.1f}°, too narrow to read")
    b1, d = angle_at(pt, "B", "A", "D"), angle_at(pt, "D", "A", "B")
    given, first = (b1, d) if p["mode"] == "b1" else (d, b1)
    drawn = {
        "answer_semicircle": first,
        "answer_same_segment": angle_at(pt, "B", "D", "S"),
        "answer_isosceles": angle_at(pt, "S", "K", "O"),
    }
    x = sympy.Symbol(p["letter"])
    for key, want in drawn.items():
        expr = sympy.sympify(p[key])
        if expr.free_symbols - {x}:
            reasons.append(f"{key} {expr} is not in terms of {x}")
            continue
        got = float(expr.subs(x, given))
        if not math.isclose(got, want, abs_tol=1e-6):
            reasons.append(
                f"{key} {expr} is {got:.3f}° on the drawing, not {want:.3f}°"
            )
    return reasons
