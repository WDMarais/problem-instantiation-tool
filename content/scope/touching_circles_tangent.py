"""In-scope predicates (F1) for the problems in
``content.problems.touching_circles_tangent``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.touching_circles_tangent import touching_circles_tangent
from content.scope import in_scope_of
from content.scope._shared import angle_at
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(touching_circles_tangent)
def touching_circles_tangent_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two circles touching internally at A with EA a tangent to both,
    a line EBCF touching the smaller at C and cutting the larger at B and F, AC
    produced to G on the larger, AF cutting the smaller at D, and one of EÂG, D̂₁,
    Ĉ₄ named x. The tutee names the four other angles equal to x and proves
    AG·AD = AC·AF, △AGF ||| △ABC and GF² = BC·FC·AF/AD. In scope when what the
    card asks to prove is true of the drawn figure and the figure reads: the five
    angles are equal, DC ∥ GF, both products and the similarity's ratios agree,
    E, B, C, F lie in that order, A's rays run E, B, G, F, every numbered angle
    has room for its numeral and no two points crowd. Checked from the radius and
    C's position alone, rebuilding every other point by intersection (G and D as
    second cuts, not by the scaling), independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    k, phi = p["k"], p["phi"]
    if not 0 < k < 1:
        return [f"the smaller circle's radius {k!r} is not between 0 and 1"]
    if p["given"] not in ("EAG", "D1", "C4"):
        reasons.append(f"the named angle {p['given']!r} is not one of the five")
    o1, o2, a = (0.0, 0.0), (0.0, -1.0 + k), (0.0, -1.0)
    c = (k * math.cos(math.radians(phi)), o2[1] + k * math.sin(math.radians(phi)))
    u = (o2[1] - c[1], c[0] - o2[0])  # perpendicular to the radius O2C
    if abs(u[1]) < 1e-9:
        return reasons + ["the tangent at C is parallel to the tangent at A"]
    e = (c[0] + (a[1] - c[1]) / u[1] * u[0], a[1])

    def cuts(start, d, centre, r) -> list[float]:
        # start + s·d on the circle about centre: both roots, smallest first
        fx, fy = start[0] - centre[0], start[1] - centre[1]
        qa, qb = d[0] ** 2 + d[1] ** 2, 2 * (fx * d[0] + fy * d[1])
        disc = qb * qb - 4 * qa * (fx * fx + fy * fy - r * r)
        if disc <= 0:
            return []
        return sorted(
            ((-qb - math.sqrt(disc)) / (2 * qa), (-qb + math.sqrt(disc)) / (2 * qa))
        )

    # from E along EC: the first cut of the larger circle is B, the second F
    ec = (c[0] - e[0], c[1] - e[1])
    on_line = cuts(e, ec, o1, 1.0)
    if len(on_line) != 2:
        return reasons + ["the tangent at C does not cut the larger circle"]
    sb, sf = on_line
    if not 0 < sb < 1 < sf:
        reasons.append("E, B, C, F are not in that order")
    b = (e[0] + sb * ec[0], e[1] + sb * ec[1])
    f = (e[0] + sf * ec[0], e[1] + sf * ec[1])
    ac, af = (c[0] - a[0], c[1] - a[1]), (f[0] - a[0], f[1] - a[1])
    sg = max(cuts(a, ac, o1, 1.0), default=0.0)  # the root other than A's 0
    sd = max(cuts(a, af, o2, k), default=0.0)
    g = (a[0] + sg * ac[0], a[1] + sg * ac[1])
    d = (a[0] + sd * af[0], a[1] + sd * af[1])
    pt = {"A": a, "B": b, "C": c, "D": d, "E": e, "F": f, "G": g}

    five = {
        "EAG": angle_at(pt, "A", "E", "G"),
        "D1": angle_at(pt, "D", "A", "C"),
        "C1": angle_at(pt, "C", "B", "A"),
        "C4": angle_at(pt, "C", "F", "G"),
        "AFG": angle_at(pt, "F", "A", "G"),
    }
    if max(five.values()) - min(five.values()) > 1e-6:
        reasons.append(f"the five angles are not equal: {five}")
    if (
        abs(
            angle_at(pt, "A", "E", "B")
            + angle_at(pt, "A", "B", "G")
            + angle_at(pt, "A", "G", "F")
            - angle_at(pt, "A", "E", "F")
        )
        > 1e-6
    ):
        reasons.append("A's rays do not run E, B, G, F")
    cross = (c[0] - d[0]) * (f[1] - g[1]) - (c[1] - d[1]) * (f[0] - g[0])
    if abs(cross) > 1e-9:
        reasons.append("DC is not parallel to GF")

    def ln(x: str, y: str) -> float:
        return math.dist(pt[x], pt[y])

    if not math.isclose(ln("A", "G") * ln("A", "D"), ln("A", "C") * ln("A", "F")):
        reasons.append("AG·AD is not AC·AF")
    if not math.isclose(ln("G", "F") / ln("B", "C"), ln("A", "F") / ln("A", "C")):
        reasons.append("GF : BC is not AF : AC")
    if not math.isclose(
        ln("G", "F") ** 2, ln("B", "C") * ln("F", "C") * ln("A", "F") / ln("A", "D")
    ):
        reasons.append("GF² is not BC·FC·AF/AD")
    numbered = [
        angle_at(pt, "A", "E", "B"), angle_at(pt, "A", "B", "C"),
        angle_at(pt, "A", "C", "F"),
        angle_at(pt, "B", "E", "A"), angle_at(pt, "B", "A", "C"),
        angle_at(pt, "C", "B", "A"), angle_at(pt, "C", "A", "D"),
        angle_at(pt, "C", "D", "F"), angle_at(pt, "C", "F", "G"),
        angle_at(pt, "D", "A", "C"), angle_at(pt, "D", "C", "F"),
        angle_at(pt, "F", "A", "C"), angle_at(pt, "F", "C", "G"),
    ]  # fmt: skip
    if min(numbered) < 15:
        reasons.append(f"a numbered angle is {min(numbered):.1f}°, too narrow to read")
    gap = min(math.dist(pt[x], pt[y]) for x in pt for y in pt if x < y)
    if gap < 0.3:
        reasons.append(f"two points are {gap:.2f} radii apart: their labels collide")
    if abs(e[0]) > 2.2:
        reasons.append(f"E is {abs(e[0]):.2f} radii out: off the figure")
    return reasons
