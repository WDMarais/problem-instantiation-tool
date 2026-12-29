"""
Sequences & series templates for the practice families no paper asks yet: a series in
sigma notation both ways, unknowns in the terms, convergence, and the two sum formulas'
proofs. The papers' own families are in ``sequences.py``.
"""

from __future__ import annotations

import sympy

from content.problems.geo_series_sigma import geo_series_sigma
from content.problems.series_to_sigma import model as series_to_sigma_model
from content.problems.series_to_sigma import series_to_sigma
from worksheets.cards import MemoLine, ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.registration import registers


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
