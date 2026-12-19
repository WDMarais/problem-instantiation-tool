"""In-scope predicates (F1) for the problems in
``content.problems.regression_target``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.regression_target import regression_target
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(regression_target)
def regression_target_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a table of n (route km; parcels) pairs, the regression line taken
    as a minimum target. The tutee finds the line, r, the target at x_pred, ȳ, the
    effect on σ of changing every y, and the most extra parcels any driver needs. In
    scope when every answer is the one the table gives (refitted here in floats),
    the association is negative, the driver furthest below the line is clear of the
    next distinct point by at least 0.5, and their whole target is the same on the
    exact line and on the 2-dp line the memo writes — independently of the
    generator."""
    p = instance.params
    xs, ys = p["xs"], p["ys"]
    n = len(xs)
    if len(set(xs)) < 3 or min(ys) < 1:
        return [f"the table {list(zip(xs, ys))} is not routes with parcels"]
    xb, yb = sum(xs) / n, sum(ys) / n
    sxx = sum((x - xb) ** 2 for x in xs)
    syy = sum((y - yb) ** 2 for y in ys)
    sxy = sum((x - xb) * (y - yb) for x, y in zip(xs, ys))
    b = sxy / sxx
    a = yb - b * xb
    r = sxy / math.sqrt(sxx * syy)
    reasons: list[str] = []
    if b >= 0:
        reasons.append(f"the association is not negative (B = {b:.4f})")
    for key, want, tol in (
        ("gradient", b, 1e-9),
        ("intercept", a, 1e-9),
        ("correlation", r, 5e-5),
        ("prediction", a + b * p["x_pred"], 1e-9),
        ("mean_y", yb, 1e-9),
    ):
        if abs(float(p[key]) - want) > tol:
            reasons.append(f"{key} {float(p[key]):.4f} is not the table's {want:.4f}")
    xp = p["x_pred"]
    if not min(xs) < xp < max(xs) or xp in xs:
        reasons.append(f"x_pred {xp} is not inside the data's range between its x")
    kind = p["y_shift_kind"]
    # adding or taking away a constant keeps every deviation; doubling or more
    # stretches them
    want = {"add": "stay the same", "subtract": "stay the same"}.get(kind)
    if kind == "multiply" and p["y_shift_by"] > 1:
        want = "increase"
    if p["sd_effect"] != want:
        reasons.append(f"changing every y by {kind} does not {p['sd_effect']} σ")
    if kind == "subtract" and min(ys) < p["y_shift_by"]:
        reasons.append("taking parcels away leaves a driver below zero")
    gaps = sorted({(a + b * x - y, x, y) for x, y in zip(xs, ys)}, reverse=True)
    (gap, x0, y0), nxt = gaps[0], gaps[1]
    if gap - nxt[0] < 0.5:
        reasons.append(f"({x0}; {y0}) is not clearly furthest below the line")
    if tuple(p["furthest_below"]) != (x0, y0):
        reasons.append(f"furthest below is ({x0}; {y0}), not {p['furthest_below']}")

    def two_dp(v):
        return math.copysign(math.floor(abs(v) * 100 + 0.5 + 1e-9) / 100, v)

    whole = math.ceil(a + b * x0 - 1e-9)
    if math.ceil(two_dp(a) + two_dp(b) * x0 - 1e-9) != whole:
        reasons.append("the whole target differs on the 2-dp line")
    if p["increase"] != whole - y0:
        reasons.append(f"the increase {p['increase']} is not {whole} - {y0}")
    return reasons
