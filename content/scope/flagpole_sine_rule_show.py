"""In-scope predicates (F1) for the problems in
``content.problems.flagpole_sine_rule_show``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math
import re

import sympy

from content.problems.flagpole_sine_rule_show import flagpole_sine_rule_show
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_LETTER_FN = re.compile(r"\\(sin|cos|tan) \\(theta|alpha)")
_INNER_FRAC = re.compile(r"\\frac\{([^{}]*)\}\{([^{}]*)\}")


def _letters_value(latex: str, theta: float, alpha: float) -> float:
    """A printed expression in θ and α, evaluated: the LaTeX read into SymPy."""
    from sympy.parsing.sympy_parser import (
        implicit_multiplication_application,
        parse_expr,
        standard_transformations,
    )

    s = latex.replace(r"\left(", "(").replace(r"\right)", ")")
    while _INNER_FRAC.search(s):
        s = _INNER_FRAC.sub(r"((\1)/(\2))", s)
    s = _LETTER_FN.sub(lambda m: f" {m[1]}({m[2]}) ", s)
    expr = parse_expr(
        s,
        transformations=standard_transformations
        + (implicit_multiplication_application,),
    )
    t, a = sympy.symbols("theta alpha")
    return float(expr.subs({t: math.radians(theta), a: math.radians(alpha)}))


@in_scope_of(flagpole_sine_rule_show)
def flagpole_sine_rule_show_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a vertical flagpole AB = h over a horizontal triangle BCD, with
    θ at A (∠BAC) or at C (the elevation ∠ACB), ∠BCD = θ and ∠BDC = α; show BC
    and then DC in letters. The tutee uses the right triangle ABC, then the sine
    rule in BCD. In scope when h is a whole number from 2 and both printed
    statements hold for a spread of θ and α (the triangle BCD's angles from where θ
    sits, the printed LaTeX evaluated) — independently of the generator."""
    p = instance.params
    h = p["h"]
    reasons = []
    if not (isinstance(h, int) and h >= 2):
        reasons.append(f"h = {h} is not a whole number from 2")
    where = {r"B\hat{A}C": "top", r"A\hat{C}B": "elevation"}.get(p["theta_at_latex"])
    if where is None:
        return reasons + [f"θ is at {p['theta_at_latex']}"]
    for theta, alpha in ((20, 35), (35, 80), (50, 60), (70, 25)):
        t = math.radians(theta)
        bc = h * math.tan(t) if where == "top" else h / math.tan(t)
        b = math.radians(180 - theta - alpha)
        dc = bc * math.sin(b) / math.sin(math.radians(alpha))
        for name, want in (("bc", bc), ("dc", dc)):
            got = _letters_value(p[f"{name}_latex"], theta, alpha)
            if not math.isclose(got, want, rel_tol=1e-9):
                reasons.append(f"{name.upper()} at θ={theta}, α={alpha} is {got}")
    return reasons
