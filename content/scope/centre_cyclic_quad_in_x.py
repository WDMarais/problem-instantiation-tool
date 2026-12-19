"""In-scope predicates (F1) for the problems in
``content.problems.centre_cyclic_quad_in_x``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.centre_cyclic_quad_in_x import centre_cyclic_quad_in_x
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(centre_cyclic_quad_in_x)
def centre_cyclic_quad_in_x_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a circle about O, a cyclic quadrilateral ABCD with the radii OB
    and OD, and Ô₁ (the angle BOD on C's side) and Ĉ as linear expressions in a
    letter. The tutee halves Ô₁ for Â, sets Â + Ĉ = 180° and solves. In scope when
    the givens are whole-number expressions (Ô₁'s x-coefficient even, so Â's are
    whole), the solve gives a positive whole value that is the answer, and the
    drawing is that value: Ô₁, Â and Ĉ measured from the drawn points equal the
    printed expressions at it, the vertices are on the circle in order, and no
    two crowd — checked from the drawn points alone, independently of the
    generator."""
    p = instance.params
    reasons: list[str] = []
    coefs = (p["p"], p["q"], p["r"], p["s"])
    if not all(isinstance(c, int) for c in coefs):
        return [f"the coefficients {coefs!r} are not whole numbers"]
    cp, cq, cr, cs = coefs
    if cp <= 0 or cp % 2 or cr <= 0:
        reasons.append(f"Ô₁'s coefficient {cp} or Ĉ's {cr} is not as printed")
    if p["var"] not in ("x", "y"):
        reasons.append(f"the letter {p['var']!r} is not a named one")
    lab = p["labels"]
    if len(set(lab.values())) != 4 or {"O", "I"} & set(lab.values()):
        reasons.append(f"the letters {lab!r} are not four distinct vertex letters")
    if reasons:
        return reasons
    xs = sympy.Symbol("x")
    sol = sympy.solve(
        sympy.Eq(
            sympy.Rational(cp, 2) * xs + sympy.Rational(cq, 2) + cr * xs + cs, 180
        ),
        xs,
    )
    if len(sol) != 1 or not sol[0].is_integer or sol[0] <= 0:
        return [f"the equation gives {sol!r}, not one positive whole value"]
    x = int(sol[0])
    if sympy.simplify(p["answer"] - x) != 0:
        reasons.append(f"the answer {p['answer']} is not the solved {x}")

    pt = {k: (float(a), float(b)) for k, (a, b) in p["pts"].items()}
    o = pt["O"]
    rad = math.dist(o, pt["B"])
    for k in "ACD":
        if not math.isclose(math.dist(o, pt[k]), rad, rel_tol=1e-9):
            reasons.append(f"{k} is not on the circle")
    pos = {
        k: math.degrees(math.atan2(pt[k][1] - o[1], pt[k][0] - o[0])) for k in "ABCD"
    }
    ccw = [(pos[k] - pos["B"]) % 360 for k in "CDA"]  # from B, either way round
    if ccw not in (sorted(ccw), sorted(ccw, reverse=True)):
        reasons.append("the vertices are not in the order A, B, C, D round the circle")
    ring = sorted([0.0, *ccw])
    gaps = [(ring[(i + 1) % 4] - ring[i]) % 360 for i in range(4)]
    if min(gaps) < 28 - 1e-9:
        reasons.append(f"two vertices are only {min(gaps):.1f}° of arc apart")

    def at(v: str, a: str, b: str) -> float:
        (vx, vy), (ax, ay), (bx, by) = pt[v], pt[a], pt[b]
        u = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
        return abs(math.degrees(math.atan2(math.sin(u), math.cos(u))))

    # Ô₁ is BOD on C's side: the arc from B to D that holds C.
    tb, tc, td = (math.atan2(pt[k][1] - o[1], pt[k][0] - o[0]) for k in "BCD")
    sweep = math.degrees((td - tb) % (2 * math.pi))
    c_off = math.degrees((tc - tb) % (2 * math.pi))
    centre = sweep if c_off < sweep else 360 - sweep
    drawn = {"Ô₁": (centre, cp * x + cq), "Â": (at("A", "B", "D"), (cp * x + cq) / 2)}
    drawn["Ĉ"] = (at("C", "B", "D"), cr * x + cs)
    for name, (got, want) in drawn.items():
        if not math.isclose(got, want, abs_tol=1e-6):
            reasons.append(f"the drawn {name} is {got:.4f}°, not the printed {want}°")
    return reasons
