"""
Exponents & surds templates: exponent-law simplification and exponential
equations.
"""

from __future__ import annotations

import sympy

from content.problems.exponent_laws import (
    exponent_algebraic_simplify,
    exponent_variable_simplify,
)
from content.problems.exponent_simplify_constant import exponent_simplify_constant
from content.problems.exponential_common_base import exponential_common_base
from content.problems.exponential_equation import (
    exponential_equation,
    exponential_equation_split,
)
from content.problems.exponential_equation_lead import exponential_equation_lead
from content.problems.exponential_equation_two_unknowns import (
    exponential_equation_two_unknowns,
)
from content.problems.monomial_quotient_indices import monomial_quotient_indices
from worksheets.cards import (
    MemoLine,
    ProblemCard,
    Ticked,
)
from worksheets.conventions import NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._format import (
    _signed,
)


# ── exponents & surds (ladder 10) ─────────────────────────────────────────────
def _cdot(coef: int, tex: str) -> str:
    """Coefficient in front of a power, dropping a unit coefficient (3·2^n, 2^n)."""
    return tex if coef == 1 else rf"{coef} \cdot {tex}"


def _pn_exp(p: int, off: int) -> str:
    """Linear exponent p·n + off as LaTeX ('n+3', '2n', '2n+1')."""
    base = "n" if p == 1 else rf"{p}n"
    return rf"{base}+{off}" if off > 0 else base


