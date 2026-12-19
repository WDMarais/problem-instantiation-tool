"""In-scope predicates (F1) for the problems in
``content.problems.parallel_lines_ratio_area``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.parallel_lines_ratio_area import parallel_lines_ratio_area
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


def _shoelace(*pts: tuple[float, float]) -> float:
    """The unsigned area of the polygon through the points in order."""
    total = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        total += x1 * y2 - x2 * y1
    return abs(total) / 2


@in_scope_of(parallel_lines_ratio_area)
def parallel_lines_ratio_area_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: △ABC with E on BA produced, D and F on BC with AD ∥ EF, G where
    EF cuts AC, and the ratios CF/FB = p/q and CG/GA = m/n. The tutee finds FD/CF
    and BA/EA by the prop theorem and △GCF : GFDA by ½ab sin C. In scope when the
    letters are seven distinct point letters, the ratios are positive wholes in
    lowest terms, and the drawing is that figure: B, D, F, C in that order on BC,
    G inside AC, A between B and E, E, G, F in line with AD ∥ EF, the drawn ratios
    the printed ones, each answer the drawn value (areas by the shoelace formula),
    and room for the letters (CF, FD, DB at least 0,12 of CB; CG, GA a fifth of CA;
    AE from a quarter of AB to 0,9 of it) — checked from the drawn points alone,
    independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    m, n, pp, q = p["m"], p["n"], p["p"], p["q"]
    if not all(isinstance(x, int) and x > 0 for x in (m, n, pp, q)):
        return [f"m, n, p, q = {m!r}, {n!r}, {pp!r}, {q!r} are not positive wholes"]
    lab = p["labels"]
    letters = [lab[k] for k in "ABCDEFG"]
    if len(set(letters)) != 7 or {"I", "O"} & set(letters):
        reasons.append(f"the letters {lab!r} are not seven distinct point letters")
    if math.gcd(m, n) != 1 or math.gcd(pp, q) != 1:
        reasons.append(f"the ratios {pp}/{q} and {m}/{n} are not in lowest terms")
    pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
    a, b, c, d, e, f, g = (pt[k] for k in "ABCDEFG")
    ab, cb, ca = math.dist(a, b), math.dist(c, b), math.dist(c, a)
    if _shoelace(a, b, c) < 1e-6 * ab * ab:
        return ["A, B and C are in line"]

    def between(x, y, z) -> bool:  # y strictly inside xz
        return (
            math.isclose(
                math.dist(x, y) + math.dist(y, z), math.dist(x, z), rel_tol=1e-9
            )
            and min(math.dist(x, y), math.dist(y, z)) > 1e-9 * ab
        )

    cf, fd, db = math.dist(c, f), math.dist(f, d), math.dist(d, b)
    if not (between(c, f, b) and between(f, d, b)):
        reasons.append("B, D, F and C are not in that order on BC")
    if not between(c, g, a):
        reasons.append("G is not inside AC")
    if not between(b, a, e):
        reasons.append("E is not on BA produced")
    cross = (g[0] - e[0]) * (f[1] - e[1]) - (g[1] - e[1]) * (f[0] - e[0])
    if abs(cross) > 1e-9 * ab * ab:
        reasons.append("E, G and F are not in line")
    par = (d[0] - a[0]) * (f[1] - e[1]) - (d[1] - a[1]) * (f[0] - e[0])
    if abs(par) > 1e-9 * ab * ab:
        reasons.append("AD is not parallel to EF")
    cg, ga = math.dist(c, g), math.dist(g, a)
    if not math.isclose(cf / math.dist(f, b), pp / q, rel_tol=1e-9):
        reasons.append(f"the drawn CF/FB is not the printed {pp}/{q}")
    if not math.isclose(cg / ga, m / n, rel_tol=1e-9):
        reasons.append(f"the drawn CG/GA is not the printed {m}/{n}")
    drawn = {
        "answer_ratio": fd / cf,
        "answer_produced": ab / math.dist(e, a),
        "answer_area": _shoelace(g, c, f) / _shoelace(g, f, d, a),
    }
    for key, value in drawn.items():
        if not math.isclose(float(p[key]), value, rel_tol=1e-9):
            reasons.append(f"{key} = {p[key]} is not the drawn {value:.6f}")
    ae = math.dist(a, e)
    roomy = (
        min(cf, fd, db) >= 0.12 * cb - 1e-9
        and min(cg, ga) >= 0.2 * ca - 1e-9
        and 0.25 * ab - 1e-9 <= ae <= 0.9 * ab + 1e-9
    )
    if not roomy:
        reasons.append("the drawn figure leaves no label room on BC, AC or AE")
    return reasons
