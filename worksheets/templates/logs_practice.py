"""
Logarithm templates for the practice families no paper asks yet: the definition, both
ways round, and one unknown in log_b k = c. The papers' own log questions are in
``functions.py``.
"""

from __future__ import annotations

import sympy

from content.problems.log_exp_convert import log_exp_convert
from content.problems.log_find_unknown import log_find_unknown
from content.steps import logs
from worksheets.cards import MemoLine, ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.registration import registers


def _tex(v) -> str:
    return sympy.latex(sympy.sympify(v))


def _log(base, of) -> str:
    """log_b k as it is printed: base 10 as "log" alone."""
    sub = "" if base == 10 else f"_{{{base if base == 'x' else _tex(base)}}}"
    return rf"\log{sub} {of if isinstance(of, str) else _tex(of)}"


def _power(base, exponent) -> str:
    """b^c, a fraction base in brackets."""
    b = base if isinstance(base, str) else _tex(base)
    if not isinstance(base, str) and sympy.sympify(base).q != 1:
        b = rf"\left({b}\right)"
    return f"{b}^{{{exponent}}}"


_BASE_TEN = r"\text{no base written means base 10}"


@registers(log_exp_convert)
def template_log_exp_convert(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    base, given, wanted = params["base"], params["given"], params["wanted"]
    power = rf"{given} = {_power(base, wanted)}"
    log = rf"{given} = {_log(base, wanted)}"
    if params["shown"] == "power":
        shown, form = power, "logarithmic"
        answer = rf"{wanted} = {_log(base, given)}"
    else:
        shown, form = log, "exponential"
        answer = rf"{wanted} = {_power(base, given)}"
    # the definition, in this question's own base
    rule = rf"\log_{{{_tex(base)}}} a = c \iff a = {_power(base, 'c')}"
    steps = [
        *([_BASE_TEN] if base == 10 else []),
        rf"\text{{definition: }} {rule}",
        MemoLine(answer, engine=1),
    ]
    return ProblemCard(
        instruction=rf"Write in {form} form, as ${wanted} = \ldots$:",
        display_math=shown,
        worked_steps=steps if detail == "full" else steps[-1:],
    )


@registers(log_find_unknown)
def template_log_find_unknown(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p, x = params, params["x"]
    unknown = p["unknown"]
    base = "x" if unknown == "base" else p["base"]
    of = "x" if unknown == "argument" else p["of"]
    value = "x" if unknown == "value" else p["value"]
    steps = [_BASE_TEN] if base == 10 else []
    if unknown == "value" and sympy.sympify(x).q != 1:
        r, m, n = logs.common_base(base, of)
        steps += [
            MemoLine(rf"{_power(base, 'x')} = {_tex(of)}", hand=1),
            rf"{r}^{{{m}x}} = {_power(r, n)} \quad \text{{(both as powers of }} {r})",
            rf"{m}x = {n}",
        ]
    elif unknown == "value":
        steps += [
            MemoLine(rf"{_power(base, 'x')} = {_tex(of)}", hand=1),
            *([rf"{_power(base, 'x')} = {_power(base, x)}"] if x != 1 else []),
        ]
    elif unknown == "argument":
        steps.append(MemoLine(rf"x = {_power(base, _tex(value))}", hand=1))
        if sympy.sympify(value).q == 2:  # c = 1/2 or -1/2
            root = rf"\sqrt{{{_tex(base)}}}"
            over = rf"\frac{{1}}{{{root}}}"
            steps.append(f"x = {root if value > 0 else over}")
    else:
        steps += [
            MemoLine(rf"{_power('x', value)} = {_tex(of)}", hand=1),
            *([rf"{_power('x', value)} = {_power(x, value)}"] if value != 1 else []),
        ]
        if value % 2 == 0:
            steps.append(rf"x = \pm {_tex(x)}, \text{{ but a base is positive}}")
    steps.append(MemoLine(rf"x = {_tex(x)}", engine=1))
    return ProblemCard(
        instruction="Solve for $x$:",
        display_math=rf"{_log(base, of)} = {_tex(value)}",
        worked_steps=steps if detail == "full" else steps[-1:],
    )
