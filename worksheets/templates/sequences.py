"""
Sequences & series templates: arithmetic, geometric and quadratic sequences,
sequence classification, series sums and the expansion batch.
"""

from __future__ import annotations

from functools import partial

import sympy

from content.problems import arithmetic_sequence as arith_seq
from content.problems import geometric_sequence as geo_seq
from content.problems import quadratic_sequence as quad_seq
from content.problems import series as series_fam
from content.problems.arith_series_term_sum_sigma import arith_series_term_sum_sigma
from content.problems.arith_series_term_sum_sigma import (
    model as arith_series_term_sum_sigma_model,
)
from content.problems.arith_sigma_lower_limit import arith_sigma_lower_limit
from content.problems.arithmetic_sequence import find_missing as arith_find_missing
from content.problems.arithmetic_sequence import find_n as arith_find_n
from content.problems.arithmetic_sequence import find_term as arith_find_term
from content.problems.arithmetic_sequence import from_two_terms as arith_from_two_terms
from content.problems.arithmetic_sequence import next_terms as arith_next_terms
from content.problems.arithmetic_sequence import (
    nth_term_formula as arith_nth_term_formula,
)
from content.problems.arithmetic_series import arithmetic_series
from content.problems.arithmetic_series import model as arithmetic_series_model
from content.problems.geo_series_in_t import geo_series_in_t
from content.problems.geo_sigma_upper_limit import geo_sigma_upper_limit
from content.problems.geo_sigma_upper_limit import (
    model as geo_sigma_upper_limit_model,
)
from content.problems.geometric_sequence import find_missing as geo_find_missing
from content.problems.geometric_sequence import find_n as geo_find_n
from content.problems.geometric_sequence import find_term as geo_find_term
from content.problems.geometric_sequence import from_two_terms as geo_from_two_terms
from content.problems.geometric_sequence import next_terms as geo_next_terms
from content.problems.geometric_sequence import nth_term_formula as geo_nth_term_formula
from content.problems.linked_series_first_term import linked_series_first_term
from content.problems.linked_series_first_term import (
    model as linked_series_first_term_model,
)
from content.problems.quad_pattern_context_max import CONTEXTS as QCM_CONTEXTS
from content.problems.quad_pattern_context_max import quad_pattern_context_max
from content.problems.quad_pattern_from_differences import (
    model as quad_pattern_from_differences_model,
)
from content.problems.quad_pattern_from_differences import (
    quad_pattern_from_differences,
)
from content.problems.quad_pattern_in_x import model as quad_pattern_in_x_model
from content.problems.quad_pattern_in_x import quad_pattern_in_x
from content.problems.quad_pattern_show import model as quad_pattern_show_model
from content.problems.quad_pattern_show import quad_pattern_show
from content.problems.quadratic_sequence import (
    consecutive_diff as quad_consecutive_diff,
)
from content.problems.quadratic_sequence import find_n as quad_find_n
from content.problems.quadratic_sequence import find_term as quad_find_term
from content.problems.quadratic_sequence import next_terms as quad_next_terms
from content.problems.quadratic_sequence import (
    nth_term_formula as quad_nth_term_formula,
)
from content.problems.quadratic_sequence import shift_negative as quad_shift_negative
from content.problems.sequence_classification import (
    admissible_types,
    identify_sequence_type,
    is_arithmetic,
    is_geometric,
    possible_sequence_types,
)
from content.problems.series import (
    arithmetic_series_sum,
    geometric_series_finite,
    geometric_series_infinite,
)
from content.problems.series import find_n_from_sum as arith_series_find_n
from content.problems.series import sigma_evaluate as arith_series_sigma
from content.problems.shrinking_circles import model as shrinking_circles_model
from content.problems.shrinking_circles import shrinking_circles
from content.problems.slow_clock_series import FRACTIONS, slow_clock_series
from content.problems.slow_clock_series import model as slow_clock_series_model
from content.problems.unlabeled_sequences import (
    arith_find_term_unlabeled,
    arith_nth_unlabeled,
    geo_find_term_unlabeled,
    geo_nth_unlabeled,
    quad_nth_unlabeled,
)
from content.steps.sequences import first as sequences_first
from worksheets.cards import (
    MemoLine,
    ProblemCard,
    Ticked,
)
from worksheets.conventions import NSC, Conventions
from worksheets.registration import register, registers
from worksheets.templates._compound import (
    PartSpec,
    PartText,
    bind_conv,
    compose_parts,
)
from worksheets.templates._format import _half_up

# ── sequences & series: display helpers ────────────────────────────────────────


def _seq_display(terms: list) -> str:
    """Semicolon-separated sequence terms with a trailing ellipsis (NSC style)."""
    body = r";\ ".join(sympy.latex(sympy.sympify(t)) for t in terms)
    return body + r";\ \dots"


def _coef(k: int) -> str:
    """*k* in front of a letter or a bracket: 3 in 3d, nothing in d."""
    return "" if k == 1 else str(k)


def _seq_noun(word: str, labeled: bool) -> str:
    """ "the arithmetic sequence" when labelled, else "the sequence" — so an
    unlabelled variant forces the student to classify before choosing a method."""
    return f"the {word} sequence" if labeled else "the sequence"


def _series_display(terms: list) -> str:
    """Sign-aware '+'-joined series terms with a trailing ellipsis."""
    parts = [sympy.latex(sympy.sympify(terms[0]))]
    for t in terms[1:]:
        s = sympy.latex(sympy.sympify(t))
        if s.startswith("-"):
            parts.append(" - " + s[1:].lstrip())
        else:
            parts.append(" + " + s)
    return "".join(parts) + r" + \dots"


# ── sequences & series: arithmetic templates ────────────────────────────────────


@registers(arith_nth_term_formula)
def template_arith_nth_term_formula(
    params: dict, detail: str = "full", labeled: bool = True, *, conv: Conventions = NSC
) -> ProblemCard:
    m = arith_seq.nth_term_model(params)
    a = m.givens["a"]
    d = m.ask("general_term").result("d")
    ans = sympy.latex(m.ask("general_term").result("T_n"))
    if detail == "full":
        steps = [
            rf"a = {a}, \quad d = {d}",
            r"T_n = a + (n-1)d",
            rf"T_n = {a} + (n-1)({d})",
            MemoLine(rf"T_n = {ans}", engine=2),
        ]
    else:
        steps = [rf"a = {a}, \quad d = {d}", MemoLine(rf"T_n = {ans}", engine=2)]
    return ProblemCard(
        instruction=(
            f"Determine the general term $T_n$ of {_seq_noun('arithmetic', labeled)}:"
        ),
        display_math=_seq_display(list(m.givens["terms"])),
        worked_steps=steps,
    )


@registers(arith_find_term)
def template_arith_find_term(
    params: dict, detail: str = "full", labeled: bool = True, *, conv: Conventions = NSC
) -> ProblemCard:
    m = arith_seq.find_term_model(params)
    a, nt, (t1, t2, t3) = m.givens["a"], m.givens["k"], m.givens["terms"]
    d, ans = m.ask("term").result("d"), m.ask("term").result("T_k")
    if detail == "full":
        steps = [
            rf"a = {a}, \quad d = {d}",
            r"T_n = a + (n-1)d",
            rf"T_{{{nt}}} = {a} + ({nt}-1)({d})",
            MemoLine(rf"T_{{{nt}}} = {ans}", engine=2),
        ]
    else:
        steps = [MemoLine(rf"T_{{{nt}}} = {a} + ({nt}-1)({d}) = {ans}", engine=2)]
    return ProblemCard(
        instruction=(
            rf"Calculate the ${nt}^{{\text{{th}}}}$ term, $T_{{{nt}}}$, "
            f"of {_seq_noun('arithmetic', labeled)}:"
        ),
        display_math=_seq_display([t1, t2, t3]),
        worked_steps=steps,
    )


