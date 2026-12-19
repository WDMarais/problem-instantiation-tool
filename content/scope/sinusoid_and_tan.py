"""In-scope predicates (F1) for the problems in
``content.problems.sinusoid_and_tan``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.sinusoid_and_tan import sinusoid_and_tan
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(sinusoid_and_tan)
def sinusoid_and_tan_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = a·sin(x − p) or a·cos(x − p) drawn on [−180°; 180°], g(x)
    = k·tan x to sketch, x₀ and a sideways shift s. The tutee reads the amplitude
    and where f rises or falls, sketches g, evaluates g − f at x₀ by special
    angles, counts crossings on the sketch, and moves g's asymptotes by s. In scope
    when f is a true shift (p not a multiple of 90°), x₀ gives special-angle values,
    the curves cross at clearly separate points without nearly touching, and h has
    two asymptotes strictly inside the domain."""
    p = instance.params
    fn, a, ph, k, x0, s = p["fn"], p["a"], p["p"], p["k"], p["x0"], p["shift"]
    reasons: list[str] = []
    if ph % 90 == 0:
        reasons.append(f"p = {ph}° turns f into an unshifted sin or cos")
    if x0 % 45 != 0 or x0 % 180 == 90:
        reasons.append(f"tan {x0}° is not 0 or ±1")
    if (x0 - ph) % 30 != 0 and (x0 - ph) % 45 != 0:
        reasons.append(f"{x0}° − {ph}° is not a special angle")
    inside = [x for x in range(-179, 180) if (x - s) % 180 == 90]
    if len(inside) != 2:
        reasons.append(f"h has asymptotes {inside} inside the domain, not two")

    def d(x):
        t = math.radians(x - ph)
        wave = math.sin(t) if fn == "sin" else math.cos(t)
        return k * math.tan(math.radians(x)) - a * wave

    roots: list[float] = []
    for lo, hi in ((-180.0, -90.0), (-90.0, 90.0), (90.0, 180.0)):
        xs = [lo + 0.013 + i * 0.05 for i in range(int((hi - lo) / 0.05) - 1)]
        vs = [d(x) for x in xs]
        for i in range(1, len(xs) - 1):
            if (vs[i] > 0) != (vs[i + 1] > 0):
                roots.append(xs[i])
            elif (vs[i - 1] > 0) == (vs[i] > 0) and abs(vs[i]) <= min(
                abs(vs[i - 1]), abs(vs[i + 1])
            ):
                if abs(vs[i]) < 0.2:
                    reasons.append(f"g and f nearly touch near x = {xs[i]:.0f}°")
    if any(r1 - r0 < 5 for r0, r1 in zip(roots, roots[1:])):
        reasons.append("two crossings of g and f are too close to count on a sketch")
    if len(roots) != int(p["answer_count"]):
        reasons.append(f"g = f has {len(roots)} solutions, not {p['answer_count']}")
    return reasons
