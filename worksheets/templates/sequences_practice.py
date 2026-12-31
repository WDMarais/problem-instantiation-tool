"""
Sequences & series templates for the practice families no paper asks yet: a series in
sigma notation both ways, unknowns in the terms, convergence, and the two sum formulas'
proofs. The papers' own families are in ``sequences.py``.
"""

from __future__ import annotations

import sympy

from content.problems.arith_terms_in_x import arith_terms_in_x
from content.problems.geo_convergence_in_x import geo_convergence_in_x
from content.problems.geo_series_sigma import geo_series_sigma
from content.problems.geo_terms_in_x import geo_terms_in_x
from content.problems.interleaved_sequences_in_x import interleaved_sequences_in_x
from content.problems.series_to_sigma import model as series_to_sigma_model
from content.problems.series_to_sigma import series_to_sigma
from content.problems.sum_formula_proofs import arith_sum_proof, geo_sum_proof
from worksheets.cards import MemoLine, ProblemCard, Ticked
from worksheets.conventions import NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._compound import (
    PartSpec,
    PartText,
    bind_conv,
    compose_parts,
)


def _tex(v) -> str:
    return sympy.latex(sympy.sympify(v))


def _in_brackets(v) -> str:
    """A value as it is substituted: bracketed when negative or a fraction."""
    v = sympy.sympify(v)
    return _tex(v) if v.is_integer and v >= 0 else rf"\left({_tex(v)}\right)"


def _power(a, r, exponent: str) -> str:
    """``a·r^exponent``, with a first term of 1 left out and one of −1 as a sign."""
    head = {1: "", -1: "-"}.get(a, rf"{_tex(a)} \cdot ")
    return rf"{head}{_in_brackets(r)}^{{{exponent}}}"


def _sigma(low, high, term: str, letter: str) -> str:
    """Σ of ``term``, which is bracketed when it opens with a minus."""
    body = rf"\left({term}\right)" if term.startswith("-") else term
    return rf"\sum_{{{letter}={low}}}^{{{high}}} {body}"


def _joined(terms) -> str:
    """Terms added up, each with its own sign: ``3 - 6 + 12``."""
    first, *rest = (_tex(t) for t in terms)
    return first + "".join(
        f" - {t[1:].lstrip()}" if t.startswith("-") else f" + {t}" for t in rest
    )


def _last_step(steps: list[str], detail: str) -> list[str]:
    return steps if detail == "full" else steps[-1:]


# ── sigma notation, both ways ──────────────────────────────────────────────────


