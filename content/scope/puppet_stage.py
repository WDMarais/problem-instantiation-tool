"""In-scope predicates (F1) for the problems in
``content.problems.puppet_stage``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.puppet_stage import puppet_stage
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(puppet_stage)
def puppet_stage_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a vertical rectangle ABCD of a given area with AB : BC = 1 : r
    on the edge BC of a horizontal base, KB̂C = β and BK̂C = κ in the base; AB
    (a show-that), AC, KC, and KÂC given AB = BK. The tutee solves the area for
    AB, then Pythagoras, the sine rule, Pythagoras and the cosine rule. In scope
    when AB is a whole number, the base triangle closes (β + κ < 180°), BK from
    the printed angles is AB to within the rounding of κ (so "if AB = BK" agrees
    with the base), AC and KC agree with the printed numbers, and KÂC agrees
    with the angle between AK and AC with the stage placed in coordinates (no
    cosine rule) — independently of the generator."""
    p = instance.params
    reasons = []
    area, r, beta, kappa = p["area"], p["r"], p["beta"], float(p["kappa"])
    ab = math.sqrt(area / r)
    if not math.isclose(ab, round(ab)):
        reasons.append(f"AB = √({area}/{r}) is not a whole number")
    if beta + kappa >= 180:
        reasons.append(f"β + κ = {beta + kappa}°: the base triangle does not close")
        return reasons
    bc = r * ab
    rad = math.radians
    bk = bc * math.sin(rad(180 - beta - kappa)) / math.sin(rad(kappa))
    if not math.isclose(bk, ab, rel_tol=0.005):
        reasons.append(f"BK = {bk:.3f} from the base, not AB = {ab:g}")
    if not math.isclose(float(p["answer_ac"]), math.hypot(ab, bc), rel_tol=1e-9):
        reasons.append(f"AC = {p['answer_ac']}, not √(AB² + BC²)")
    kc = bc * math.sin(rad(beta)) / math.sin(rad(kappa))
    if abs(float(p["answer_kc"]) - kc) > 0.006:
        reasons.append(f"KC = {p['answer_kc']}, the sine rule gives {kc:.4f}")
    # the stage in coordinates: B at the origin, BC along x, up is z, K in front
    A = (0.0, 0.0, ab)
    C = (bc, 0.0, 0.0)
    K = (ab * math.cos(rad(beta)), -ab * math.sin(rad(beta)), 0.0)
    u = [k - a for k, a in zip(K, A)]
    v = [c - a for c, a in zip(C, A)]
    dot = sum(x * y for x, y in zip(u, v))
    angle = math.degrees(math.acos(dot / (math.hypot(*u) * math.hypot(*v))))
    # the printed κ is rounded to 0,1°, which moves the sine rule's KC and so the
    # cosine rule's angle by up to 0,17° (β = 124°, r = 2) off the exact stage
    if abs(float(p["answer_kac"]) - angle) > 0.25:
        reasons.append(f"KÂC = {p['answer_kac']}°, the vectors give {angle:.3f}°")
    return reasons
