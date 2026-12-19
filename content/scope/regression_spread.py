"""In-scope predicates (F1) for the problems in
``content.problems.regression_spread``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math
import statistics

from content.problems.regression_spread import regression_spread
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(regression_spread)
def regression_spread_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a table of n (temperature; drinks sold) pairs and n tips. The
    tutee finds the line, ŷ at x_pred, r and what it says, the mean tip, σ, and how
    many tips lie below x̄ − σ. In scope when every answer is the one the data give
    (refitted here in floats, with the statistics module for σ), r is at least 0,03
    from every band edge and from 0 so a rounded r names the same band, and no tip
    is within 0,05 of x̄ − σ so a 2-dp σ counts the same tips — independently of
    the generator."""
    p = instance.params
    xs, ys, tips = p["xs"], p["ys"], p["tips"]
    n = len(xs)
    if len(set(xs)) < 3 or min(ys) < 1 or len(tips) != n:
        return [f"the table {list(zip(xs, ys))} is not days with drinks sold"]
    xb, yb = sum(xs) / n, sum(ys) / n
    sxx = sum((x - xb) ** 2 for x in xs)
    syy = sum((y - yb) ** 2 for y in ys)
    sxy = sum((x - xb) * (y - yb) for x, y in zip(xs, ys))
    b = sxy / sxx
    a = yb - b * xb
    r = sxy / math.sqrt(sxx * syy)
    mu = statistics.fmean(tips)
    sigma = statistics.pstdev(tips)
    reasons: list[str] = []
    for key, want, tol in (
        ("gradient", b, 1e-9),
        ("intercept", a, 1e-9),
        ("prediction", a + b * p["x_pred"], 1e-9),
        ("correlation", r, 5e-5),
        ("mean_tip", mu, 1e-9),
        ("sd_tip", sigma, 5e-5),
        ("count_below", sum(t < mu - sigma for t in tips), 0),
    ):
        if abs(float(p[key]) - want) > tol:
            reasons.append(f"{key} {float(p[key]):.4f} is not the data's {want:.4f}")
    xp = p["x_pred"]
    if not min(xs) < xp < max(xs) or xp in xs:
        reasons.append(f"x_pred {xp} is not inside the data's range between its x")
    for edge in (0.0, 0.3, 0.5, 0.7, 0.9):
        if abs(abs(r) - edge) < 0.03:
            reasons.append(f"r = {r:.4f} is too near {edge} to name its band")
    if r != 0:
        names = ["very weak", "weak", "moderate", "strong", "very strong"]
        strength = names[sum(abs(r) >= e for e in (0.3, 0.5, 0.7, 0.9))]
        want = f"{strength} {'positive' if r > 0 else 'negative'}"
        if p["interpretation"] != want:
            reasons.append(f"r = {r:.4f} is {want}, not {p['interpretation']}")
    if (b > 0) != (p["drink"] == "cold"):
        reasons.append(f"{p['drink']} drinks do not fit a gradient of {b:.4f}")
    near = [t for t in tips if abs(t - (mu - sigma)) < 0.05]
    if near:
        reasons.append(f"tips {near} are too near x̄ − σ = {mu - sigma:.4f}")
    return reasons
