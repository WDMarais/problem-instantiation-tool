"""In-scope predicates (F1) for the problems in
``content.problems.regression_depreciation``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.regression_depreciation import regression_depreciation
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(regression_depreciation)
def regression_depreciation_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a table of n (age; asking price) pairs. The tutee finds the line,
    ŷ at x_pred, r and whether that prediction is valid, and the yearly decrease
    |B|. In scope when every answer is the one the data give (refitted here in
    floats), the line falls (B < 0, so a decrease is asked of a decrease), |r| is
    either at least 0,73 (strong: valid) or under 0,47 (weak: not valid), so a
    rounded r names one verdict, and the age asked about is a whole one strictly
    inside the data's range that no vehicle has — independently of the
    generator."""
    p = instance.params
    xs, ys = p["xs"], p["ys"]
    n = len(xs)
    if len(set(xs)) < 4 or min(ys) <= 0 or len(ys) != n:
        return [f"the table {list(zip(xs, ys))} is not vehicles with prices"]
    xb, yb = sum(xs) / n, sum(ys) / n
    sxx = sum((x - xb) ** 2 for x in xs)
    syy = sum((y - yb) ** 2 for y in ys)
    sxy = sum((x - xb) * (y - yb) for x, y in zip(xs, ys))
    b = sxy / sxx
    a = yb - b * xb
    r = sxy / math.sqrt(sxx * syy)
    reasons: list[str] = []
    for key, want, tol in (
        ("intercept", a, 1e-6),
        ("gradient", b, 1e-6),
        ("prediction", a + b * p["x_pred"], 1e-6),
        ("correlation", r, 5e-5),
        ("decrease", -b, 0.005 + 1e-9),
    ):
        if abs(float(p[key]) - want) > tol:
            reasons.append(f"{key} {float(p[key]):.4f} is not the data's {want:.4f}")
    if b >= 0:
        reasons.append(f"the gradient {b:.2f} is no decrease")
    if abs(r) >= 0.73:
        verdict = "valid"
    elif abs(r) < 0.47:
        verdict = "not valid"
    else:
        verdict = None
        reasons.append(f"r = {r:.4f} gives no clear verdict on the prediction")
    if verdict is not None and p["validity"] != verdict:
        reasons.append(
            f"r = {r:.4f} makes the prediction {verdict}, not {p['validity']}"
        )
    xp = p["x_pred"]
    if not min(xs) < xp < max(xs) or xp in xs or xp != int(xp):
        reasons.append(f"the age {xp} is not a gap inside the data's range")
    return reasons