@registers(arith_find_n)
def template_arith_find_n(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = arith_seq.find_n_model(params)
    a, target, (t1, t2, t3) = m.givens["a"], m.givens["value"], m.givens["terms"]
    d, ans = m.ask("which_term").result("d"), m.ask("which_term").result("n_value")
    if detail == "full":
        steps = [
            rf"a = {a}, \quad d = {d}",
            rf"T_n = {a} + (n-1)({d}) = {target}",
            MemoLine(rf"n = {ans}", engine=2),
        ]
    else:
        steps = [
            MemoLine(
                rf"{a} + (n-1)({d}) = {target} \;\Rightarrow\; n = {ans}", engine=2
            )
        ]
    return ProblemCard(
        instruction=rf"Which term of the arithmetic sequence is equal to ${target}$?",
        display_math=_seq_display([t1, t2, t3]),
        worked_steps=steps,
    )


@registers(arith_find_missing)
def template_arith_find_missing(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = arith_seq.find_missing_model(params)
    tb, ta, ans = m.givens["before"], m.givens["after"], m.ask("missing").result("x")
    if detail == "full":
        steps = [
            r"x = \frac{T_{k-1} + T_{k+1}}{2} \quad (\text{arithmetic mean})",
            rf"x = \frac{{{tb} + {_paren(ta)}}}{{2}}",
            MemoLine(rf"x = {ans}", engine=2),
        ]
    else:
        steps = [MemoLine(rf"x = \frac{{{tb} + {_paren(ta)}}}{{2}} = {ans}", engine=2)]
    return ProblemCard(
        instruction="Determine the missing term $x$ in the arithmetic sequence:",
        display_math=rf"{tb};\ x;\ {ta}",
        worked_steps=steps,
    )


@registers(arith_next_terms)
def template_arith_next_terms(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = arith_seq.next_terms_model(params)
    shown, last, ask = list(m.givens["terms"]), m.givens["last"], m.ask("next_two")
    d, n1, n2 = ask.result("d"), ask.result("next_1"), ask.result("next_2")
    if detail == "full":
        steps = [
            rf"d = {shown[1]} - {_paren(shown[0])} = {d}",
            MemoLine(rf"T_{{next}} = {last} + {_paren(d)} = {n1}", engine=1),
            MemoLine(rf"{n1} + {_paren(d)} = {n2}", engine=1),
        ]
    else:
        steps = [
            MemoLine.of(
                rf"d = {d}; \quad ",
                Ticked(str(n1), engine=1),
                r",\ ",
                Ticked(str(n2), engine=1),
            )
        ]
    return ProblemCard(
        instruction="Write down the next two terms of the arithmetic sequence:",
        display_math=_seq_display(shown),
        worked_steps=steps,
    )


# ── sequences & series: geometric templates ─────────────────────────────────────


@registers(geo_nth_term_formula)
def template_geo_nth_term_formula(
    params: dict, detail: str = "full", labeled: bool = True, *, conv: Conventions = NSC
) -> ProblemCard:
    m = geo_seq.nth_term_model(params)
    a, r = m.givens["a"], m.ask("general_term").result("r")
    ans = sympy.latex(m.ask("general_term").result("T_n"))
    if detail == "full":
        steps = [
            rf"a = {a}, \quad r = {r}",
            r"T_n = a \cdot r^{\,n-1}",
            rf"T_n = ({a})({r})^{{\,n-1}}",
            MemoLine(rf"T_n = {ans}", engine=2),
        ]
    else:
        steps = [rf"a = {a}, \quad r = {r}", MemoLine(rf"T_n = {ans}", engine=2)]
    return ProblemCard(
        instruction=(
            f"Determine the general term $T_n$ of {_seq_noun('geometric', labeled)}:"
        ),
        display_math=_seq_display(list(m.givens["terms"])),
        worked_steps=steps,
    )


@registers(geo_find_term)
def template_geo_find_term(
    params: dict, detail: str = "full", labeled: bool = True, *, conv: Conventions = NSC
) -> ProblemCard:
    m = geo_seq.find_term_model(params)
    a, nt, (t1, t2, t3) = m.givens["a"], m.givens["k"], m.givens["terms"]
    r, ans = m.ask("term").result("r"), m.ask("term").result("T_k")
    # r and the term are rational on a shrinking sequence, so both go through
    # sympy.latex — "1/2" would print as a slash where the page wants a fraction
    r_l, ans_l = sympy.latex(sympy.sympify(r)), sympy.latex(sympy.sympify(ans))
    if detail == "full":
        steps = [
            rf"a = {a}, \quad r = {r_l}",
            r"T_n = a \cdot r^{\,n-1}",
            rf"T_{{{nt}}} = ({a})\left({r_l}\right)^{{{nt}-1}}",
            MemoLine(rf"T_{{{nt}}} = {ans_l}", engine=2),
        ]
    else:
        steps = [
            MemoLine(
                rf"T_{{{nt}}} = ({a})\left({r_l}\right)^{{{nt}-1}} = {ans_l}", engine=2
            )
        ]
    return ProblemCard(
        instruction=(
            rf"Calculate the ${nt}^{{\text{{th}}}}$ term, $T_{{{nt}}}$, "
            f"of {_seq_noun('geometric', labeled)}:"
        ),
        display_math=_seq_display([t1, t2, t3]),
        worked_steps=steps,
    )


# ── sequences & series: quadratic templates ─────────────────────────────────────


def _quad_formula_latex(a: int, b: int, c: int) -> str:
    """LaTeX for Tₙ = an² + bn + c with signs tidied by SymPy."""
    n = sympy.Symbol("n")
    return sympy.latex(
        sympy.Integer(a) * n**2 + sympy.Integer(b) * n + sympy.Integer(c)
    )


def _quadratic_in_n(a: int, b: int, c: int) -> list[str]:
    """The lines an² + bn + c = 0 and its factors, for a quadratic that factorises."""
    n = sympy.Symbol("n")
    factored = sympy.latex(sympy.factor(a * n**2 + b * n + c))
    return [rf"{_quad_formula_latex(a, b, c)} = 0", rf"{factored} = 0"]


@registers(quad_nth_term_formula)
def template_quad_nth_term_formula(
    params: dict, detail: str = "full", labeled: bool = True, *, conv: Conventions = NSC
) -> ProblemCard:
    m = quad_seq.nth_term_model(params)
    ask = m.ask("general_term")
    a, b, c = ask.result("a"), ask.result("b"), ask.result("c")
    t1, t2, t3, t4 = m.givens["terms"]
    d1, d2, d3 = t2 - t1, t3 - t2, t4 - t3
    ans = sympy.latex(ask.result("T_n"))
    if detail == "full":
        steps = [
            rf"\Delta:\ {d1},\ {d2},\ {d3}\qquad \Delta^2:\ {d2 - d1},\ {d3 - d2}",
            rf"2a = {2 * a} \;\Rightarrow\; a = {a}",
            rf"3a + b = {d1} \;\Rightarrow\; b = {b}",
            rf"a + b + c = {t1} \;\Rightarrow\; c = {c}",
            MemoLine(rf"T_n = {ans}", engine=3),
        ]
    else:
        steps = [rf"a = {a},\ b = {b},\ c = {c}", MemoLine(rf"T_n = {ans}", engine=3)]
    return ProblemCard(
        instruction=(
            f"Determine the general term $T_n$ of {_seq_noun('quadratic', labeled)}:"
        ),
        display_math=_seq_display([t1, t2, t3, t4]),
        worked_steps=steps,
    )


@registers(quad_find_term)
def template_quad_find_term(
    params: dict, detail: str = "full", labeled: bool = True, *, conv: Conventions = NSC
) -> ProblemCard:
    m = quad_seq.find_term_model(params)
    ask = m.ask("term")
    a, b, c = ask.result("a"), ask.result("b"), ask.result("c")
    t1, t2, t3 = m.givens["terms"]
    nt, ans = m.givens["k"], ask.result("T_k")
    d1, d2 = t2 - t1, t3 - t2
    f_l = _quad_formula_latex(a, b, c)
    if detail == "full":
        steps = [
            rf"\Delta:\ {d1},\ {d2}\qquad \Delta^2 = {d2 - d1} \;\Rightarrow\; a = {a}",
            rf"3a + b = {d1},\ \ a + b + c = {t1} \;\Rightarrow\; b = {b},\ c = {c}",
            rf"T_n = {f_l}",
            MemoLine(rf"T_{{{nt}}} = {ans}", engine=3),
        ]
    else:
        steps = [rf"T_n = {f_l}", MemoLine(rf"T_{{{nt}}} = {ans}", engine=3)]
    return ProblemCard(
        instruction=(
            rf"Calculate the ${nt}^{{\text{{th}}}}$ term, $T_{{{nt}}}$, "
            f"of {_seq_noun('quadratic', labeled)}:"
        ),
        display_math=_seq_display([t1, t2, t3]),
        worked_steps=steps,
    )


@registers(quad_consecutive_diff)
def template_quad_consecutive_diff(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = quad_seq.consecutive_diff_model(params)
    ask = m.ask("larger_term")
    a, b = ask.result("a"), ask.result("b")
    shown = list(m.givens["terms"])
    d, n, larger = m.givens["D"], ask.result("n_index"), ask.result("larger_term")
    f_l = _quad_formula_latex(a, b, ask.result("c"))
    ab = a + b
    ab_str = "" if ab == 0 else f"+ {ab}" if ab > 0 else f"- {-ab}"
    if detail == "full":
        steps = [
            rf"T_n = {f_l}",
            rf"T_{{n+1}} - T_n = 2an + (a+b) = {2 * a}n {ab_str}",
            MemoLine(rf"{2 * a}n {ab_str} = {d} \;\Rightarrow\; n = {n}", engine=1),
            MemoLine(rf"\text{{larger term}} = T_{{{n + 1}}} = {larger}", engine=2),
        ]
    else:
        steps = [
            MemoLine(rf"{2 * a}n {ab_str} = {d} \;\Rightarrow\; n = {n}", engine=1),
            MemoLine(rf"T_{{{n + 1}}} = {larger}", engine=2),
        ]
    return ProblemCard(
        instruction=(
            rf"Two consecutive terms of the quadratic sequence differ by ${d}$. "
            r"Calculate the value of the larger term."
        ),
        display_math=_seq_display(shown),
        worked_steps=steps,
    )


@registers(quad_shift_negative)
def template_quad_shift_negative(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = quad_seq.shift_negative_model(params)
    shown, last = list(m.givens["terms"]), m.givens["last"]
    gt = sympy.latex(m.givens["T_n"])
    ask = m.ask("m_range")
    ti, tb = ask.result("t_interior"), ask.result("t_boundary")
    m_lo, m_hi = ask.result("m_low"), ask.result("m_high")
    if detail == "full":
        steps = [
            MemoLine(
                rf"T_2 = T_{{{last - 1}}} = {ti}\ \text{{(largest interior term)}};\ "
                rf"{ti} + m < 0 \;\Rightarrow\; m < {m_hi}",
                engine=1,
            ),
            MemoLine(
                rf"T_1 = T_{{{last}}} = {tb}\ \text{{must stay}} {conv.ge} 0;\ "
                rf"{tb} + m {conv.ge} 0 \;\Rightarrow\; m {conv.ge} {m_lo}",
                engine=1,
            ),
            MemoLine(rf"\therefore\ {m_lo} {conv.le} m < {m_hi}", engine=1),
        ]
    else:
        steps = [MemoLine(rf"{m_lo} {conv.le} m < {m_hi}", engine=3)]
    return ProblemCard(
        instruction=(
            rf"The value of $m$ is added to each term of the quadratic sequence "
            rf"(general term $T_n = {gt}$). Determine the values of $m$ for which "
            rf"only the terms between $T_1$ and $T_{{{last}}}$ will be negative."
        ),
        display_math=_seq_display(shown),
        worked_steps=steps,
    )


@registers(quad_next_terms)
def template_quad_next_terms(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = quad_seq.next_terms_model(params)
    shown, ask = list(m.givens["terms"]), m.ask("next_two")
    n1, n2 = ask.result("next_1"), ask.result("next_2")
    d1 = [shown[i + 1] - shown[i] for i in range(3)]
    sd, f4, f5 = ask.result("s"), ask.result("f4"), ask.result("f5")
    if detail == "full":
        change = f"- {-sd}" if sd < 0 else f"+ {sd}"
        steps = [
            rf"\Delta:\ {d1[0]},\ {d1[1]},\ {d1[2]}\qquad \Delta^2 = {sd}",
            MemoLine(rf"T_5 = {shown[-1]} + ({f4} {change}) = {n1}", engine=1),
            MemoLine(rf"T_6 = {n1} + ({f5} {change}) = {n2}", engine=1),
        ]
    else:
        steps = [
            MemoLine.of(
                rf"\Delta^2 = {sd};\quad ",
                Ticked(str(n1), engine=1),
                r",\ ",
                Ticked(str(n2), engine=1),
            )
        ]
    return ProblemCard(
        instruction="Write down the next two terms of the quadratic sequence:",
        display_math=_seq_display(shown),
        worked_steps=steps,
    )


@registers(quad_find_n)
def template_quad_find_n(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = quad_seq.find_n_model(params)
    ask = m.ask("which_term")
    a, b, c = ask.result("a"), ask.result("b"), ask.result("c")
    t1, t2, t3 = m.givens["terms"]
    target, ans = m.givens["value"], ask.result("n_value")
    or_l = sympy.latex(ask.result("other_root"))
    f_l = _quad_formula_latex(a, b, c)
    if detail == "full":
        d1, d2 = t2 - t1, t3 - t2
        steps = [
            rf"\Delta:\ {d1},\ {d2}\qquad \Delta^2 = {d2 - d1} \;\Rightarrow\; a = {a}",
            rf"3a + b = {d1},\ \ a + b + c = {t1} \;\Rightarrow\; b = {b},\ c = {c}",
            rf"T_n = {f_l}",
            rf"{f_l} = {target}",
            *_quadratic_in_n(a, b, c - target),
            rf"n = {ans} \quad\text{{or}}\quad n = {or_l}\ (\text{{reject}},\ n>0)",
            MemoLine(rf"n = {ans}", engine=4),
        ]
    else:
        steps = [MemoLine(rf"{f_l} = {target} \;\Rightarrow\; n = {ans}", engine=4)]
    return ProblemCard(
        instruction=rf"Which term of the quadratic sequence is equal to ${target}$?",
        display_math=_seq_display([t1, t2, t3]),
        worked_steps=steps,
    )


# ── sequences & series: classification atom ─────────────────────────────────────


def _classify_reason(terms: list[int], answer: str) -> list[str]:
    """Worked reason for the classification: the actual difference/ratio tests a
    student would run, concluding with the type in bold."""
    d = [terms[i + 1] - terms[i] for i in range(3)]
    diff_line = rf"T_2 - T_1 = {d[0]},\quad T_3 - T_2 = {d[1]},\quad T_4 - T_3 = {d[2]}"
    if answer == "arithmetic":
        return [
            diff_line,
            rf"\text{{constant difference }} d = {d[0]}"
            r" \;\Rightarrow\; \textbf{arithmetic}",
        ]
    if answer == "geometric":
        ratios = [sympy.Rational(terms[i + 1], terms[i]) for i in range(3)]
        ratio_line = (
            rf"\tfrac{{T_2}}{{T_1}} = {sympy.latex(ratios[0])},\quad "
            rf"\tfrac{{T_3}}{{T_2}} = {sympy.latex(ratios[1])},\quad "
            rf"\tfrac{{T_4}}{{T_3}} = {sympy.latex(ratios[2])}"
        )
        return [
            ratio_line,
            rf"\text{{constant ratio }} r = {sympy.latex(ratios[0])}"
            r" \;\Rightarrow\; \textbf{geometric}",
        ]
    if answer == "quadratic":
        # first differences are not constant, but the second differences are:
        # a constant, non-zero second difference is the quadratic signature.
        d2 = [d[1] - d[0], d[2] - d[1]]
        second_line = (
            rf"\Delta^2: {d[1]} - {_paren(d[0])} = {d2[0]},\quad "
            rf"{d[2]} - {_paren(d[1])} = {d2[1]}"
        )
        return [
            diff_line,
            second_line,
            rf"\text{{constant 2nd difference }} = {d2[0]}"
            r" \;\Rightarrow\; \textbf{quadratic}",
        ]
    # neither: first differences are enough to rule out arithmetic; note the ratio
    # is not constant either (shown only when every term is non-zero).
    lines = [diff_line]
    if all(x != 0 for x in terms[:3]):
        ratios = [sympy.Rational(terms[i + 1], terms[i]) for i in range(3)]
        lines.append(
            rf"\tfrac{{T_2}}{{T_1}} = {sympy.latex(ratios[0])},\quad "
            rf"\tfrac{{T_3}}{{T_2}} = {sympy.latex(ratios[1])}"
        )
    lines.append(
        r"\text{no constant difference or ratio} \;\Rightarrow\; \textbf{neither}"
    )
    return lines


@registers(identify_sequence_type)
def template_identify_sequence_type(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    terms = [params["t1"], params["t2"], params["t3"], params["t4"]]
    reason = _classify_reason(terms, params["answer"])
    reason[-1] = MemoLine(reason[-1], engine=1)
    steps = reason if detail == "full" else [reason[-1]]
    return ProblemCard(
        instruction=(
            "State, giving a reason, whether the following sequence is "
            "arithmetic, geometric, quadratic or neither:"
        ),
        display_math=_seq_display(terms),
        worked_steps=steps,
    )


def _possible_reason(terms: list[int]) -> list[str]:
    """Run each discriminator as a *consistency* test on the three shown terms, then
    conclude with the set of types that survive. Each line shows the actual check a
    student would perform (differences / ratios / second difference)."""
    d = [terms[i + 1] - terms[i] for i in range(2)]
    lines: list[str] = []

    arith = is_arithmetic(terms)
    arith_verdict = "constant" if arith else "not constant"
    arith_tail = "could be arithmetic" if arith else "not arithmetic"
    lines.append(
        rf"\Delta:\ {d[0]},\ {d[1]}\ (\text{{{arith_verdict}}})"
        rf" \;\Rightarrow\; \text{{{arith_tail}}}"
    )

    if all(x != 0 for x in terms):
        ratios = [sympy.Rational(terms[i + 1], terms[i]) for i in range(2)]
        geo = is_geometric(terms)
        geo_tail = "could be geometric" if geo else "not geometric"
        lines.append(
            rf"\tfrac{{T_2}}{{T_1}} = {sympy.latex(ratios[0])},\ "
            rf"\tfrac{{T_3}}{{T_2}} = {sympy.latex(ratios[1])}"
            rf" \;\Rightarrow\; \text{{{geo_tail}}}"
        )
    else:
        lines.append(r"\text{a term is } 0 \;\Rightarrow\; \text{not geometric}")

    sd = d[1] - d[0]
    quad_tail = (
        "could be quadratic" if sd != 0 else "second difference 0: not quadratic"
    )
    lines.append(rf"\Delta^2 = {sd} \;\Rightarrow\; \text{{{quad_tail}}}")

    order = ["arithmetic", "geometric", "quadratic"]
    admissible = [t for t in order if t in admissible_types(terms)]
    body = r",\ ".join(rf"\text{{{name}}}" for name in admissible)
    lines.append(rf"\therefore\ \{{\,{body}\,\}}")
    return lines


@registers(possible_sequence_types)
def template_possible_sequence_types(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    terms = [params["t1"], params["t2"], params["t3"]]
    reason = _possible_reason(terms)
    reason[-1] = MemoLine(reason[-1], engine=2)
    steps = reason if detail == "full" else [reason[-1]]
    return ProblemCard(
        instruction=(
            "These are the first three terms of a sequence. State which of "
            "arithmetic, geometric or quadratic the sequence could be — "
            "list every type it is still consistent with:"
        ),
        display_math=_seq_display(terms),
        worked_steps=steps,
    )


# ── sequences & series: series-sum templates ────────────────────────────────────


@registers(arithmetic_series_sum)
def template_arith_series_sum(
    params: dict,
    detail: str = "full",
    display: str = "terms",
    *,
    conv: Conventions = NSC,
) -> ProblemCard:
    """``display="stated"`` names the first term and the common difference in
    words instead of printing the first three terms, as some papers do; reading
    a and d off the terms is then no longer part of the item."""
    if display not in ("terms", "stated"):
        raise ValueError(f"arith_series_sum has no display {display!r}")
    m = series_fam.arith_sum_model(params)
    a, n, (t1, t2, t3) = m.givens["a"], m.givens["k"], m.givens["terms"]
    d, ans = m.ask("sum").result("d"), m.ask("sum").result("S_k")
    if detail == "full":
        steps = [
            rf"a = {a}, \quad d = {d}, \quad n = {n}",
            r"S_n = \frac{n}{2}\left[\,2a + (n-1)d\,\right]",
            rf"S_{{{n}}} = \frac{{{n}}}{{2}}\left[\,2({a}) + ({n}-1)({d})\,\right]",
            MemoLine(rf"S_{{{n}}} = {ans}", engine=3),
        ]
    else:
        steps = [
            r"S_n = \frac{n}{2}\left[\,2a + (n-1)d\,\right]",
            MemoLine(rf"S_{{{n}}} = {ans}", engine=3),
        ]
    if display == "stated":
        return ProblemCard(
            instruction=(
                rf"An arithmetic series has first term ${a}$ and common difference "
                rf"${d}$. Calculate the sum of the first ${n}$ terms."
            ),
            display_math="",
            worked_steps=steps,
        )
    return ProblemCard(
        instruction=(
            rf"Calculate the sum of the first ${n}$ terms of the arithmetic series:"
        ),
        display_math=_series_display([t1, t2, t3]),
        worked_steps=steps,
    )


@registers(geometric_series_finite)
def template_geo_series_finite(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = series_fam.geo_finite_model(params)
    a, n, (t1, t2, t3) = m.givens["a"], m.givens["k"], m.givens["terms"]
    r, ans = m.ask("sum").result("r"), m.ask("sum").result("S_k")
    # both are rational on a shrinking series (see _gen_geo_series_finite)
    r_l, ans_l = sympy.latex(sympy.sympify(r)), sympy.latex(sympy.sympify(ans))
    if detail == "full":
        steps = [
            rf"a = {a}, \quad r = {r_l}, \quad n = {n}",
            r"S_n = \frac{a\left(r^{\,n} - 1\right)}{r - 1}",
            rf"S_{{{n}}} = \frac{{({a})\left(\left({r_l}\right)^{{{n}}} - 1\right)}}"
            rf"{{{r_l} - 1}}",
            MemoLine(rf"S_{{{n}}} = {ans_l}", engine=3),
        ]
    else:
        steps = [
            r"S_n = \frac{a\left(r^{\,n} - 1\right)}{r - 1}",
            MemoLine(rf"S_{{{n}}} = {ans_l}", engine=3),
        ]
    return ProblemCard(
        instruction=(
            rf"Calculate the sum of the first ${n}$ terms of the geometric series:"
        ),
        display_math=_series_display([t1, t2, t3]),
        worked_steps=steps,
    )


@registers(geometric_series_infinite)
def template_geo_series_infinite(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = series_fam.geo_infinite_model(params)
    a, (t1, t2, t3), ask = m.givens["a"], m.givens["terms"], m.ask("sum_to_infinity")
    r, ans = ask.result("r"), ask.result("S_inf")
    r_l, ans_l, abs_r_l = sympy.latex(r), sympy.latex(ans), sympy.latex(abs(r))
    if detail == "full":
        steps = [
            rf"a = {a}, \quad r = {r_l}",
            rf"|r| = {abs_r_l} < 1 \;\Rightarrow\; S_\infty \text{{ exists}}",
            r"S_\infty = \frac{a}{1 - r}",
            rf"S_\infty = \frac{{{a}}}{{1 - \left({r_l}\right)}}",
            MemoLine(rf"S_\infty = {ans_l}", engine=3),
        ]
    else:
        steps = [
            r"S_\infty = \frac{a}{1 - r}",
            MemoLine(
                rf"S_\infty = \frac{{{a}}}{{1 - \left({r_l}\right)}} = {ans_l}",
                engine=3,
            ),
        ]
    return ProblemCard(
        instruction=r"Calculate $S_\infty$ of the convergent geometric series:",
        display_math=_series_display([t1, t2, t3]),
        worked_steps=steps,
    )


# ── sequences & series: expansion batch ─────────────────────────────────────────


@registers(arith_from_two_terms)
def template_arith_from_two_terms(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = arith_seq.from_two_terms_model(params)
    p, q, tp, tq = (m.givens[k] for k in ("p", "q", "t_p", "t_q"))
    d, a = m.ask("a_and_d").result("d"), m.ask("a_and_d").result("a")
    if detail == "full":
        back = _paren(d) if p == 2 else f"{_coef(p - 1)}({d})"
        steps = [
            rf"T_{{{p}}} = a + {_coef(p - 1)}d = {tp}",
            rf"T_{{{q}}} = a + {_coef(q - 1)}d = {tq}",
            MemoLine(
                rf"({q} - {p})d = {tq} - {_paren(tp)} \;\Rightarrow\; d = {d}",
                engine=2,
            ),
            MemoLine(rf"a = {tp} - {back} = {a}", engine=2),
        ]
    else:
        steps = [
            MemoLine.of(
                Ticked(rf"d = {d}", engine=2),
                r", \quad ",
                Ticked(rf"a = {a}", engine=2),
            )
        ]
    return ProblemCard(
        instruction=(
            rf"In an arithmetic sequence $T_{{{p}}} = {tp}$ and $T_{{{q}}} = {tq}$. "
            r"Determine $a$ and $d$."
        ),
        display_math=rf"T_{{{p}}} = {tp}, \quad T_{{{q}}} = {tq}",
        worked_steps=steps,
    )


@registers(geo_from_two_terms)
def template_geo_from_two_terms(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = geo_seq.from_two_terms_model(params)
    p, q, tp, tq = (m.givens[k] for k in ("p", "q", "t_p", "t_q"))
    ask = m.ask("a_and_r")
    a, r, ratio = ask.result("a"), ask.result("r"), ask.result("power")
    gap = q - p
    if detail == "full":
        # r^1 is written r, and T_1 is a itself: no power of 1 or 0 is printed
        root = rf"r = {r}"
        if gap > 1:
            root = rf"r^{{{gap}}} = {sympy.latex(ratio)} \;\Rightarrow\; {root}"
        first = rf"T_{{{p}}}"
        if p > 1:
            power = "r" if p == 2 else rf"r^{{{p - 1}}}"
            first = rf"\frac{{{first}}}{{{power}}}"
        steps = [
            rf"\frac{{T_{{{q}}}}}{{T_{{{p}}}}} = r^{{{q}-{p}}} "
            rf"= \frac{{{tq}}}{{{tp}}} = {sympy.latex(ratio)}",
            MemoLine(root, engine=2),
            MemoLine(rf"a = {first} = {a}", engine=2),
        ]
    else:
        steps = [
            MemoLine.of(
                Ticked(rf"r = {r}", engine=2),
                r", \quad ",
                Ticked(rf"a = {a}", engine=2),
            )
        ]
    return ProblemCard(
        instruction=(
            rf"In a geometric sequence $T_{{{p}}} = {tp}$ and $T_{{{q}}} = {tq}$. "
            r"Determine $a$ and $r$."
        ),
        display_math=rf"T_{{{p}}} = {tp}, \quad T_{{{q}}} = {tq}",
        worked_steps=steps,
    )


@registers(geo_find_missing)
def template_geo_find_missing(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = geo_seq.find_missing_model(params)
    tb, ta, ans = m.givens["before"], m.givens["after"], m.ask("missing").result("x")
    if detail == "full":
        steps = [
            r"x^2 = T_{k-1} \cdot T_{k+1} \quad (\text{geometric mean})",
            rf"x^2 = ({tb})({ta}) = {tb * ta}",
            MemoLine(rf"x = \sqrt{{{tb * ta}}} = {ans}", engine=2),
        ]
    else:
        steps = [MemoLine(rf"x = \sqrt{{({tb})({ta})}} = {ans}", engine=2)]
    return ProblemCard(
        instruction=(
            "Determine the positive value of $x$ for which the following are three "
            "consecutive terms of a geometric sequence:"
        ),
        display_math=rf"{tb};\ x;\ {ta}",
        worked_steps=steps,
    )


@registers(geo_find_n)
def template_geo_find_n(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = geo_seq.find_n_model(params)
    a, target, (t1, t2, t3) = m.givens["a"], m.givens["value"], m.givens["terms"]
    ask = m.ask("which_term")
    r, ans = ask.result("r"), ask.result("n_value")
    # r and the target are rational on a shrinking sequence, so the ratio
    # target/a is a Rational division — floor division silently gave 0 there
    r_l, target_l = sympy.latex(sympy.sympify(r)), sympy.latex(sympy.sympify(target))
    quotient = sympy.latex(ask.result("power"))
    if detail == "full":
        steps = [
            rf"a = {a}, \quad r = {r_l}",
            rf"T_n = ({a})\left({r_l}\right)^{{\,n-1}} = {target_l}",
            MemoLine(
                rf"\left({r_l}\right)^{{\,n-1}} = {quotient}"
                rf" \;\Rightarrow\; n = {ans}",
                engine=3,
            ),
        ]
    else:
        steps = [
            MemoLine(
                rf"({a})\left({r_l}\right)^{{\,n-1}} = {target_l}"
                rf" \;\Rightarrow\; n = {ans}",
                engine=3,
            )
        ]
    return ProblemCard(
        instruction=(
            rf"Which term of the geometric sequence is equal to ${target_l}$?"
        ),
        display_math=_seq_display([t1, t2, t3]),
        worked_steps=steps,
    )


@registers(geo_next_terms)
def template_geo_next_terms(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = geo_seq.next_terms_model(params)
    shown, last, ask = list(m.givens["terms"]), m.givens["last"], m.ask("next_two")
    r, n1, n2 = ask.result("r"), ask.result("next_1"), ask.result("next_2")
    if detail == "full":
        steps = [
            rf"r = \frac{{{shown[1]}}}{{{shown[0]}}} = {r}",
            MemoLine(rf"T_{{next}} = ({last})({r}) = {n1}", engine=1),
            MemoLine(rf"({n1})({r}) = {n2}", engine=1),
        ]
    else:
        steps = [
            MemoLine.of(
                rf"r = {r}; \quad ",
                Ticked(str(n1), engine=1),
                r",\ ",
                Ticked(str(n2), engine=1),
            )
        ]
    return ProblemCard(
        instruction="Write down the next two terms of the geometric sequence:",
        display_math=_seq_display(shown),
        worked_steps=steps,
    )


@registers(arith_series_find_n)
def template_arith_series_find_n(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = series_fam.find_n_model(params)
    a, sn = m.givens["a"], m.givens["total"]
    d, ans = m.ask("terms").result("d"), m.ask("terms").result("n_value")
    if detail == "full":
        n = sympy.Symbol("n")
        doubled = sympy.latex(n * (d * n + 2 * a - d))
        # the roots of dn² + (2a − d)n − 2Sₙ add up to −(2a − d)/d
        other = sympy.latex(sympy.Rational(d - 2 * a, d) - ans)
        steps = [
            rf"a = {a}, \quad d = {d}",
            r"S_n = \frac{n}{2}\left[\,2a + (n-1)d\,\right]",
            rf"{sn} = \frac{{n}}{{2}}\left[\,2({a}) + (n-1)({d})\,\right]",
            rf"{2 * sn} = {doubled}",
            *_quadratic_in_n(d, 2 * a - d, -2 * sn),
            rf"n = {ans} \quad\text{{or}}\quad n = {other}\ (\text{{reject}},\ n>0)",
            MemoLine(rf"n = {ans}", engine=4),
        ]
    else:
        steps = [
            MemoLine(
                rf"\tfrac{{n}}{{2}}[2({a}) + (n-1)({d})] = {sn} \Rightarrow n = {ans}",
                engine=4,
            )
        ]
    return ProblemCard(
        instruction=(
            rf"The sum of the first $n$ terms of an arithmetic series is ${sn}$. "
            r"Determine the value of $n$."
        ),
        display_math=_series_display([a, a + d, a + 2 * d]),
        worked_steps=steps,
    )


@registers(arith_series_sigma)
def template_arith_series_sigma(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = series_fam.sigma_model(params)
    p, q, n = m.givens["p"], m.givens["q"], m.givens["k"]
    ans = m.ask("sigma").result("value")
    times = "" if p == 1 else str(p)  # k, not 1k
    term = rf"{times}k {'+' if q >= 0 else '-'} {abs(q)}" if q else rf"{times}k"
    top = rf"\sum_{{k=1}}^{{{n}}}"
    sigma = rf"{top}\left({term}\right)"
    split, value = rf"{times}{top} k", rf"\frac{{{n}({n}+1)}}{{2}}"
    if p != 1:
        value = rf"{p}\cdot{value}"
    if q:
        split += rf" + {top} {q if q > 0 else f'({q})'}"
        value += rf" + ({q})({n})"
    if detail == "full":
        steps = [
            # Σk alone has nothing to split
            *(
                [rf"{sigma} = {split}", rf"= {value}"]
                if p != 1 or q
                else [rf"{sigma} = {value}"]
            ),
            MemoLine(rf"= {ans}", engine=3),
        ]
    else:
        steps = [MemoLine(rf"{sigma} = {ans}", engine=3)]
    return ProblemCard(
        instruction="Evaluate:",
        display_math=sigma,
        worked_steps=steps,
    )


# ── sequences & series: the quadratic pattern with x in its terms (compound) ────


def _lin(p: int, q: int) -> str:
    """``px + q`` as a pattern prints it, x first: ``2x + 5``, ``-x - 3``, ``4``."""
    if p == 0:
        return str(q)
    head = {1: "x", -1: "-x"}.get(p, f"{p}x")
    if q == 0:
        return head
    return f"{head} {'+' if q > 0 else '-'} {abs(q)}"


def _root_tex(r: sympy.Expr, below: int, conv: Conventions) -> str:
    """A critical value to two places, or more if two would round it up to the
    whole number ``below`` it must stay under; exact when it is whole."""
    if r.is_integer:
        return str(r)
    for dp in range(2, 7):
        v = _half_up(float(r), dp)
        if v < below:
            return conv.num_tex(f"{v:.{dp}f}")
    raise ValueError(f"{r} rounds up to {below} at every precision tried")


@registers(quad_pattern_in_x)
def template_quad_pattern_in_x(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P1 quadratic pattern with x in its
    terms: x, the general term, then a sum of first differences against a target
    (see ``content/problems/quad_pattern_in_x.py``)."""
    p = params
    shown = [_lin(pi, qi) for pi, qi in zip(p["ps"], p["qs"], strict=True)]
    return ProblemCard(
        instruction="The first four terms of a quadratic pattern are:",
        # thin spaces after the semicolons: word spaces overran an A5 print column
        display_math=r";\, ".join(shown) + r";\, \dots",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(QUAD_X_PARTS, conv), quad_pattern_in_x, p, detail
        ),
    )


def _quad_x_value(p: dict, conv: Conventions) -> PartText:
    ps, qs = p["ps"], p["qs"]
    d = [(ps[i + 1] - ps[i], qs[i + 1] - qs[i]) for i in range(3)]
    s = [(d[i + 1][0] - d[i][0], d[i + 1][1] - d[i][1]) for i in range(2)]
    coef, rhs = s[0][0] - s[1][0], s[1][1] - s[0][1]
    return PartText(
        "Determine the value of $x$.",
        [
            MemoLine(
                r"\text{First differences: } "
                + r";\ ".join(f"{{{_lin(*di)}}}" for di in d),
                hand=1,
            ),
            MemoLine(
                rf"\text{{Second differences: }} {{{_lin(*s[0])}}};\ {_lin(*s[1])}",
                hand=1,
            ),
            MemoLine(rf"{_lin(*s[0])} = {_lin(*s[1])}", hand=1),
            rf"{_lin(coef, 0)} = {rhs}",
            MemoLine(
                rf"x = {quad_pattern_in_x_model(p).ask('x').result('x')}", engine=1
            ),
        ],
    )


def _quad_x_general(p: dict, conv: Conventions) -> PartText:
    ask = quad_pattern_in_x_model(p).ask("general")
    a, b, c = ask.result("a"), ask.result("b"), ask.result("c")
    t = list(ask.result("values"))
    d = [t[i + 1] - t[i] for i in range(3)]
    return PartText(
        "Hence, determine the general term $T_n$ of the pattern.",
        [
            rf"x = {ask.result('x')}:\quad " + r";\ ".join(str(v) for v in t),
            rf"\Delta:\ {d[0]};\ {d[1]};\ {d[2]}\qquad \Delta^2:\ {2 * a}",
            rf"2a = {2 * a} \;\Rightarrow\; a = {a}",
            rf"3a + b = {d[0]} \;\Rightarrow\; b = {b}",
            rf"a + b + c = {t[0]} \;\Rightarrow\; c = {c}",
            MemoLine(rf"T_n = {sympy.latex(ask.result('general_term'))}", engine=3),
        ],
    )


def _quad_x_general_show(p: dict, conv: Conventions) -> PartText:
    """ "general" with its result printed, and x too, so a wrong x isn't carried on:
    the three equations earn the marks, by hand."""
    ask = quad_pattern_in_x_model(p).ask("general")
    a, b, c, x = (ask.result(k) for k in ("a", "b", "c", "x"))
    t = list(ask.result("values"))
    d = [t[i + 1] - t[i] for i in range(3)]
    general = sympy.latex(ask.result("general_term"))
    return PartText(
        rf"Given that $x = {x}$, show that $T_n = {general}$.",
        [
            rf"x = {x}:\quad " + r";\ ".join(str(v) for v in t),
            rf"\Delta:\ {d[0]};\ {d[1]};\ {d[2]}\qquad \Delta^2:\ {2 * a}",
            MemoLine(rf"2a = {2 * a} \;\Rightarrow\; a = {a}", hand=1),
            MemoLine(rf"3a + b = {d[0]} \;\Rightarrow\; b = {b}", hand=1),
            MemoLine(rf"a + b + c = {t[0]} \;\Rightarrow\; c = {c}", hand=1),
            rf"T_n = {general}",
        ],
    )


def _quad_x_sum(p: dict, conv: Conventions) -> PartText:
    m = quad_pattern_in_x_model(p)
    ask = m.ask("n_sum")
    a, d1, k, n_ans = (
        ask.result("a"),
        ask.result("f1"),
        m.givens["target"],
        ask.result("n_answer"),
    )
    n = sympy.Symbol("n")
    s_n = ask.result("sum_formula")
    sign = 1 if a > 0 else -1
    standard = sympy.expand(sign * (s_n - k))
    lo, hi = sorted(sympy.solve(standard, n), key=float)
    word, rel = ("greater", ">") if a > 0 else ("less", "<")
    lo_l, hi_l = _root_tex(lo, n_ans, conv), _root_tex(hi, n_ans, conv)
    return PartText(
        f"Determine the smallest value of $n$ for which the sum of the first $n$ "
        f"first differences of the pattern is {word} than ${k}$.",
        [
            rf"\text{{First differences: }} {{{d1}}};\ {d1 + 2 * a};\ {d1 + 4 * a};\ "
            rf"\dots\quad d = {2 * a}",
            MemoLine(
                rf"S_n = \frac{{n}}{{2}}\left[\,2({d1}) + (n-1)({2 * a})\,\right] "
                rf"= {sympy.latex(s_n)}",
                hand=1,
            ),
            rf"{sympy.latex(s_n)} {rel} {k}",
            MemoLine(rf"{sympy.latex(standard)} > 0", hand=1),
            rf"n < {lo_l} \ \text{{or}}\ n > {hi_l}",
            # the memo's two marks here: the selection (n > 0) by hand, the n graded
            MemoLine.of(
                Ticked(rf"n > {hi_l}\ \ (n > 0)", hand=1),
                rf" \;\Rightarrow\; n = {n_ans}",
                engine=1,
            ),
        ],
    )


QUAD_X_PARTS = (
    PartSpec("x", _quad_x_value, default_marks=4),
    PartSpec("general", _quad_x_general, default_marks=3),
    PartSpec("n_sum", _quad_x_sum, default_marks=4),
    PartSpec("general_show", _quad_x_general_show, default_marks=3, paper_only=True),
)


# ── sequences & series: a geometric series from words, two clocks (compound) ────


def _exact_or_dp2(q: sympy.Rational, conv: Conventions) -> tuple[str, str]:
    """A rational as a memo prints it, and the value to compare against: a short
    decimal when it ends within six places, else the fraction and its value to
    two places."""
    if (q * 10**6).is_integer:
        return conv.dec(float(q)), conv.dec(float(q))
    value = conv.dp2tex(_half_up(q))
    return rf"{sympy.latex(q)} \approx {value}", value


@registers(slow_clock_series)
def template_slow_clock_series(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P1 geometric series from words: the
    time a slowing clock shows, then whether it ever shows a later time (see
    ``content/problems/slow_clock_series.py``)."""
    p = params
    b = p["b"]
    return ProblemCard(
        instruction=(
            f"Two clocks, A and B, both show {p['start']}. Clock A keeps correct "
            f"time. During the first {b} minutes, the minute hand of clock B moves "
            f"only {FRACTIONS[p['f']]} as far as that of clock A. During each "
            f"{b} minutes after that, it moves {FRACTIONS[p['r']]} as far as it "
            f"did during the {b} minutes before."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(SLOW_CLOCK_PARTS, conv), slow_clock_series, p, detail
        ),
    )


def _clock_time(p: dict, conv: Conventions) -> PartText:
    m = slow_clock_series_model(p)
    ask = m.ask("time")
    b, f = m.givens["b"], m.givens["f"]
    d, n, a, r = (ask.result(k) for k in ("duration", "n", "a", "r"))
    a_l, r_l = conv.dec(float(a)), sympy.latex(r)
    s_n = conv.dp2tex(_half_up(ask.result("s_n")))
    return PartText(
        f"Determine the time clock B shows when clock A shows {p['end']}. Give "
        "the time to the nearest minute.",
        [
            MemoLine(
                rf"n = \frac{{{d}}}{{{b}}} = {n} \ \text{{intervals of {b} minutes}}",
                engine=1,
            ),
            MemoLine.of(  # a tick each for a and r
                Ticked(rf"a = {sympy.latex(f)} \times {b} = {a_l}", engine=1),
                Ticked(rf", \quad r = {r_l}", engine=1),
            ),
            r"S_n = \frac{a\left(1 - r^{\,n}\right)}{1 - r}",
            MemoLine(
                rf"S_{{{n}}} = \frac{{{a_l}\left(1 - "
                rf"\left({r_l}\right)^{{{n}}}\right)}}"
                rf"{{1 - {r_l}}} = {s_n} \ \text{{minutes}}",
                engine=1,
            ),
            MemoLine(
                rf"\text{{{p['start']} + {_num_text(s_n, conv)} minutes}} \approx "
                rf"\text{{{ask.result('time')}}}",
                engine=1,
            ),
        ],
    )


def _num_text(tex: str, conv: Conventions) -> str:
    """A ``conv.num_tex`` number for use inside ``\\text{}``: its math decimal
    mark (NSC's braced comma) swapped for the prose one."""
    return tex.replace(conv.decimal_tex, conv.decimal_text)


def _clock_ever(p: dict, conv: Conventions) -> PartText:
    m = slow_clock_series_model(p)
    ask = m.ask("ever")
    a_l, r_l = conv.dec(float(ask.result("a"))), sympy.latex(ask.result("r"))
    k, target = ask.result("target_minutes"), m.givens["target"]
    inf_l, inf_v = _exact_or_dp2(ask.result("s_inf"), conv)
    if ask.result("ever") == "yes":
        verdict = [
            rf"{k} < {inf_v}",
            MemoLine(
                rf"\text{{Yes: the sums pass {k} minutes, so clock B shows {target}}}",
                engine=1,
            ),
        ]
    else:
        verdict = [
            rf"{k} > {inf_v}",
            MemoLine(rf"\text{{No: clock B never shows {target}}}", engine=1),
        ]
    return PartText(
        f"If both clocks keep running in this way, will clock B ever show "
        f"{target}? Support your answer with a calculation.",
        [
            MemoLine(
                rf"S_\infty = \frac{{a}}{{1 - r}} = "
                rf"\frac{{{a_l}}}{{1 - {r_l}}} = {inf_l}"
                r" \ \text{minutes}",
                engine=1,
            ),
            r"S_n < S_\infty \ \text{for every } n",
            rf"\text{{{target} is {k} minutes after {p['start']}}}",
            *verdict,
        ],
    )


SLOW_CLOCK_PARTS = (
    PartSpec("time", _clock_time, default_marks=5),
    PartSpec("ever", _clock_ever, default_marks=2),
)


# ── sequences & series: the arithmetic question, one series (compound) ─────────


_N = sympy.Symbol("n")


def _lin_n(p: int, q: int) -> str:
    """``pn + q`` in LaTeX, n first: ``4n + 2``, ``-2n - 3``, ``8n``."""
    head = sympy.latex(p * _N)
    if q == 0:
        return head
    return f"{head} {'+' if q > 0 else '-'} {abs(q)}"


def _s_at(s: sympy.Expr, k: int) -> str:
    """Sₙ = c₂n² + c₁n with k put in, unevaluated: ``2(150)^2 + 4(150)``."""
    c2, c1 = int(s.coeff(_N, 2)), int(s.coeff(_N, 1))
    lead = {1: "", -1: "-"}.get(c2, str(c2))
    tail = "" if abs(c1) == 1 else str(abs(c1))
    return rf"{lead}({k})^2 {'+' if c1 > 0 else '-'} {tail}({k})"


def _arith_sigma_tex(p: dict) -> str:
    general = _lin_n(p["d"], p["a"] - p["d"])
    return rf"\sum_{{n={p['m']}}}^{{{p['n_term']}}}\left({general}\right)"


@registers(arith_series_term_sum_sigma)
def template_arith_series_term_sum_sigma(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for one arithmetic series: which term takes a
    value, Sₙ in terms of n, then a Σ from part-way (see
    ``content/problems/arith_series_term_sum_sigma.py``)."""
    p = params
    return ProblemCard(
        instruction=rf"Given the arithmetic series ${_series_display(p['terms'])}$",
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            ARITH_SERIES_PARTS, arith_series_term_sum_sigma, p, detail
        ),
    )


def _as_term(p: dict) -> PartText:
    m = arith_series_term_sum_sigma_model(p)
    ask = m.ask("term")
    a, v, d, n = m.givens["a"], m.givens["value"], ask.result("d"), ask.result("n_term")
    return PartText(
        f"Which term of the series is equal to ${v}$?",
        [
            MemoLine(rf"T_n = {a} + (n - 1)({d}) = {v}", hand=1),
            rf"{_lin_n(d, a - d)} = {v}",
            MemoLine(rf"n = {n}", engine=1),
        ],
    )


def _as_sum(p: dict) -> PartText:
    m = arith_series_term_sum_sigma_model(p)
    ask = m.ask("sum_formula")
    a, d = m.givens["a"], ask.result("d")
    return PartText(
        r"Determine $S_n$, the sum of the first $n$ terms, in terms of $n$. Simplify "
        "fully.",
        [
            MemoLine(
                rf"S_n = \frac{{n}}{{2}}\left[2({a}) + (n - 1)({d})\right]", hand=1
            ),
            rf"S_n = \frac{{n}}{{2}}\left[{_lin_n(d, 2 * a - d)}\right]",
            MemoLine(rf"S_n = {sympy.latex(ask.result('sum_expr'))}", engine=1),
        ],
    )


def _as_sum_show(p: dict) -> PartText:
    """ "sum_formula" with S_n printed: the substitution and the simplifying earn the
    marks, by hand."""
    m = arith_series_term_sum_sigma_model(p)
    ask = m.ask("sum_formula")
    a, d = m.givens["a"], ask.result("d")
    total = sympy.latex(ask.result("sum_expr"))
    return PartText(
        rf"Show that $S_n = {total}$.",
        [
            MemoLine(
                rf"S_n = \frac{{n}}{{2}}\left[2({a}) + (n - 1)({d})\right]", hand=1
            ),
            MemoLine(
                rf"S_n = \frac{{n}}{{2}}\left[{_lin_n(d, 2 * a - d)}\right]", hand=1
            ),
            rf"S_n = {total}",
        ],
    )


def _as_sigma(p: dict) -> PartText:
    m = arith_series_term_sum_sigma_model(p)
    ask = m.ask("sigma")
    big_n, below = m.givens["N"], m.givens["m"] - 1
    s = ask.result("sum_expr")
    return PartText(
        "Calculate the value of:",
        [
            MemoLine(rf"S_{{{big_n}}} - S_{{{below}}}", hand=1),
            rf"= \left[{_s_at(s, big_n)}\right] - \left[{_s_at(s, below)}\right]",
            MemoLine(rf"= {ask.result('sigma')}", engine=1),
        ],
        display_math=_arith_sigma_tex(p),
    )


ARITH_SERIES_PARTS = (
    PartSpec("term", _as_term, default_marks=2),
    PartSpec("sum_formula", _as_sum, default_marks=2),
    PartSpec("sigma", _as_sigma, default_marks=2),
    PartSpec("sum_formula_show", _as_sum_show, default_marks=2, paper_only=True),
)


# ── type-unlabelled variants ──

register(arith_nth_unlabeled, partial(template_arith_nth_term_formula, labeled=False))
register(geo_nth_unlabeled, partial(template_geo_nth_term_formula, labeled=False))
register(arith_find_term_unlabeled, partial(template_arith_find_term, labeled=False))
register(geo_find_term_unlabeled, partial(template_geo_find_term, labeled=False))
register(quad_nth_unlabeled, partial(template_quad_nth_term_formula, labeled=False))


@registers(arithmetic_series)
def template_arithmetic_series(
    params: dict,
    detail: str = "full",
    display: str = "terms",
    *,
    conv: Conventions = NSC,
) -> ProblemCard:
    """Compound (shared-stem) card for one arithmetic series (see
    ``content/problems/arithmetic_series.py``). ``display="terms"`` prints its
    first three terms; ``"stated"`` names a, d and the number of terms in words, so
    reading them off the terms is no longer part of the item."""
    if display not in ("terms", "stated"):
        raise ValueError(f"arithmetic_series has no display {display!r}")
    m = arithmetic_series_model(params)
    g = m.givens
    values = {**g, **m.results(), "display": display}
    if display == "stated":
        stem = (
            rf"An arithmetic series has first term ${g['a']}$, common difference "
            rf"${values['d']}$ and ${g['k']}$ terms."
        )
    else:
        stem = rf"Given the arithmetic series ${_series_display(list(g['terms']))}$"
    return ProblemCard(
        instruction=stem,
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            ARITHMETIC_SERIES_PARTS, arithmetic_series, values, detail
        ),
    )


def _as_d_line(v: dict) -> str:
    """Where d comes from: the gap between the printed terms, or the stem."""
    if v["display"] == "stated":
        return rf"a = {v['a']},\quad d = {v['d']}"
    t1, t2 = v["terms"][:2]
    return rf"d = {_paren(t2)} - {_paren(t1)} = {v['d']}"


def _paren(x: int) -> str:
    return f"({x})" if x < 0 else str(x)


def _sum_line(a: int, d: int, k: int) -> str:
    return rf"S_{{{k}}} = \frac{{{k}}}{{2}}\left[2({a}) + ({k} - 1)({d})\right]"


def _arithmetic_series_term(v: dict) -> PartText:
    a, d, k = v["a"], v["d"], v["k"]
    return PartText(
        f"Determine $T_{{{k}}}$.",
        [
            MemoLine(_as_d_line(v), engine=1),
            MemoLine(rf"T_{{{k}}} = {a} + ({k} - 1)({d})", hand=1),
            MemoLine(rf"T_{{{k}}} = {v['T_k']}", engine=1),
        ],
    )


def _arithmetic_series_sum(v: dict) -> PartText:
    a, d, k = v["a"], v["d"], v["k"]
    ask = (
        "Calculate the sum of the series."
        if v["display"] == "stated"
        else f"Calculate $S_{{{k}}}$."
    )
    return PartText(
        ask,
        [
            MemoLine(_sum_line(a, d, k), hand=1),
            MemoLine(rf"S_{{{k}}} = {v['S_k']}", engine=1),
        ],
    )


def _arithmetic_series_which_term(v: dict) -> PartText:
    a, d, value = v["a"], v["d"], v["value"]
    return PartText(
        f"Determine the value of $n$ for which $T_n = {value}$.",
        [
            MemoLine(rf"T_n = {a} + (n - 1)({d}) = {value}", hand=1),
            MemoLine(rf"{_lin_n(d, a - d)} = {value}", engine=1),
            MemoLine(rf"n = {v['n_value']}", engine=1),
        ],
    )


def _arithmetic_series_added_sigma(v: dict) -> PartText:
    a, d, k, big_n, s_n = v["a"], v["d"], v["k"], v["N"], v["S_N"]
    general = _lin_n(d, a - d)
    return PartText(
        f"The series is extended to ${big_n}$ terms, and the sum of all ${big_n}$ "
        f"terms is ${s_n}$. Write down, in sigma notation, an equation for the sum "
        "of the terms that were added.",
        [
            MemoLine(rf"T_n = {a} + (n - 1)({d}) = {general}", hand=1),
            rf"{_sum_line(a, d, k)} = {v['S_k']}",
            MemoLine(
                rf"S_{{{big_n}}} - S_{{{k}}} = "
                rf"{s_n} - {_paren(v['S_k'])} = {v['added']}",
                engine=1,
            ),
            MemoLine(
                rf"\sum_{{n={k + 1}}}^{{{big_n}}}\left({general}\right) = {v['added']}",
                hand=2,
            ),
        ],
    )


ARITHMETIC_SERIES_PARTS = (
    PartSpec("term", _arithmetic_series_term, default_marks=3),
    PartSpec("sum", _arithmetic_series_sum, default_marks=2),
    PartSpec("which_term", _arithmetic_series_which_term, default_marks=3),
    PartSpec("added_sigma", _arithmetic_series_added_sigma, default_marks=4),
)


@registers(quad_pattern_from_differences)
def template_quad_pattern_from_differences(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a quadratic pattern printed only through
    its first differences (``content/problems/quad_pattern_from_differences.py``)."""
    m = quad_pattern_from_differences_model(params)
    g = m.givens
    values = {**g, **m.results()}
    shown = r";\ ".join(str(f) for f in g["firsts"])
    return ProblemCard(
        instruction=rf"A quadratic pattern has first differences ${shown};\ \dots$",
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            QUAD_PATTERN_FROM_DIFFERENCES_PARTS,
            quad_pattern_from_differences,
            values,
            detail,
        ),
    )


def _lx(x) -> str:
    """An exact value in LaTeX, bracketed when negative (for substitution)."""
    s = sympy.latex(sympy.sympify(x))
    return f"\\left({s}\\right)" if x < 0 else s


def _quad_pattern_from_differences_previous(v: dict) -> PartText:
    f1, s, k = v["f1"], v["s"], v["K"]
    t1, t2 = v["firsts"][:2]
    return PartText(
        f"Given that $T_{{{k}}} = {v['T_K']}$, calculate $T_{{{k - 1}}}$.",
        [
            rf"\text{{second difference}} = {_paren(t2)} - {_paren(t1)} = {s}",
            MemoLine(
                rf"T_{{{k}}} - T_{{{k - 1}}} = {f1} + ({k - 1} - 1)({s})"
                rf" = {v['f_into']}",
                engine=1,
            ),
            # the memo's method and answer marks on this line
            MemoLine.of(
                Ticked(rf"T_{{{k - 1}}} = {v['T_K']} - {_lx(v['f_into'])}", hand=1),
                rf" = {v['T_prev']}",
                engine=1,
            ),
        ],
    )


def _quad_pattern_from_differences_general_term(v: dict) -> PartText:
    a, b, c, mm = v["a"], v["b"], v["c"], v["m"]
    lx = sympy.latex
    return PartText(
        f"Given that $T_{{{mm}}} = {v['T_m']}$, determine the general term $T_n$.",
        [
            # a: the memo's two marks, one graded and the second difference by hand
            MemoLine.of(
                Ticked(rf"2a = {v['s']}", hand=1),
                rf" \Rightarrow a = {lx(a)}",
                engine=1,
            ),
            MemoLine(
                rf"3a + b = {v['f1']} \Rightarrow 3\left({lx(a)}\right) + b = {v['f1']}"
                rf" \Rightarrow b = {lx(b)}",
                engine=1,
            ),
            # c: the method by hand; its value is graded within T_n
            MemoLine(
                rf"T_{{{mm}}} = {_lx(a)}({mm})^2 + {_lx(b)}({mm}) + c = {v['T_m']}"
                rf" \Rightarrow c = {lx(c)}",
                hand=1,
            ),
            MemoLine(rf"T_n = {lx(v['general_term'])}", engine=1),
        ],
    )


QUAD_PATTERN_FROM_DIFFERENCES_PARTS = (
    PartSpec("previous", _quad_pattern_from_differences_previous, default_marks=3),
    PartSpec(
        "general_term", _quad_pattern_from_differences_general_term, default_marks=5
    ),
)


@registers(quad_pattern_show)
def template_quad_pattern_show(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for three show-thats on one quadratic pattern
    (``content/problems/quad_pattern_show.py``)."""
    m = quad_pattern_show_model(params)
    g = m.givens
    values = {**g, **m.results()}
    f1, f2 = g["firsts"]
    return ProblemCard(
        instruction=(
            rf"A quadratic pattern has $T_1 = {g['t1']}$, $T_2 - T_1 = {f1}$ and "
            rf"$T_3 - T_2 = {f2}$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            QUAD_PATTERN_SHOW_PARTS, quad_pattern_show, values, detail
        ),
    )


def _quad_pattern_show_show_term(v: dict) -> PartText:
    f1, s, p = v["f1"], v["s"], v["p"]
    f2 = v["firsts"][1]
    diffs = [f1 + j * s for j in range(p - 1)]
    added = " + ".join(_paren(x) for x in [v["t1"], *diffs])
    return PartText(
        f"Show that $T_{{{p}}} = {v['claimed_T_p']}$.",
        [
            MemoLine(
                rf"\text{{second difference}} = {_paren(f2)} - {_paren(f1)} = {s}",
                hand=1,
            ),
            MemoLine(
                r"\text{first differences: } " + r";\ ".join(f"{{{x}}}" for x in diffs),
                engine=1,
            ),
            rf"T_{{{p}}} = {added} = {v['T_p']}",
        ],
    )


def _quad_pattern_show_show_general(v: dict) -> PartText:
    a, b, c = v["a"], v["b"], v["c"]
    lx = sympy.latex
    return PartText(
        f"Show that $T_n = {lx(v['claimed_general'])}$.",
        [
            MemoLine(rf"2a = {v['s']} \Rightarrow a = {lx(a)}", hand=1),
            MemoLine(
                rf"3a + b = {v['f1']} \Rightarrow 3\left({lx(a)}\right) + b = {v['f1']}"
                rf" \Rightarrow b = {lx(b)}",
                hand=1,
            ),
            MemoLine(
                rf"a + b + c = {v['t1']} \Rightarrow {lx(a)} + {_lx(b)} + c = {v['t1']}"
                rf" \Rightarrow c = {lx(c)}",
                hand=1,
            ),
            rf"T_n = {lx(v['general_term'])}",
        ],
    )


def _quad_pattern_show_show_monotone(v: dict) -> PartText:
    rising = v["a"] > 0
    word = "increasing" if rising else "decreasing"
    sign = ">" if rising else "<"
    bound = sympy.latex(v["n_bound"])
    return PartText(
        rf"Show that the pattern is {word} for all $n \in \mathbb{{N}}$.",
        [
            MemoLine(rf"T_n' = {sympy.latex(v['dT'])} {sign} 0", engine=1),
            MemoLine(rf"n > {bound}", engine=1),
            MemoLine(
                rf"\therefore T_n \text{{ is {word} for all }} n \in \mathbb{{N}}"
                rf"\text{{, since every }} n \geq 1 > {bound}",
                hand=1,
            ),
        ],
    )


QUAD_PATTERN_SHOW_PARTS = (
    PartSpec("show_term", _quad_pattern_show_show_term, default_marks=2),
    PartSpec("show_general", _quad_pattern_show_show_general, default_marks=3),
    PartSpec("show_monotone", _quad_pattern_show_show_monotone, default_marks=3),
)


@registers(shrinking_circles)
def template_shrinking_circles(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for circles that halve
    (``content/problems/shrinking_circles.py``)."""
    m = shrinking_circles_model(params)
    values = {**m.givens, **m.results()}
    return ProblemCard(
        instruction=(
            f"Circle 1 has a radius of {m.givens['R']} cm. Circle 2 is drawn inside "
            "it, passing through its centre and touching it internally. Circle 3 is "
            "drawn the same way inside circle 2, and so on."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(SHRINKING_CIRCLES_PARTS, conv), shrinking_circles, values, detail
        ),
    )


_HALF = r"\left(\frac{1}{2}\right)"


def _halved(whole, half) -> str:
    """``\frac{6}{2} = 3``, or just ``\frac{9}{2}`` when halving leaves it as is."""
    frac = rf"\frac{{{whole}}}{{2}}"
    return frac if half != int(half) else f"{frac} = {half}"


def _shrinking_circles_radius(v: dict, conv: Conventions) -> PartText:
    big_r, k = v["R"], v["k"]
    lx = sympy.latex
    return PartText(
        f"What is the radius of circle {k}?",
        [
            rf"r_2 = {_halved(big_r, v['r_2'])}"
            r" \text{ (its diameter is circle 1's radius)}",
            rf"r = {lx(v['ratio'])}",
            MemoLine(
                rf"r_{{{k}}} = {big_r}{_HALF}^{{{k - 1}}} = {lx(v['r_k'])}\text{{ cm}}",
                engine=2,
            ),
        ],
    )


def _shrinking_circles_area_sum(v: dict, conv: Conventions) -> PartText:
    n_circles = v["N"]
    lx = sympy.latex
    third = sympy.pi * (sympy.Rational(v["r_2"]) / 2) ** 2
    a1, q = v["area_1"], v["area_ratio"]
    return PartText(
        f"Find the total area of the first {n_circles} circles.",
        [
            MemoLine(
                rf"\text{{areas: }} {lx(a1)};\ {lx(v['area_2'])};\ "
                rf"{lx(third)};\ \ldots",
                engine=1,
            ),
            MemoLine(
                rf"a = {lx(a1)},\ r = {_HALF}^2 = {lx(q)}"
                r" \text{ (each radius is half the last)}",
                engine=1,
            ),
            MemoLine(
                rf"S_{{{n_circles}}} = \frac{{{lx(a1)}\left(\left({lx(q)}\right)"
                rf"^{{{n_circles}}} - 1\right)}}{{{lx(q)} - 1}}",
                hand=1,
            ),
            MemoLine(
                rf"= {lx(v['S_N'])} \approx "
                rf"{conv.dp2tex(_half_up(float(v['S_N'].evalf(30)), 2))}\text{{ cm}}^2",
                engine=1,
            ),
        ],
    )


def _shrinking_circles_which_circle(v: dict, conv: Conventions) -> PartText:
    lx = sympy.latex
    power, n_c = v["power"], v["circle_n"]
    return PartText(
        f"Which circle's diameter is ${lx(v['D'])}$ cm?",
        [
            MemoLine(
                rf"r = \frac{{1}}{{2}} \times {lx(v['D'])} = {lx(v['r_target'])}",
                engine=1,
            ),
            MemoLine(rf"{v['R']}{_HALF}^{{n - 1}} = {lx(v['r_target'])}", hand=1),
            MemoLine(
                rf"{_HALF}^{{n - 1}} = {lx(power)} = {_HALF}^{{{n_c - 1}}}", engine=1
            ),
            MemoLine(
                rf"n - 1 = {n_c - 1} \Rightarrow n = {n_c}\text{{: circle {n_c}}}",
                engine=1,
            ),
        ],
    )


SHRINKING_CIRCLES_PARTS = (
    PartSpec("radius", _shrinking_circles_radius, default_marks=2),
    PartSpec("area_sum", _shrinking_circles_area_sum, default_marks=4),
    PartSpec("which_circle", _shrinking_circles_which_circle, default_marks=4),
)


@registers(geo_sigma_upper_limit)
def template_geo_sigma_upper_limit(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a geometric series, its general term and a
    Σ of it solved for its upper limit
    (``content/problems/geo_sigma_upper_limit.py``)."""
    m = geo_sigma_upper_limit_model(params)
    values = {**m.givens, **m.results()}
    terms = [m.givens[k] for k in ("t1", "t2", "t3")]
    return ProblemCard(
        instruction="Consider the geometric series",
        display_math=" + ".join(str(t) for t in terms) + r" + \ldots",
        worked_steps=[],
        subparts=compose_parts(
            GEO_SIGMA_UPPER_LIMIT_PARTS, geo_sigma_upper_limit, values, detail
        ),
    )


def _grouped(x: int) -> str:
    """A whole number in groups of three, as a paper prints it: ``98\\,301``."""
    return f"{x:,}".replace(",", r"\,")


def _geo_summand(c, base) -> str:
    """``c(base)^p``, with a coefficient of 1 left out."""
    if c == 1:
        return rf"{base}^{{p}}"
    return rf"{sympy.latex(sympy.Rational(c))}({base})^{{p}}"


def _geo_sigma_upper_limit_general_term(v: dict) -> PartText:
    t1, t2, r = v["t1"], v["t2"], v["ratio"]
    return PartText(
        r"Write $T_n$, the general term of the series.",
        [
            rf"r = \frac{{{t2}}}{{{t1}}} = {r}",
            MemoLine(rf"T_n = {t1}({r})^{{n - 1}}", engine=1),
        ],
    )


def _geo_sigma_upper_limit_sigma_limit(v: dict) -> PartText:
    c, base, total = v["c"], v["base"], v["S"]
    a, r, power, k = v["s_first"], v["s_ratio"], v["power"], v["k"]
    summand = _geo_summand(c, base)
    g = _grouped
    sigma = rf"\displaystyle\sum_{{p=1}}^{{k}} {summand} = {g(total)}"
    return PartText(
        rf"Find $k$ if ${sigma}$.",
        [
            MemoLine(
                rf"{a} + {v['s_second']} + \ldots\ (p = 1, 2, \ldots):\ "
                rf"a = {a},\ r = {r}",
                engine=1,
            ),
            MemoLine(
                rf"S_k = \frac{{{a}\left({r}^{{k}} - 1\right)}}"
                rf"{{{r} - 1}} = {g(total)}",
                hand=1,
            ),
            rf"{r}^{{k}} - 1 = {g(power - 1)}",
            # the power and k, both graded, on the one line that shows them
            MemoLine.of(
                Ticked(rf"{r}^{{k}} = {g(power)}", engine=1),
                rf" = {r}^{{{k}}} \Rightarrow k = {k}",
                engine=1,
            ),
        ],
    )


GEO_SIGMA_UPPER_LIMIT_PARTS = (
    PartSpec("general_term", _geo_sigma_upper_limit_general_term, default_marks=1),
    PartSpec("sigma_limit", _geo_sigma_upper_limit_sigma_limit, default_marks=4),
)


@registers(linked_series_first_term)
def template_linked_series_first_term(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Card for an arithmetic and a geometric sequence with one unknown first term
    (``content/problems/linked_series_first_term.py``)."""
    m = linked_series_first_term_model(params)
    v = {**m.givens, **m.results()}
    lx = sympy.latex
    r, d, big_n, gap = v["r"], v["d"], v["N"], v["gap"]
    if gap > 0:
        relation = f"${gap}$ more than"
    elif gap < 0:
        relation = f"${-gap}$ less than"
    else:
        relation = "equal to"
    s_n, s_inf = v["S_N"], v["S_inf"]
    k = s_inf.coeff(sequences_first)
    c = s_n.subs(sequences_first, 0)
    clear = sympy.denom(k)
    lhs = sympy.expand(clear * s_n)
    rhs = sympy.expand(clear * (s_inf + gap))
    steps = [
        # the sum's two marks: the substitution by hand, the simplified sum graded
        MemoLine.of(
            Ticked(
                rf"S_{{{big_n}}} = \frac{{{big_n}}}{{2}}"
                rf"\left[2a + {big_n - 1}({d})\right]",
                hand=1,
            ),
            rf" = {lx(s_n)}",
            engine=1,
        ),
        MemoLine(
            rf"S_\infty = \frac{{a}}{{1 - \left({lx(r)}\right)}} = {lx(s_inf)}",
            engine=1,
        ),
        MemoLine(
            rf"{lx(s_n)} = {lx(s_inf)} {'+' if gap >= 0 else '-'} {abs(gap)}", hand=1
        ),
    ]
    if clear != 1:
        steps.append(rf"{lx(lhs)} = {lx(rhs)}")
    steps += [
        rf"{lx(sympy.expand(clear * (big_n - k)) * sequences_first)}"
        rf" = {lx(clear * (gap - c))}",
        MemoLine(rf"a = {v['a']}", engine=1),
    ]
    return ProblemCard(
        instruction=(
            "Two sequences start with the same number, $a$. One is geometric, "
            f"with common ratio ${lx(r)}$; the other is arithmetic, with common "
            f"difference ${d}$. The first {big_n} terms of the arithmetic sequence "
            f"add up to {relation} the sum to infinity of the geometric sequence. "
            "Find $a$."
        ),
        display_math="",
        worked_steps=steps,
    )


# ── sequences & series: a geometric series in t, and a Σ with k below (2025 Nov) ─


def _t_plus(u: int) -> str:
    """``t + u`` as a term prints it: ``t + 10``, ``t - 2``, ``t``."""
    if u == 0:
        return "t"
    return f"t {'+' if u > 0 else '-'} {abs(u)}"


def _t_factor(u: int) -> str:
    """``t + u`` bracketed as a factor, bare when it is ``t``."""
    return "t" if u == 0 else f"({_t_plus(u)})"


def _big(v) -> str:
    """A value in LaTeX with its fraction at display size, for a line of its own."""
    return sympy.latex(sympy.sympify(v)).replace(r"\frac", r"\dfrac")


def _bracketed(v) -> str:
    """A value bracketed when it is negative or a fraction, as a substitution
    prints it."""
    s = sympy.latex(sympy.sympify(v))
    return rf"\left({s}\right)" if (v < 0 or not sympy.sympify(v).is_integer) else s


@registers(geo_series_in_t)
def template_geo_series_in_t(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for an infinite geometric series in t: show t,
    a term as a single power, the sum to infinity (see
    ``content/problems/geo_series_in_t.py``)."""
    shown = " + ".join(_t_factor(u) for u in params["u"])
    return ProblemCard(
        instruction="An infinite geometric series is given:",
        display_math=shown + r" + \dots",
        worked_steps=[],
        subparts=compose_parts(GEO_SERIES_IN_T_PARTS, geo_series_in_t, params, detail),
    )


def _geo_series_in_t_t(p: dict) -> PartText:
    t = sympy.Symbol("t")
    u1, u2, u3 = p["u"]
    left = sympy.expand((t + u2) ** 2)
    right = sympy.expand((t + u1) * (t + u3))
    coef, rhs = 2 * u2 - u1 - u3, u1 * u3 - u2 * u2
    return PartText(
        f"Show that $t = {p['t']}$.",
        [
            MemoLine(
                rf"\dfrac{{{_t_plus(u2)}}}{{{_t_plus(u1)}}} = "
                rf"\dfrac{{{_t_plus(u3)}}}{{{_t_plus(u2)}}}",
                hand=1,
            ),
            MemoLine(
                rf"{_t_factor(u2)}^{{2}} = "
                + "".join(
                    sorted((_t_factor(u1), _t_factor(u3)), key=lambda f: f != "t")
                ),
                hand=1,
            ),
            MemoLine(rf"{sympy.latex(left)} = {sympy.latex(right)}", hand=1),
            rf"{sympy.latex(coef * t)} = {rhs}",
            rf"t = {p['t']}",
        ],
    )


def _geo_series_in_t_term(p: dict) -> PartText:
    a, r, n, q, j, m = p["a"], p["r"], p["n"], p["q"], p["j"], p["m"]
    terms = [a * r**i for i in range(3)]
    return PartText(
        f"Calculate $T_{{{n}}}$. Write your answer in the form $b^{{x}}$.",
        [
            MemoLine(
                rf"t = {p['t']}:\quad "
                + r";\ ".join(sympy.latex(v) for v in terms)
                + r";\ \dots",
                hand=1,
            ),
            MemoLine(
                rf"r = \dfrac{{{sympy.latex(terms[1])}}}{{{a}}} = {_big(r)}", engine=1
            ),
            rf"T_{{{n}}} = {a}{_bracketed(r)}^{{{n - 1}}}",
            rf"= {q}^{{{j}}} \cdot {q}^{{{-(n - 1)}}} = {q}^{{{-m}}}",
            MemoLine(rf"T_{{{n}}} = \left(\frac{{1}}{{{q}}}\right)^{{{m}}}", engine=1),
        ],
    )


def _geo_series_in_t_s_inf(p: dict) -> PartText:
    return PartText(
        "Calculate the sum of the infinite series.",
        [
            r"S_{\infty} = \dfrac{a}{1 - r}",
            MemoLine(
                rf"S_{{\infty}} = \dfrac{{{p['a']}}}{{1 - {_bracketed(p['r'])}}}",
                hand=1,
            ),
            MemoLine(rf"S_{{\infty}} = {_big(p['s_inf'])}", engine=1),
        ],
    )


GEO_SERIES_IN_T_PARTS = (
    PartSpec("t", _geo_series_in_t_t, default_marks=3),
    PartSpec("term", _geo_series_in_t_term, default_marks=3),
    PartSpec("s_inf", _geo_series_in_t_s_inf, default_marks=2),
)


def _summand(alpha: int, beta: int, var: str = "p") -> str:
    """``αp + β`` as a summand prints it: ``4p - 1``."""
    return f"{alpha}{var} {'+' if beta > 0 else '-'} {abs(beta)}"


@registers(arith_sigma_lower_limit)
def template_arith_sigma_lower_limit(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for an arithmetic Σ with an unknown lower limit:
    a difference of two terms, then k (see
    ``content/problems/arith_sigma_lower_limit.py``)."""
    p = params
    summand = _summand(p["alpha"], p["beta"])
    return ProblemCard(
        instruction="Given:",
        display_math=rf"\sum_{{p=k}}^{{{p['upper']}}} ({summand}) = {_grouped(p['S'])}",
        worked_steps=[],
        subparts=compose_parts(
            ARITH_SIGMA_LOWER_LIMIT_PARTS, arith_sigma_lower_limit, params, detail
        ),
    )


def _arith_sigma_lower_limit_diff(p: dict) -> PartText:
    i, j, alpha = p["i"], p["j"], p["alpha"]
    return PartText(
        f"Write down the difference between $T_{{{i}}}$ and $T_{{{j}}}$.",
        [
            rf"d = {alpha}",
            MemoLine(
                rf"T_{{{j}}} - T_{{{i}}} = {j - i} \times {alpha} = {p['diff']}",
                engine=2,
            ),
        ],
    )


def _arith_sigma_lower_limit_k(p: dict) -> PartText:
    k = sympy.Symbol("k")
    alpha, beta, upper, S = p["alpha"], p["beta"], p["upper"], p["S"]
    n = upper + 1 - k
    first = alpha * k + beta
    bracket = first + p["last"]
    # αk² + … ≥ 0 leading, over the coefficients' common factor
    poly = sympy.Poly(sympy.expand(2 * S - n * bracket), k)
    quad = sympy.expand(poly.as_expr() / poly.content())
    other = p["other"]
    return PartText(
        "Calculate the value of $k$.",
        [
            MemoLine(rf"n = {sympy.latex(n)}", engine=1),
            MemoLine(
                rf"T_{{1}} = {sympy.latex(first)},\quad T_{{n}} = {alpha}({upper})"
                rf" {'+' if beta > 0 else '-'} {abs(beta)} = {p['last']}",
                engine=1,
            ),
            MemoLine(
                rf"{_grouped(S)} = \dfrac{{{sympy.latex(n)}}}{{2}}"
                rf"\left[{sympy.latex(first)} + {p['last']}\right]",
                hand=1,
            ),
            rf"{_grouped(2 * S)} = ({sympy.latex(n)})({sympy.latex(bracket)})",
            MemoLine(rf"{sympy.latex(quad)} = 0", hand=1),  # standard form
            rf"{sympy.latex(sympy.factor(quad))} = 0",
            MemoLine(
                rf"k = {p['k']} \ \text{{or}}\ k = {sympy.latex(other)}"
                r"\ \text{(not whole: rejected)}",
                engine=1,
            ),
        ],
    )


ARITH_SIGMA_LOWER_LIMIT_PARTS = (
    PartSpec("diff", _arith_sigma_lower_limit_diff, default_marks=2),
    PartSpec("k", _arith_sigma_lower_limit_k, default_marks=5),
)


@registers(quad_pattern_context_max)
def template_quad_pattern_context_max(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a quadratic pattern in context: the next
    value, Tₙ shown, the maximum, a value's second time (see
    ``content/problems/quad_pattern_context_max.py``)."""
    ctx = QCM_CONTEXTS[params["context"]]
    t1, t2, t3 = params["terms"]
    table = (
        r"\begin{array}{c|c|c|c}"
        rf"{ctx['col']} & 1 & 2 & 3 \\ \hline {ctx['head']} & {t1} & {t2} & {t3}"
        r"\end{array}"
    )
    return ProblemCard(
        instruction=ctx["stem"],
        display_math=table,
        worked_steps=[],
        subparts=compose_parts(
            QUAD_PATTERN_CONTEXT_MAX_PARTS, quad_pattern_context_max, params, detail
        ),
    )


def _qcm_term(p: dict, n: int) -> int:
    return p["a"] * n * n + p["b"] * n + p["c"]


def _qcm_times(coef: int) -> str:
    """A coefficient before a bracket: ``-`` for −1, ``-2`` for −2."""
    return {1: "", -1: "-"}.get(coef, str(coef))


def _quad_pattern_context_max_next(p: dict) -> PartText:
    ctx = QCM_CONTEXTS[p["context"]]
    upto = [_qcm_term(p, n) for n in range(1, p["p"] + 1)]
    diffs = [b - a for a, b in zip(upto, upto[1:])]
    at = ctx["at"].format(n=p["p"])
    return PartText(
        f"Calculate {ctx['noun']} {at}.",
        [
            r"T:\ " + r";\ ".join(str(v) for v in upto),
            MemoLine(
                r"\Delta:\ "
                + r";\ ".join(str(d) for d in diffs)
                + rf"\qquad \Delta^{{2}} = {2 * p['a']}",
                hand=1,
            ),
            MemoLine(rf"T_{{{p['p']}}} = {p['next']}", engine=1),
        ],
    )


def _quad_pattern_context_max_general(p: dict) -> PartText:
    ctx = QCM_CONTEXTS[p["context"]]
    a, b, c = p["a"], p["b"], p["c"]
    t1, t2, _ = p["terms"]
    formula = _quad_formula_latex(a, b, c)
    at = ctx["at"].format(n="$n$")
    return PartText(
        f"Show that {ctx['noun']} {at} is $T_n = {formula}$.",
        [
            MemoLine(rf"2a = {2 * a} \;\Rightarrow\; a = {a}", hand=1),
            MemoLine(rf"3({a}) + b = {t2 - t1} \;\Rightarrow\; b = {b}", hand=1),
            MemoLine(rf"{a} + {b} + c = {t1} \;\Rightarrow\; c = {c}", hand=1),
            rf"T_n = {formula}",
        ],
    )


def _quad_pattern_context_max_max(p: dict) -> PartText:
    ctx = QCM_CONTEXTS[p["context"]]
    a, b, c, v = p["a"], p["b"], p["c"], p["n_max"]
    sign = "+" if c >= 0 else "-"
    return PartText(
        f"Calculate {ctx['max']}.",
        [
            # the method by hand and n graded, on the one line
            MemoLine.of(
                Ticked(rf"n = -\dfrac{{b}}{{2a}} = -\dfrac{{{b}}}{{2({a})}}", hand=1),
                rf" = {v}",
                engine=1,
            ),
            rf"T_{{{v}}} = {_qcm_times(a)}({v})^{{2}} + {b}({v}) {sign} {abs(c)}",
            MemoLine(rf"= {p['max']}" + rf"\text{{{ctx['unit']}}}", engine=1),
        ],
    )


def _quad_pattern_context_max_again(p: dict) -> PartText:
    ctx = QCM_CONTEXTS[p["context"]]
    i, v = p["i"], p["n_max"]
    value = p["terms"][i - 1]
    return PartText(
        ctx["again"].format(value=value),
        [
            MemoLine(
                rf"T_{{{i}}} = {value}:\quad \dfrac{{n + {i}}}{{2}} = {v}", hand=1
            ),
            rf"n + {i} = {2 * v}",
            MemoLine(rf"n = {p['again']}", engine=1),
        ],
    )


QUAD_PATTERN_CONTEXT_MAX_PARTS = (
    PartSpec("next", _quad_pattern_context_max_next, default_marks=2),
    PartSpec("general", _quad_pattern_context_max_general, default_marks=3),
    PartSpec("max", _quad_pattern_context_max_max, default_marks=3),
    PartSpec("again", _quad_pattern_context_max_again, default_marks=2),
)
