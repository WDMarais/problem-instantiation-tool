"""In-scope predicate (F1) for ``content.problems.log_find_unknown``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.log_find_unknown import log_find_unknown
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_LARGEST = 1000  # top or bottom, of a power known by heart or found by dividing


@in_scope_of(log_find_unknown)
def log_find_unknown_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: log_b k = c with two of the three given. In scope when the definition
    alone, or with one step on powers of the same base or a square root, gives exactly
    one x, a whole number or a fraction."""
    p = instance.params
    missing = {"value": "value", "argument": "of", "base": "base"}[p["unknown"]]
    given = {k: sympy.Rational(p[k]) for k in ("base", "of", "value") if k != missing}
    b, k, c = (given.get(name) for name in ("base", "of", "value"))
    reasons = []
    if b is not None and (b <= 0 or b == 1):
        return [f"no log to the base {b}"]
    if k is not None and k <= 0:
        return [f"no log of {k}"]
    if c is not None and c.q != 1:
        if missing != "of" or abs(c) != sympy.Rational(1, 2):
            return [f"more than a square root: c = {c}"]
        if not all(sympy.integer_nthroot(int(v), 2)[1] for v in (b.p, b.q)):
            return [f"{b} has no exact square root"]
    if missing == "base":
        if c == 0:
            return ["any base will do" if k == 1 else f"no base has b^0 = {k}"]
        # x^c = k: k's top and bottom are both perfect powers of the size of c
        roots = [sympy.integer_nthroot(int(v), abs(int(c))) for v in (k.p, k.q)]
        if not all(exact for _, exact in roots):
            reasons.append(f"x^{c} = {k} has no exact root")
        if k == 1:
            reasons.append("the base would be 1")
    elif missing == "value":
        # b^(p/q) = k exactly when b^p = k^q
        if not any(b**p == k**q for q in range(1, 7) for p in range(-20, 21)):
            reasons.append(f"{k} and {b} are not powers of one number")
    else:
        k = b**c
    if max(k.p, k.q) > _LARGEST:
        reasons.append(f"{k} is past {_LARGEST}")
    return reasons
