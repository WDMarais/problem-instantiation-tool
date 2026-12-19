"""In-scope predicates (F1) for the problems in
``content.problems.cyclic_quad_half_angle``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.cyclic_quad_half_angle import cyclic_quad_half_angle
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cyclic_quad_half_angle)
def cyclic_quad_half_angle_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: four points on a circle at drawn positions, BC produced, the
    diagonal AC, Â₂ and Ĉ₁ in whole degrees and Â₁ = ½B̂. The tutee finds Â₁, then
    proves AD = DC. In scope when the figure is the geometry the text states: the
    four points go round the circle in the order A, B, C, D with room between
    neighbours, the givens and the relation are the drawn ones, the answer is the
    drawn Â₁, AD = DC on the drawing, and every numbered angle has room for its
    numeral — checked from the positions alone, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    a2, c1 = p["a2"], p["c1"]
    if not (isinstance(a2, int) and isinstance(c1, int)):
        return [f"the givens {a2!r}, {c1!r} are not whole degrees"]
    if p["relation"] not in ("half", "double"):
        reasons.append(f"the relation {p['relation']!r} is not a named form")
    pos = p["pos"]
    order = "ABCD"
    gaps = [(pos[order[(i + 1) % 4]] - pos[order[i]]) % 360 for i in range(4)]
    if not math.isclose(sum(gaps), 360):
        reasons.append(f"the points are not in the order {order} round the circle")
        return reasons
    if min(gaps) < 30:
        reasons.append(f"two neighbouring points are {min(gaps):g}° of arc apart")
    pt = {
        k: (math.cos(math.radians(v)), math.sin(math.radians(v)))
        for k, v in pos.items()
    }
    # E beyond C on BC produced
    pt["E"] = (2 * pt["C"][0] - pt["B"][0], 2 * pt["C"][1] - pt["B"][1])

    def angle(v: str, x: str, y: str) -> float:
        (vx, vy), (ax, ay), (bx, by) = pt[v], pt[x], pt[y]
        t = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
        return abs(math.degrees(math.atan2(math.sin(t), math.cos(t))))

    if not math.isclose(angle("A", "B", "C"), a2, abs_tol=1e-6):
        reasons.append(f"the drawn A2 is {angle('A', 'B', 'C'):.3f}°, not {a2}°")
    if not math.isclose(angle("C", "D", "E"), c1, abs_tol=1e-6):
        reasons.append(f"the drawn C1 is {angle('C', 'D', 'E'):.3f}°, not {c1}°")
    a1 = angle("A", "C", "D")
    if not math.isclose(angle("B", "A", "C"), 2 * a1, abs_tol=1e-6):
        reasons.append("the drawn angle B is not twice the drawn A1")
    if not math.isclose(float(p["answer_exterior"]), a1, abs_tol=1e-6):
        reasons.append(f"the answer {p['answer_exterior']} is not the drawn A1")
    if not math.isclose(math.dist(pt["A"], pt["D"]), math.dist(pt["D"], pt["C"])):
        reasons.append("AD and DC are not equal on the drawing")
    numbered = {
        "A1": angle("A", "C", "D"),
        "A2": angle("A", "B", "C"),
        "C1": angle("C", "D", "E"),
        "C2": angle("C", "A", "D"),
        "C3": angle("C", "B", "A"),
    }
    narrow = [k for k, v in numbered.items() if v < 15 - 1e-9]
    if narrow:
        reasons.append(f"the numbered angles {narrow} are too narrow for a numeral")
    return reasons
