"""In-scope predicates (F1) for the problems in
``content.problems.nonlinear_simultaneous_words``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math
import re

import sympy

from content.problems.nonlinear_simultaneous_words import nonlinear_simultaneous_words
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_NLS_WORDS_FIRST = re.compile(
    r"^\$x\$ is (?:the sum of (\d+) and \$y\$|(\d+) (more|less) than \$y\$), and "
)
_NLS_WORDS_SECOND = re.compile(
    r"(two|three|four|five|six) times the product of \$x\$ and \$y\$ is "
    r"(?:equal to|(\d+) (more|less) than) the square of \$([xy])\$$"
)
_NLS_WORDS_N = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
_NLS_WORDS_MAX_Y = 8


@in_scope_of(nonlinear_simultaneous_words)
def nonlinear_simultaneous_words_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two sentences — x is k more (less) than y; n times xy is d more
    (less) than the square of x or of y. Read k, n, d and the squared variable back
    out of the printed words, substitute x = y + k, collect the quadratic in y by
    hand-expanded coefficients, solve it by its discriminant in exact integers, and
    cross-check the stored y-values and (x, y) pairs.

    Independent of the generator, which draws one root and backs out the other."""
    p = instance.params
    text = p["statement"]
    reasons: list[str] = []
    first = _NLS_WORDS_FIRST.match(text)
    second = _NLS_WORDS_SECOND.search(text)
    if not first or not second:
        return [f"statement does not read as the two sentences: {text!r}"]
    if first.group(1):
        k = int(first.group(1))
    else:
        k = int(first.group(2)) * (1 if first.group(3) == "more" else -1)
    n = _NLS_WORDS_N[second.group(1)]
    d = (
        int(second.group(2)) * (1 if second.group(3) == "more" else -1)
        if (second.group(2))
        else 0
    )
    square = second.group(4)
    if k == 0:
        reasons.append("x = y: the line is the identity, not a translation")

    # n·y(y + k) = S² + d with S = y + k or y, collected to qa·y² + qb·y + qc = 0.
    qa = n - 1
    if square == "x":
        qb, qc = n * k - 2 * k, -(k * k + d)
    else:
        qb, qc = n * k, -d
    if qa == 0:
        reasons.append("n = 1: the y² terms cancel, a linear equation")
        return reasons
    disc = qb * qb - 4 * qa * qc
    if disc <= 0:
        reasons.append(f"discriminant {disc} ≤ 0: fewer than two pairs")
        return reasons
    root = math.isqrt(disc)
    if root * root != disc:
        reasons.append(f"discriminant {disc} is not a perfect square: surd pairs")
        return reasons
    ys = frozenset(sympy.Rational(-qb + sg * root, 2 * qa) for sg in (1, -1))
    if not any(v.q == 1 for v in ys):
        reasons.append(f"no integer y in {set(ys)}: the quadratic will not factorise")
    for v in ys:
        if abs(v) > _NLS_WORDS_MAX_Y:
            reasons.append(f"y = {v} exceeds band {_NLS_WORDS_MAX_Y}")
    pairs = frozenset((v + k, v) for v in ys)
    if ys != p["y_values"]:
        reasons.append(f"stored y-values {set(p['y_values'])} ≠ {set(ys)}")
    if pairs != p["solution_pairs"]:
        reasons.append(f"stored pairs {set(p['solution_pairs'])} ≠ {set(pairs)}")
    return reasons
