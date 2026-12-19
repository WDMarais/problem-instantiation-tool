"""In-scope predicates (F1) for the problems in
``content.problems.touching_circles_similar``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.touching_circles_similar import touching_circles_similar
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(touching_circles_similar)
def touching_circles_similar_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two circles touching internally at A, chords AB and AC of the
    larger cutting the smaller at D and E, the tangents at A and at C meeting at G,
    DE produced meeting GC at H, AD : AB = m : n and one of AE, EC. The tutee proves
    two similarities and finds the other length. In scope when the figure is the
    geometry the text states and the length is the drawn one: H falls on GC
    strictly between C and G (with room for its label beside each) and beyond E,
    every numbered angle has room for its numeral, and the printed length times the
    drawn ratio AE : EC is the answer — checked from B's and C's positions alone,
    rebuilding D, E, G and H by intersection, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    m, n = p["m"], p["n"]
    if not (isinstance(m, int) and isinstance(n, int) and 0 < m < n):
        reasons.append(f"AD : AB = {m!r} : {n!r} is not a whole-number ratio below 1")
        return reasons
    # the larger is the unit circle with A at its foot; the smaller, radius m/n,
    # sits on the same diameter so that the two touch at A
    o2 = (0.0, -1.0 + m / n)
    pt = {"O": (0.0, 0.0), "A": (0.0, -1.0)}
    for role, deg in (("B", p["tb"]), ("C", p["tc"])):
        pt[role] = (math.cos(math.radians(deg)), math.sin(math.radians(deg)))

    def second_cut(far: str) -> tuple[float, float]:
        # A + s (far − A) on the smaller circle: s = 0 is A, the other root the cut
        (ax, ay), (fx, fy) = pt["A"], pt[far]
        ux, uy = fx - ax, fy - ay
        s = -2 * (ux * (ax - o2[0]) + uy * (ay - o2[1])) / (ux * ux + uy * uy)
        return (ax + s * ux, ay + s * uy)

    pt["D"], pt["E"] = second_cut("B"), second_cut("C")

    def meet(p1, d1, p2, d2) -> tuple[float, float] | None:
        det = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(det) < 1e-9:
            return None
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / det
        return (p1[0] + t * d1[0], p1[1] + t * d1[1])

    (cx, cy), (dx, dy), (ex, ey) = pt["C"], pt["D"], pt["E"]
    g = meet(pt["A"], (1.0, 0.0), pt["C"], (-cy, cx))  # the two tangents
    if g is None:
        reasons.append("the tangent at C is parallel to the tangent at A")
        return reasons
    h = meet(pt["D"], (ex - dx, ey - dy), pt["C"], (g[0] - cx, g[1] - cy))
    if h is None:
        reasons.append("DE is parallel to the tangent at C")
        return reasons
    pt["G"], pt["H"], pt["F"] = g, h, (-0.9, -1.0)
    along_cg = ((h[0] - cx) * (g[0] - cx) + (h[1] - cy) * (g[1] - cy)) / math.dist(
        pt["C"], g
    ) ** 2
    if not 0 < along_cg < 1:
        reasons.append("H is not between C and G")
    elif (near := min(math.dist(h, pt["C"]), math.dist(h, g))) < 0.2:
        reasons.append(f"H is {near:.2f} radii from C or G: their labels collide")
    if (h[0] - ex) * (ex - dx) + (h[1] - ey) * (ey - dy) <= 0:
        reasons.append("H is not on DE produced beyond E")

    def angle(v: str, x: str, y: str) -> float:
        (vx, vy), (px, py), (qx, qy) = pt[v], pt[x], pt[y]
        u = math.atan2(py - vy, px - vx) - math.atan2(qy - vy, qx - vx)
        return abs(math.degrees(math.atan2(math.sin(u), math.cos(u))))

    numbered = [
        angle("A", "F", "D"),
        angle("A", "D", "E"),
        angle("A", "E", "G"),
        angle("C", "B", "A"),
        angle("C", "A", "H"),
        angle("D", "A", "E"),
        angle("D", "B", "E"),
        angle("E", "A", "D"),
        angle("E", "D", "C"),
        angle("E", "C", "H"),
        angle("E", "H", "A"),
        angle("H", "E", "C"),
        angle("H", "E", "G"),
    ]
    if min(numbered) < 15:
        reasons.append(f"a numbered angle is {min(numbered):.1f}°, too narrow to read")
    ae, ec = math.dist(pt["A"], pt["E"]), math.dist(pt["E"], pt["C"])
    if p["given"] == "ae":
        shown, want = p["ae"], p["ae"] * ec / ae
    else:
        shown, want = p["ec"], p["ec"] * ae / ec
    got = float(p["answer_length"])
    if not math.isclose(got, want, abs_tol=1e-9):
        reasons.append(
            f"answer_length {got:g} is not {shown} scaled by the drawn AE : EC "
            f"({want:.4f})"
        )
    elif not got == int(got) > 0:
        reasons.append(f"answer_length {got:g} is not a positive whole number")
    return reasons
