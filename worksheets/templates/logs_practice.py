"""
Logarithm templates for the practice families no paper asks yet: the definition, both
ways round, and one unknown in log_b k = c. The papers' own log questions are in
``functions.py``.
"""

from __future__ import annotations

import sympy

from content.problems.log_exp_convert import log_exp_convert
from content.problems.log_find_unknown import log_find_unknown, model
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


def _equal_powers(r, m: int, n: int) -> list[str]:
    """r^(mx) = r^n, and the exponents equal. With m = 1 that is x = n, the answer's
    own line."""
    mx = {1: "x", -1: "-x"}.get(m, f"{m}x")
    both = rf"{_power(r, mx)} = {_power(r, n)}"
    if m == 1:
        return [both]
    return [rf"{both} \quad \text{{(both as powers of }} {_tex(r)})", f"{mx} = {n}"]


def _power_of_power(r, m: int, c) -> str:
    """x = (r^m)^c = r^(mc)."""
    inner = rf"\left({_power(r, m)}\right)^{{{_tex(c)}}}"
    return rf"x = {inner} = {_power(r, _tex(m * sympy.sympify(c)))}"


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
    (ask,) = model(p).asks
    r = {name: v for move in ask.moves for name, v in move.results.items()}
    steps = [_BASE_TEN] if base == 10 else []
    if unknown == "value":
        steps.append(MemoLine(rf"{_power(base, 'x')} = {_tex(of)}", hand=1))
        steps += _equal_powers(r["r"], r["m"], r["n"])
    elif unknown == "argument":
        steps.append(MemoLine(rf"x = {_power(base, _tex(value))}", hand=1))
        if "r" in r:
            steps.append(_power_of_power(r["r"], r["m"], value))
    else:
        steps.append(MemoLine(rf"{_power('x', _tex(value))} = {_tex(of)}", hand=1))
        even = sympy.sympify(value).p % 2 == 0
        if "r" in r:
            flip = r["flipped"]
            why = r" \quad \text{(no } \pm \text{: a base is positive)}" if even else ""
            steps.append(rf"x = {_power(of, _tex(flip))}{why}")
            if r["m"] != 1:
                steps.append(_power_of_power(r["r"], r["m"], flip))
        elif value != 1:
            steps.append(rf"{_power('x', value)} = {_power(x, value)}")
        if even and "r" not in r:
            steps.append(rf"x = \pm {_tex(x)}, \text{{ but a base is positive}}")
    steps.append(MemoLine(rf"x = {_tex(x)}", engine=1))
    return ProblemCard(
        instruction="Solve for $x$:",
        display_math=rf"{_log(base, of)} = {_tex(value)}",
        worked_steps=steps if detail == "full" else steps[-1:],
    )
