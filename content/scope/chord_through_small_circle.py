"""In-scope predicates (F1) for the problems in
``content.problems.chord_through_small_circle``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.chord_through_small_circle import chord_through_small_circle
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(chord_through_small_circle)
def chord_through_small_circle_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a larger circle about O, a smaller circle on its radius OB as
    diameter, and the larger circle's chord AB cutting the smaller again at M; then
    AB (as √AB²) and one of OM, OB. The tutee names OM̂B = 90° (∠ in semi-circle),
    halves AB for MB (line from centre ⊥ chord) and takes the other of OM, OB by
    Pythagoras. In scope when the right angle is 90° for its reason, the length
    solved from the printed AB² and the given is a positive whole number that is
    the answer, and the drawing is that figure: A and B on the larger circle, M on
    the chord and the smaller circle with OM ⊥ AB, the drawn OM : OB the printed
    ratio, and M neither on O nor crowding B — checked from the drawn points alone,
    independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    ob, om, ab_sq, mode = p["R"], p["a"], p["ab_sq"], p["mode"]
    if not all(isinstance(n, int) and n > 0 for n in (ob, om, ab_sq)):
        return [f"OB, OM, AB² = {ob!r}, {om!r}, {ab_sq!r} are not positive wholes"]
    if mode not in ("OB", "OM"):
        return [f"the mode {mode!r} is not a named one"]
    lab = p["labels"]
    letters = [lab[k] for k in ("A", "B", "M")]
    if len(set(letters)) != 3 or {"O", "I"} & set(letters) or lab["O"] != "O":
        reasons.append(f"the letters {lab!r} are not three distinct point letters")
    if p["answer_right"] != 90 or p["reason_right"] != "angle_in_semicircle":
        reasons.append("the right angle is not 90° (∠ in semi-circle)")
    # MB = ½AB; OB² = OM² + MB², solved for whichever is asked
    mb_sq = sympy.Rational(ab_sq, 4)
    want = sympy.sqrt(om**2 + mb_sq) if mode == "OB" else sympy.sqrt(ob**2 - mb_sq)
    drawn = ob if mode == "OB" else om  # the asked length, as the draw has it
    if not (want.is_integer and want > 0):
        reasons.append(f"the length solved is {want}, not one positive whole value")
    elif want != drawn:
        reasons.append(f"the solved {want} does not fit the drawn OB {ob}, OM {om}")
    if p["answer_length"] != want:
        reasons.append(f"the answer {p['answer_length']} is not the solved {want}")
    pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
    o, a, b, m = pt["O"], pt["A"], pt["B"], pt["M"]
    r_big = math.dist(o, b)
    if not math.isclose(math.dist(o, a), r_big, rel_tol=1e-9):
        reasons.append("A is not on the larger circle")
    centre = ((o[0] + b[0]) / 2, (o[1] + b[1]) / 2)
    if not math.isclose(math.dist(centre, m), r_big / 2, rel_tol=1e-9):
        reasons.append("M is not on the smaller circle")
    ab = math.dist(a, b)
    if not math.isclose(math.dist(a, m) + math.dist(m, b), ab, rel_tol=1e-9):
        reasons.append("M is not on the chord AB")
    dot = (m[0] - o[0]) * (b[0] - a[0]) + (m[1] - o[1]) * (b[1] - a[1])
    if abs(dot) > 1e-9 * r_big * ab:
        reasons.append("OM is not perpendicular to AB")
    if not math.isclose(math.dist(o, m) / r_big, om / ob, rel_tol=1e-9):
        reasons.append(f"the drawn OM : OB is not the printed {om} : {ob}")
    if not 0.3 <= om / ob <= 0.9:
        reasons.append(f"OM : OB = {om} : {ob} leaves no label room at O or M")
    return reasons