@registers(exponent_variable_simplify)
def template_exponent_variable_simplify(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    b, p, k, m = params["base"], params["p"], params["k"], params["m"]
    a, c, d = params["a"], params["c"], params["d"]
    denom_base = params["denom_base"]
    pn_a, pn_c, pn_d = _pn_exp(p, a), _pn_exp(p, c), _pn_exp(p, d)
    num = rf"{_cdot(k, f'{b}^{{{pn_a}}}')} - {_cdot(m, f'{b}^{{{pn_c}}}')}"
    den = rf"{denom_base}^{{n}}" if d == 0 else rf"{denom_base}^{{n}} \cdot {b}^{{{d}}}"
    inner = k * b ** (a - c)
    bcd = b ** (c - d)
    factored = rf"{_cdot(k, f'{b}^{{{a - c}}}')} - {m}"
    full = [
        rf"= \dfrac{{{b}^{{{pn_c}}}\left({factored}\right)}}{{{b}^{{{pn_d}}}}}",
        rf"= {b}^{{{c} - {d}}}\left({factored}\right)",
        rf"= {bcd} \times ({inner} - {m}) = {params['answer']}",
    ]
    return ProblemCard(
        instruction="Simplify to a single value (n is a natural number):",
        display_math=rf"\dfrac{{{num}}}{{{den}}}",
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(exponent_algebraic_simplify)
def template_exponent_algebraic_simplify(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    ck, k, a, b_c, c_c, t = (
        params["Ck"],
        params["k"],
        params["a"],
        params["B"],
        params["C"],
        params["t"],
    )
    a2 = 2 * a
    ans_tex = "0" if t == 0 else (rf"x^{{-{a2}}}" if t == 1 else rf"{t}x^{{-{a2}}}")
    full = [
        rf"= {c_c}^{{-1}}x^{{-{a}}} \cdot {b_c}x^{{-{a}}} - x^{{-{a2}}}",
        rf"= \dfrac{{{b_c}}}{{{c_c}}}x^{{-{a2}}} - x^{{-{a2}}}",
        rf"= \left(\dfrac{{{b_c}}}{{{c_c}}} - 1\right)x^{{-{a2}}} = {ans_tex}",
    ]
    display = (
        rf"\left({ck}x^{{{k * a}}}\right)^{{-\frac{{1}}{{{k}}}}} "
        rf"\cdot {b_c}x^{{-{a}}} - x^{{-{a2}}}"
    )
    return ProblemCard(
        instruction="Simplify, leaving the answer with positive exponents (x > 0):",
        display_math=display,
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(exponential_equation)
@registers(exponential_equation_split)
def template_exponential_equation(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    k = params["base"]
    b, c = params["b_coef"], params["c_coef"]
    cands = sorted(params["candidate_u"])
    valid = sorted(params["valid_u"])
    rejected = sorted(params["rejected_u"])
    quad = "u^2"
    if b:
        quad += " + u" if b == 1 else " - u" if b == -1 else rf" {_signed(b)}u"
    if c:
        quad += rf" {_signed(c)}"
    quad += " = 0"
    steps = [
        rf"\text{{Let }} u = {k}^{{x}}\ (u > 0):\quad {quad}",
        _each_u(cands),
    ]
    if j := params.get("fold_exponent"):
        # the printed middle term is k^(x+j); splitting it is the first mark, so
        # the marker's copy shows it before the substitution
        steps.insert(
            0,
            MemoLine(
                rf"{k}^{{x + {j}}} = {k}^{{{j}}} \cdot {k}^{{x}}"
                rf" = {k**j} \cdot {k}^{{x}}",
                hand=1,
            ),
        )
    # the kept u's mark on the rejecting line, or on the first back-substitution
    # when both are kept; the x-values' mark on the last line
    if rejected:
        rej = r",\ ".join(str(u) for u in rejected)
        steps.append(
            MemoLine(
                rf"{rej} {conv.le} 0 \Rightarrow \text{{reject }}({k}^x > 0)", engine=1
            )
        )
    for i, u in enumerate(valid):
        m, v = 0, 1
        while v < u:
            v *= k
            m += 1
        kept, last = int(i == 0 and not rejected), int(i == len(valid) - 1)
        head = rf"{k}^x = {u}"
        steps.append(
            MemoLine.of(
                Ticked(head, engine=kept) if kept else head,
                rf" \Rightarrow x = {m}",
                engine=last,
            )
        )
    return ProblemCard(
        instruction=r"Solve for $x$:",
        display_math=params["equation_latex"],
        worked_steps=steps if detail == "full" else steps[1:],
    )


@registers(exponential_common_base)
def template_exponential_common_base(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a = params["base"]
    k, n = params["k"], params["n"]
    coeff, power, total = params["coeff"], params["power"], params["total"]
    steps = [
        # 1. factor out the shared power (the by-hand method line)
        MemoLine(
            rf"{a}^{{x + {k}}} + {a}^{{x}} = {a}^{{x}}\left({a}^{{{k}}} + 1\right)"
            rf" = {total}",
            hand=1,
        ),
        # 2. divide by the constant → isolate the power
        MemoLine(
            rf"{coeff} \cdot {a}^{{x}} = {total} \;\Rightarrow\; {a}^{{x}} = {power}",
            engine=1,
        ),
        # 3. write as a like power and equate exponents
        MemoLine(rf"{a}^{{x}} = {a}^{{{n}}} \;\Rightarrow\; x = {n}", engine=1),
    ]
    return ProblemCard(
        instruction=r"Solve for $x$:",
        display_math=params["equation_latex"],
        worked_steps=steps if detail == "full" else steps[1:],
    )


@registers(exponent_simplify_constant)
def template_exponent_simplify_constant(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, m, k = params["a"], params["m"], params["k"]
    ans = params["answer"]
    expr = rf"\dfrac{{{a}^{{x+{m}}} - {a}^{{x}}}}{{{a}^{{x+{k}}}}}"
    steps = [
        # 1. factor the shared power out of the numerator (the by-hand method line)
        MemoLine(
            rf"{expr} = \dfrac{{{a}^{{x}}\left({a}^{{{m}}} - 1\right)}}"
            rf"{{{a}^{{x}}\cdot {a}^{{{k}}}}}",
            hand=1,
        ),
        # 2. cancel aˣ and evaluate the constant
        MemoLine.of(
            Ticked(rf"= \dfrac{{{a**m} - 1}}{{{a**k}}}", engine=1),
            Ticked(rf" = {sympy.latex(ans)}", engine=1),
        ),
    ]
    return ProblemCard(
        instruction=(
            "Simplify to a single rational number, without using a calculator "
            r"(the answer is independent of the integer $x$):"
        ),
        display_math=expr,
        worked_steps=steps if detail == "full" else steps[-1:],
    )


@registers(exponential_equation_two_unknowns)
def template_exponential_equation_two_unknowns(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """2023 Nov P1 1.3: p^(m+a) ± p^(m+b) = q^(n+c) ± q^(n+d) for integers m and n;
    find m + n. The memo factors each side, writes each bracket as a power of the
    other prime, and equates both exponents to 0 (see
    ``content/problems/exponential_equation_two_unknowns.py``)."""
    p = params
    sides = {v: _tu_side(p, v) for v in "mn"}
    m, n = p["m"], p["n"]
    lhs, rhs = sides["m"], sides["n"]
    valued = rf"{lhs['low']}\cdot {p['bracket_m']} = {rhs['low']}\cdot {p['bracket_n']}"
    primed = rf"{lhs['low']}\cdot {lhs['other']} = {rhs['low']}\cdot {rhs['other']}"
    # the brackets as powers of the primes, when they are not primes already; the
    # prime-base mark, by hand, on the last of them
    *bracketed, as_primes = dict.fromkeys([valued, primed])
    steps = [
        MemoLine(rf"{lhs['factored']} = {rhs['factored']}", hand=1),
        *bracketed,
        MemoLine(as_primes, hand=1),
        rf"{_power(p['base_m'], _lin('m', p['lo_m'] - p['i']))} = "
        rf"{_power(p['base_n'], _lin('n', p['lo_n'] - p['j']))}"
        r"\quad \text{(different primes: both exponents are } 0)",
        MemoLine(rf"m = {m},\quad n = {n}", engine=1),
        MemoLine(rf"m + n = {p['answer']}", engine=1),
    ]
    return ProblemCard(
        instruction=(
            r"Given the equation below, where $m$ and $n$ are integers, determine "
            r"the value of $m + n$:"
        ),
        display_math=rf"{lhs['printed']} = {rhs['printed']}",
        worked_steps=steps if detail == "full" else steps[-3:],
    )


def _lin(var: str, c: int) -> str:
    """var + c as LaTeX: 'm', 'm+2', 'm-1'."""
    return var if c == 0 else f"{var}{c:+d}"


def _power(base: int, exp: str) -> str:
    return f"{base}^{{{exp}}}"


def _tu_side(p: dict, v: str) -> dict:
    """One side of the two-unknowns equation, printed, factored, and with its
    bracket as a power of the other side's prime."""
    base, hi, lo, sign = (p[f"{g}_{v}"] for g in ("base", "hi", "lo", "sign"))
    other_base = p["base_n" if v == "m" else "base_m"]
    k = hi - lo
    op = "+" if sign > 0 else "-"
    low = _power(base, _lin(v, lo))
    big = str(base) if k == 1 else _power(base, str(k))
    e = p["j" if v == "m" else "i"]
    return {
        "printed": rf"{_power(base, _lin(v, hi))} {op} {low}",
        "factored": rf"{low}\left({big} {op} 1\right)",
        "low": low,
        "other": str(other_base) if e == 1 else _power(other_base, str(e)),
    }


@registers(exponential_equation_lead)
def template_exponential_equation_lead(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """TODO: the card for 2025 November P1 1.1.4."""
    """Substitute, factorise the non-monic trinomial, reject u ≤ 0, then each kept
    u as a power of k: the fraction gives a negative x (2025 November P1 1.1.4)."""
    k, a = params["base"], params["a_coef"]
    frac = next(u for u in params["candidate_u"] if u.q != 1)
    whole = next(u for u in params["candidate_u"] if u.q == 1)
    first = rf"({a}u {'-' if frac > 0 else '+'} 1)"
    if whole == 0:
        factors = f"u{first}"
    else:
        second = rf"(u {'-' if whole > 0 else '+'} {abs(whole)})"
        factors = first + second
    steps = [
        rf"\text{{Let }} u = {k}^{{x}}\ (u > 0):\quad {params['quadratic_latex']}",
        rf"{factors} = 0",
        MemoLine.of(  # a tick per root
            Ticked(rf"u = {_tex_rational(frac)}", engine=1),
            r" \text{ or } ",
            Ticked(rf"u = {whole}", engine=1),
        ),
    ]
    # the kept u's mark on the rejecting line, or on the first back-substitution
    # when both are kept; the x-values' mark on the last line
    rejected = sorted(params["rejected_u"])
    if rejected:
        rej = r",\ ".join(_tex_rational(u) for u in rejected)
        steps.append(
            MemoLine(
                rf"{rej} {conv.le} 0 \Rightarrow \text{{reject }}({k}^x > 0)", engine=1
            )
        )
    valid = sorted(params["valid_u"])
    for i, u in enumerate(valid):
        x = sympy.log(u, k)
        x = int(sympy.nsimplify(x))
        power = rf"{k}^{{{x}}}"
        kept, last = int(i == 0 and not rejected), int(i == len(valid) - 1)
        head = rf"{k}^x = {_tex_rational(u)} = {power}"
        steps.append(
            MemoLine.of(
                Ticked(head, engine=kept) if kept else head,
                rf" \Rightarrow x = {x}",
                engine=last,
            )
        )
    return ProblemCard(
        instruction=r"Solve for $x$:",
        display_math=params["equation_latex"],
        worked_steps=steps if detail == "full" else steps[1:],
    )


def _each_u(cands: list) -> MemoLine:
    """The u-values, two marks: a tick on each when there are two."""
    us = [rf"u = {u}" for u in cands]
    if len(us) != 2:
        return MemoLine(r"\text{ or }".join(us), engine=2)
    return MemoLine.of(Ticked(us[0], engine=1), r"\text{ or }", Ticked(us[1], engine=1))


def _tex_rational(v) -> str:
    """A whole number as itself, a fraction as \\frac{p}{q} with its sign out front."""
    v = sympy.Rational(v)
    if v.q == 1:
        return str(v.p)
    sign = "-" if v < 0 else ""
    return rf"{sign}\frac{{{abs(v.p)}}}{{{v.q}}}"


@registers(monomial_quotient_indices)
def template_monomial_quotient_indices(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Simplify (x^a y^b) ÷ (x^c y^d) by subtracting the indices letter by letter
    (Cambridge 0580 2025 Specimen P4 3)."""
    letters, top, below = params["letters"], params["top"], params["below"]

    def power(letter: str, index) -> str:
        return letter if index == 1 else f"{letter}^{{{index}}}"

    def monomial(indices) -> str:
        return "".join(power(c, i) for c, i in zip(letters, indices, strict=True))

    def difference(a: int, c: int) -> str:
        return f"{a}-({c})" if c < 0 else f"{a}-{c}"

    rows = zip(letters, top, below, strict=True)
    subtracted = r"\,".join(f"{c}^{{{difference(a, b)}}}" for c, a, b in rows)
    answer = monomial((params["x_index"], params["y_index"]))
    full = [
        rf"{subtracted} \quad \text{{(divide: subtract the indices)}}",
        MemoLine(rf"= {answer}", engine=2),  # B2, the final answer
    ]
    return ProblemCard(
        instruction="Simplify.",
        display_math=(
            rf"\left({monomial(top)}\right) \div \left({monomial(below)}\right)"
        ),
        worked_steps=full if detail == "full" else full[-1:],
    )