@registers(geo_series_sigma)
def template_geo_series_sigma(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p = params
    low, high, n, r = p["low"], p["high"], p["n_terms"], p["base"]
    a, second = p["first"], sympy.Rational(p["first"]) * r
    exponent = "k" if p["shift"] == 0 else f"k - {p['shift']}"
    steps = [
        MemoLine(rf"k = {low}:\quad a = {_tex(a)}", engine=1),
        rf"k = {low + 1}:\quad T_2 = {_tex(second)}"
        rf"\;\Rightarrow\; r = {_tex(r)}",
        MemoLine(rf"n = {high} - {low} + 1 = {n}", engine=1),
        rf"S_{{{n}}} = \frac{{a\left(r^{{n}} - 1\right)}}{{r - 1}}"
        rf" = \frac{{{_tex(a)}\left({_in_brackets(r)}^{{{n}}} - 1\right)}}"
        rf"{{{_tex(r)} - 1}}",
        MemoLine(rf"S_{{{n}}} = {_tex(p['answer'])}", engine=2),
    ]
    return ProblemCard(
        instruction="Evaluate:",
        display_math=_sigma(low, high, _power(p["c"], r, exponent), "k"),
        worked_steps=_last_step(steps, detail),
    )


@registers(series_to_sigma)
def template_series_to_sigma(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    ask = series_to_sigma_model(params).ask("sigma")
    (a, *_), last, upper = params["terms"], params["last"], ask.result("upper")
    if params["kind"] == "arithmetic":
        d, term = ask.result("d"), _tex(ask.result("T_n"))
        steps = [
            rf"\text{{constant difference: }} d = {d}",
            rf"T_n = {a} + (n - 1)({d})",
            MemoLine(rf"T_n = {term}", engine=2),
            rf"{term} = {last}",
        ]
        summand = rf"\left({term}\right)"
    else:
        r = ask.result("r")
        term = summand = _power(a, r, "n - 1")
        steps = [
            rf"\text{{constant ratio: }} r = {_tex(r)}",
            MemoLine(rf"T_n = {term}", engine=2),
            rf"{term} = {_tex(last)}",
            rf"{_in_brackets(r)}^{{n - 1}} = {_tex(ask.result('power'))}",
        ]
    steps += [
        MemoLine(rf"n = {upper}", engine=1),
        _sigma(1, upper, summand, "n"),
    ]
    shown = _joined([*params["terms"]])
    end = _tex(last)
    tail = f" - {end[1:].lstrip()}" if end.startswith("-") else f" + {end}"
    return ProblemCard(
        instruction="Write the series in sigma notation, starting at $n = 1$:",
        display_math=rf"{shown} + \dots{tail}",
        worked_steps=_last_step(steps, detail),
    )


# ── unknowns in the terms ──────────────────────────────────────────────────────


def _linear(p: int, q: int, letter: str = "x") -> str:
    """``px + q`` as a term prints it: ``2x + 5``, ``-x - 3``, ``4``."""
    if p == 0:
        return str(q)
    head = {1: letter, -1: f"-{letter}"}.get(p, f"{p}{letter}")
    return head if q == 0 else f"{head} {'+' if q > 0 else '-'} {abs(q)}"


def _in_x(expr) -> str:
    """A linear expression in x, x first."""
    x = sympy.Symbol("x")
    p = sympy.expand(expr).coeff(x)
    return _linear(int(p), int(sympy.expand(expr - p * x)))


def _taken_away(term: str) -> str:
    """A printed term after a minus sign: bracketed unless it is one positive term."""
    return f"({term})" if " " in term or term.startswith("-") else term


@registers(arith_terms_in_x)
def template_arith_terms_in_x(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    t1, t2, t3 = (_linear(p, q) for p, q in zip(params["ps"], params["qs"]))
    g1, g2 = _in_x(params["gap_1"]), _in_x(params["gap_2"])
    p1, p2, p3 = params["ps"]
    q1, q2, q3 = params["qs"]
    coefficient, constant = 2 * p2 - p1 - p3, q3 - 2 * q2 + q1
    value = params["x"]
    at_x = r";\ ".join(str(t.subs("x", value)) for t in params["terms"])
    steps = [
        MemoLine(rf"T_2 - T_1 = {t2} - {_taken_away(t1)} = {g1}", engine=1),
        MemoLine(rf"T_3 - T_2 = {t3} - {_taken_away(t2)} = {g2}", engine=1),
        rf"{g1} = {g2}",
        rf"{_linear(coefficient, 0)} = {constant}",
        MemoLine(rf"x = {value}", engine=1),
    ]
    return ProblemCard(
        instruction=(
            "The following are three consecutive terms of an arithmetic sequence. "
            "Calculate the value of $x$."
        ),
        display_math=rf"{t1};\quad {t2};\quad {t3}",
        worked_steps=[*steps, rf"\text{{Check: }} {at_x}"]
        if detail == "full"
        else steps[-1:],
    )


@registers(geo_terms_in_x)
def template_geo_terms_in_x(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    t1, t2, t3 = (_linear(p, q) for p, q in zip(params["ps"], params["qs"]))
    equation, roots = params["equation"], sorted(params["roots"])
    values = sorted(params["values"])
    joined = r"\ \text{or}\ ".join(f"x = {v}" for v in roots)
    # one power of x isn't factorised, so a linear equation goes straight to x
    factored = sympy.factor(equation)
    steps = [
        r"\frac{T_2}{T_1} = \frac{T_3}{T_2}"
        r" \;\Rightarrow\; (T_2)^2 = T_1 \cdot T_3",
        rf"({t2})^2 = ({t1})({t3})",
        rf"{_tex(equation)} = 0",
    ]
    if sympy.degree(equation) == 2 and factored != equation:
        steps.append(rf"{_tex(factored)} = 0")
    steps.append(MemoLine(joined, engine=3 if len(values) == len(roots) else 0))
    for v in roots:
        at_v = r";\ ".join(str(t.subs("x", v)) for t in params["terms"])
        if v in values:
            steps.append(rf"\text{{Check }} x = {v}:\ {at_v}")
        else:
            steps.append(
                rf"x = {v}:\ {at_v}\quad\text{{(a term is 0, so no ratio: rejected)}}"
            )
    answer = MemoLine(
        r"\therefore\ " + r"\ \text{or}\ ".join(f"x = {v}" for v in values), engine=3
    )
    if len(values) < len(roots):
        steps.append(answer)
    return ProblemCard(
        instruction=(
            "The following are three consecutive terms of a geometric sequence. "
            "Calculate the possible value(s) of $x$."
        ),
        display_math=rf"{t1};\quad {t2};\quad {t3}",
        worked_steps=steps if detail == "full" else [answer],
    )


# ── convergence ────────────────────────────────────────────────────────────────


def _times_power(coefficient, inside: str, power: int) -> str:
    """``coefficient·(inside)^power`` without its sign, a fraction over one line."""
    c = abs(sympy.Rational(coefficient))
    # over a line of its own, a bare px + q needs no brackets
    alone = power == 1 and c.p == 1 and c.q > 1
    base = inside if inside == "x" or alone else f"({inside})"
    body = base if power == 1 else f"{base}^{power}"
    top = body if c.p == 1 else f"{c.p}{body}"
    return top if c.q == 1 else rf"\frac{{{top}}}{{{c.q}}}"


@registers(geo_convergence_in_x)
def template_geo_convergence_in_x(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, sign, p, q, s = (params[k] for k in ("a", "sign", "p", "q", "s"))
    inside = _linear(p, q)
    c = sympy.Rational(sign, s)
    t2, t3 = _times_power(a * c, inside, 1), _times_power(a * c**2, inside, 2)
    minus = "-" if sign < 0 else "+"
    ratio = f"{'-' if sign < 0 else ''}{_times_power(c, inside, 1)}"
    if s == 1 and sign > 0:
        ratio = inside
    lo, hi = params["values"].start, params["values"].end
    # times s, and by −1 when the ratio has a minus: the ends swap, −s and s again
    steps = [
        MemoLine(rf"r = \frac{{T_2}}{{T_1}} = {ratio}", engine=1),
        rf"\text{{converges when }} -1 < r < 1:\quad -1 < {ratio} < 1",
        # a bare x is already the answer line
        *([rf"-{s} < {inside} < {s}"] if (s, sign) != (1, 1) and inside != "x" else []),
        *([rf"{-s - q} < {_linear(p, 0)} < {s - q}"] if p != 1 and q else []),
        MemoLine(rf"{lo} < x < {hi}", engine=2),
    ]
    return ProblemCard(
        instruction="For which values of $x$ will the following series converge?",
        display_math=rf"{a} {minus} {t2} + {t3} {minus} \dots",
        worked_steps=_last_step(steps, detail),
    )


# ── two sequences taken in turn (compound) ─────────────────────────────────────


@registers(interleaved_sequences_in_x)
def template_interleaved_sequences_in_x(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card: an arithmetic sequence in x in the odd places and a
    geometric one in the even places."""
    return ProblemCard(
        instruction=(
            "The sequence below is made of an arithmetic sequence and a geometric "
            "sequence, whose terms are taken in turn:"
        ),
        display_math=_terms_list(params["terms"]),
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(INTERLEAVED_IN_X_PARTS, conv),
            interleaved_sequences_in_x,
            params,
            detail,
        ),
    )


def _terms_list(terms) -> str:
    return r";\ ".join(_tex(t) for t in terms) + r";\ \dots"


def _interleaved_next(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "Write down the next TWO terms of the sequence.",
        [
            rf"\text{{in }} x:\ {_terms_list(p['in_x'])}\quad d = {_tex(p['d'])}",
            MemoLine(rf"T_7 = {_tex(p['next_x'])}", engine=1),
            rf"\text{{numbers: }} {_terms_list(p['numbers'])}\quad r = {_tex(p['r'])}",
            MemoLine(rf"T_8 = {_tex(p['next_num'])}", engine=1),
        ],
    )


def _interleaved_general(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "Determine the general term, in terms of $n$ and $x$, of the arithmetic "
        "sequence.",
        [
            rf"{_tex(p['a_x'])} + (n - 1)({_tex(p['d'])})",
            MemoLine(rf"= {_n_x(p)}", engine=2),
        ],
    )


def _n_x(p: dict) -> str:
    """The general term as one bracket times x: ``(2n + 1)x``, ``3nx``."""
    e, rest = p["e"], p["c"] - p["e"]
    return f"{_linear(e, 0, 'n')}x" if rest == 0 else f"({_linear(e, rest, 'n')})x"


def _interleaved_far(p: dict, *, conv: Conventions) -> PartText:
    q, j = p["q"], p["j"]
    return PartText(
        f"Calculate $T_{{{p['place']}}}$ of the given sequence. Leave your answer as a "
        "power.",
        [
            MemoLine(
                rf"T_{{{p['place']}}} \text{{ is term }} {j} \text{{ of the geometric "
                r"sequence}",
                engine=1,
            ),
            MemoLine(rf"r = {_tex(p['r'])}", engine=1),
            rf"{_tex(p['r'])}\left({_tex(p['r'])}\right)^{{{j - 1}}}",
            MemoLine(rf"= \left(\frac{{1}}{{{q}}}\right)^{{{j}}}", engine=1),
        ],
    )


def _interleaved_x(p: dict, *, conv: Conventions) -> PartText:
    r, n_x, n_num = _tex(p["r"]), p["n_x"], p["n_num"]
    total = conv.num_tex(f"{float(p['total']):.2f}")
    sum_num = conv.num_tex(f"{float(p['sum_num']):.4f}")
    value = p["x"]
    shown = value if value == int(value) else conv.num_tex(f"{float(value):.1f}")
    return PartText(
        f"The sum of the first {p['N']} terms of the given sequence is ${total}$, "
        "correct to TWO decimal places. Calculate the value of $x$, correct to ONE "
        "decimal place.",
        [
            MemoLine.of(
                Ticked(rf"{n_x} \text{{ terms in }} x", engine=1),
                r",\quad ",
                Ticked(rf"{n_num} \text{{ numbers}}", engine=1),
            ),
            MemoLine(
                rf"S_{{{n_x}}} = \frac{{{n_x}}}{{2}}\left[2({_tex(p['a_x'])}) + "
                rf"{n_x - 1}({_tex(p['d'])})\right] = {_tex(sympy.expand(p['sum_x']))}",
                engine=1,
            ),
            MemoLine(
                rf"S_{{{n_num}}} = \frac{{{r}\left(1 - \left({r}\right)^{{{n_num}}}"
                rf"\right)}}{{1 - {r}}} \approx {sum_num}",
                engine=1,
            ),
            MemoLine(
                rf"{_tex(sympy.expand(p['sum_x']))} + {sum_num} = {total}", hand=1
            ),
            MemoLine(rf"x = {shown}", engine=1),
        ],
    )


INTERLEAVED_IN_X_PARTS = (
    PartSpec("next", _interleaved_next, default_marks=2),
    PartSpec("general", _interleaved_general, default_marks=2),
    PartSpec("far_term", _interleaved_far, default_marks=3),
    PartSpec("x", _interleaved_x, default_marks=6),
)


# ── the proofs of the sum formulas ─────────────────────────────────────────────

_ARITH_STATEMENT = {
    "with_d": r"S_n = \frac{n}{2}\left[2a + (n - 1)d\right]",
    "with_last": r"S_n = \frac{n}{2}(a + l)",
}
_GEO_STATEMENT = {
    "r_minus_1": r"S_n = \frac{a(r^n - 1)}{r - 1}",
    "1_minus_r": r"S_n = \frac{a(1 - r^n)}{1 - r}",
}


@registers(arith_sum_proof)
def template_arith_sum_proof(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    statement = _ARITH_STATEMENT[params["form"]]
    if params["form"] == "with_d":
        given = "first term $a$ and common difference $d$"
        last, before, pair = "[a + (n - 1)d]", "[a + (n - 2)d]", "[2a + (n - 1)d]"
    else:
        given = "first term $a$, common difference $d$ and last term $l$"
        last, before, pair = "l", "(l - d)", "(a + l)"
    steps = [
        MemoLine(
            rf"S_n = a + (a + d) + \dots + {before} + {last}\quad\dots(1)", hand=1
        ),
        MemoLine(
            rf"S_n = {last} + {before} + \dots + (a + d) + a\quad\dots(2)", hand=1
        ),
        MemoLine(rf"(1) + (2):\quad 2S_n = {pair} + {pair} + \dots + {pair}", hand=1),
        MemoLine(rf"2S_n = n{pair}\quad(n \text{{ equal terms}})", hand=1),
        rf"\therefore\ {statement}",
    ]
    return ProblemCard(
        instruction=(
            f"An arithmetic series has {given}. Prove that the sum of "
            "its first $n$ terms is:"
        ),
        display_math=statement,
        worked_steps=_last_step(steps, detail),
    )


@registers(geo_sum_proof)
def template_geo_sum_proof(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    statement = _GEO_STATEMENT[params["form"]]
    if params["form"] == "r_minus_1":
        order, left, right = "(2) - (1)", "rS_n - S_n", "ar^n - a"
        factored = "S_n(r - 1) = a(r^n - 1)"
    else:
        order, left, right = "(1) - (2)", "S_n - rS_n", "a - ar^n"
        factored = "S_n(1 - r) = a(1 - r^n)"
    steps = [
        MemoLine(
            r"S_n = a + ar + ar^2 + \dots + ar^{n - 2} + ar^{n - 1}\quad\dots(1)",
            hand=1,
        ),
        MemoLine(
            r"rS_n = ar + ar^2 + ar^3 + \dots + ar^{n - 1} + ar^n\quad\dots(2)", hand=1
        ),
        MemoLine(rf"{order}:\quad {left} = {right}", hand=1),
        MemoLine(factored, hand=1),
        rf"\therefore\ {statement}\quad(r \neq 1)",
    ]
    return ProblemCard(
        instruction=(
            "A geometric series has first term $a$ and common ratio $r$, $r \\neq 1$. "
            "Prove that the sum of its first $n$ terms is:"
        ),
        display_math=statement,
        worked_steps=_last_step(steps, detail),
    )
