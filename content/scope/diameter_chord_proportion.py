"""In-scope predicates (F1) for the problems in
``content.problems.diameter_chord_proportion``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.diameter_chord_proportion import diameter_chord_proportion
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(diameter_chord_proportion)
def diameter_chord_proportion_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a circle centre O with a diameter PW and a chord PS, OR ⊥ PS at
    R, PS produced to T, SW meeting OT at V, the ratio on OT and ST in whole units.
    The tutee proves OR : WS = 1 : 2, then finds PT (or RT). In scope when the
    figure is the geometry the text states: P, W and S on the circle with PW a
    diameter, R the foot of the perpendicular from O on PS, T beyond S on PS
    produced, V on both SW and OT, the printed ratio and ST : RS the drawn ones,
    the answer the drawn length in the printed units, and room for the letters —
    checked from the drawn points alone, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    n, st = p["n"], p["st"]
    if not (isinstance(n, int) and isinstance(st, int)) or n < 2 or st < 1:
        return [f"the ratio 1 : {n!r} or ST = {st!r} is not a whole-number given"]
    if p["ratio_form"] not in ("OT", "VT"):
        reasons.append(f"the ratio form {p['ratio_form']!r} is not a named form")
    if p["ask"] not in ("PT", "RT"):
        reasons.append(f"the length asked, {p['ask']!r}, is not a named one")
    pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
    o = pt["O"]
    radius = math.dist(o, pt["P"])
    for k in "WS":
        if not math.isclose(math.dist(o, pt[k]), radius, abs_tol=1e-9):
            reasons.append(f"{k} is not on the circle")
    mid = ((pt["P"][0] + pt["W"][0]) / 2, (pt["P"][1] + pt["W"][1]) / 2)
    if not math.isclose(math.dist(mid, o), 0.0, abs_tol=1e-9):
        reasons.append("PW is not a diameter")

    def along(a: str, b: str, x: str) -> float:
        """Where x sits on line ab (0 at a, 1 at b), or raise if it is off it."""
        (ax, ay), (bx, by), (xx, xy) = pt[a], pt[b], pt[x]
        dx, dy = bx - ax, by - ay
        cross = dx * (xy - ay) - dy * (xx - ax)
        if not math.isclose(cross, 0.0, abs_tol=1e-9):
            return math.nan
        return ((xx - ax) * dx + (xy - ay) * dy) / (dx * dx + dy * dy)

    r_at, t_at = along("P", "S", "R"), along("P", "S", "T")
    v_on_sw, v_at = along("S", "W", "V"), along("O", "T", "V")
    if math.isnan(r_at) or not 0 < r_at < 1:
        reasons.append("R is not on the chord PS")
    if math.isnan(t_at) or not t_at > 1:
        reasons.append("T is not on PS produced beyond S")
    if math.isnan(v_on_sw) or not 0 < v_on_sw < 1:
        reasons.append("V is not on SW")
    if math.isnan(v_at) or not 0 < v_at < 1:
        reasons.append("V is not on OT")
    if reasons:
        return reasons
    (ox, oy), (rx, ry), (px, py), (sx, sy) = o, pt["R"], pt["P"], pt["S"]
    if not math.isclose((rx - ox) * (sx - px) + (ry - oy) * (sy - py), 0, abs_tol=1e-9):
        reasons.append("OR is not perpendicular to PS")
    if not math.isclose(v_at, 1 / n, abs_tol=1e-9):
        reasons.append(f"the drawn OV : OT is 1 : {1 / v_at:.4f}, not 1 : {n}")
    rs_drawn = math.dist(pt["R"], pt["S"])
    scale = st / math.dist(pt["S"], pt["T"])  # printed units per layout unit
    rs = rs_drawn * scale
    if not math.isclose(rs, round(rs), abs_tol=1e-6):
        reasons.append(f"RS comes to {rs:.4f} units, not a whole number")
    asked = {"PT": "P", "RT": "R"}.get(p["ask"], "P")
    length = math.dist(pt[asked], pt["T"]) * scale
    if not math.isclose(float(p["answer_length"]), length, abs_tol=1e-6):
        reasons.append(
            f"the answer {p['answer_length']} is not the drawn {p['ask']}, {length:.4f}"
        )
    if rs_drawn / radius < 0.3 - 1e-9:
        reasons.append("RS is too short for the letters at R and S")
    if math.dist(o, pt["T"]) / radius > 2.8:
        reasons.append("T is too far out for the figure's viewport")
    return reasons
