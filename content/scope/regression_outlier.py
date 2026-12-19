"""In-scope predicates (F1) for the problems in
``content.problems.regression_outlier``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.regression_outlier import regression_outlier
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(regression_outlier)
def regression_outlier_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a table of n (x; y) pairs, sometimes with its scatter plot. The
    tutee finds the regression line, predicts at x_pred, counts the y past ȳ ± σ and
    says whether there is an outlier. In scope when every answer is the one the
    table gives and "is there an outlier?" has a clear answer: either every point
    lies within 12 of the line through the other points, or exactly the named one
    lies 25 or more from the line through the rest while those are within 12 of
    each other's. No y may sit within 0.05 of the count's boundary, and the
    prediction is inside the data's range — all refitted here in floats from the
    table, independently of the generator."""
    p = instance.params
    xs, ys = p["xs"], p["ys"]
    reasons: list[str] = []
    if len(set(xs)) != len(xs) or len(xs) < 3:
        return [f"x values {xs} are not at least three distinct values"]
    if min(ys) < 1:
        reasons.append(f"a time of {min(ys)} minutes")

    def line(us, vs):
        n = len(us)
        ub, vb = sum(us) / n, sum(vs) / n
        b = sum((u - ub) * (v - vb) for u, v in zip(us, vs)) / sum(
            (u - ub) ** 2 for u in us
        )
        return vb - b * ub, b

    def off(i, us, vs):
        a, b = line(us[:i] + us[i + 1 :], vs[:i] + vs[i + 1 :])
        return abs(vs[i] - (a + b * us[i]))

    a, b = line(xs, ys)
    for key, want in (("gradient", b), ("intercept", a)):
        if not math.isclose(float(p[key]), want, abs_tol=1e-9):
            reasons.append(f"{key} {float(p[key]):.4f} is not the table's {want:.4f}")
    xp = p["x_pred"]
    if not min(xs) < xp < max(xs) or xp in xs:
        reasons.append(f"x_pred {xp} is not inside the data's range between its x")
    if not math.isclose(float(p["prediction"]), a + b * xp, abs_tol=1e-9):
        reasons.append("the prediction is not the line's value at x_pred")

    n = len(ys)
    mean = sum(ys) / n
    sd = math.sqrt(sum((y - mean) ** 2 for y in ys) / n)
    if not math.isclose(float(p["mean_y"]), mean, abs_tol=1e-9):
        reasons.append(f"mean_y is not {mean:.4f}")
    if abs(p["sd_y"] - sd) > 5e-5:
        reasons.append(f"sd_y {p['sd_y']} is not σ = {sd:.4f}")
    if any(abs(y - e) < 0.05 for y in ys for e in (mean + sd, mean - sd)):
        reasons.append("a y lies on the count's boundary ȳ ± σ, to 2 dp")
    k = {
        "above": sum(y > mean + sd for y in ys),
        "below": sum(y < mean - sd for y in ys),
        "within": sum(mean - sd <= y <= mean + sd for y in ys),
    }[p["direction"]]
    if p["count"] != k:
        reasons.append(f"count {p['count']} is not {k} ({p['direction']})")

    named = p["outlier"]
    if named is None:
        worst = max(off(i, xs, ys) for i in range(n))
        if worst > 12:
            reasons.append(f"no outlier is named, but a point is {worst:.1f} off")
        return reasons
    pairs = list(zip(xs, ys))
    if tuple(named) not in pairs:
        return reasons + [f"the outlier {named} is not in the table"]
    i = pairs.index(tuple(named))
    if off(i, xs, ys) < 25:
        reasons.append(f"the outlier {named} is only {off(i, xs, ys):.1f} off")
    rx, ry = xs[:i] + xs[i + 1 :], ys[:i] + ys[i + 1 :]
    worst = max(off(j, rx, ry) for j in range(n - 1))
    if worst > 12:
        reasons.append(f"without the outlier, a point is still {worst:.1f} off")
    return reasons
