"""
Algebra templates: factorising and the zero-product rule, the linear-equation
family, the quadratics family and the quadratic formula.
"""

from __future__ import annotations

import math

import sympy

from content.problems.algebraic_fraction_simplify import algebraic_fraction_simplify
from content.problems.bounds_greatest_speed import bounds_greatest_speed
from content.problems.discriminant_nature import discriminant_nature
from content.problems.factorise_by_grouping import factorise_by_grouping
from content.problems.factorise_common_factor import factorise_common_factor
from content.problems.factorise_skills import (
    factor_pairs_for_display,
    factorise_constraints,
    factorise_enumerate,
    factorise_sign_case,
)
from content.problems.factorised_roots import factorised_roots
from content.problems.fraction_equation_cross_multiply import (
    fraction_equation_cross_multiply,
)
from content.problems.integers_in_double_inequality import integers_in_double_inequality
from content.problems.line_curve_meet_2dp import line_curve_meet_2dp
from content.problems.linear_both_sides import linear_both_sides
from content.problems.linear_equation import problem as linear_add_pos_problem
from content.problems.linear_equations import (
    linear_double_inequality,
    linear_expand,
    linear_literal,
    linear_rational,
    simultaneous_2x2,
)
from content.problems.linear_formula_subject import linear_formula_subject
from content.problems.linear_function_range import linear_function_range
from content.problems.monic_factorise import problem as monic_factorise_problem
from content.problems.nested_radical_equation import nested_radical_equation
from content.problems.nonlinear_simultaneous import (
    nonlinear_simultaneous,
    nonlinear_simultaneous_conic,
)
from content.problems.nonlinear_simultaneous_words import nonlinear_simultaneous_words
from content.problems.quadratic_formula import quadratic_formula
from content.problems.quadratic_inequality import (
    _factor_latex,
    quadratic_inequality,
    quadratic_inequality_rational,
)
from content.problems.quadratic_roots import problem as quadratic_factor_problem
from content.problems.reciprocal_simultaneous import reciprocal_simultaneous
from content.problems.root_formula_substitute_rearrange import (
    root_formula_substitute_rearrange,
)
from content.problems.simultaneous_one_multiplier import simultaneous_one_multiplier
from content.problems.surd_equation import surd_equation
from content.problems.surd_identity_coefficients import surd_identity_coefficients
from content.problems.telescoping_product import telescoping_product
from content.problems.trinomial_factorise import trinomial_factorise
from content.problems.zero_product_rule import (
    atomic_shuffled_n,
    zero_product_atomic,
    zero_product_extension,
    zero_product_standard,
)
from content.steps.simultaneous import letters
from content.steps.zero_product import factor
from problem_instantiation_tool.verifier import rounded_text
from worksheets.cards import (
    MemoLine,
    ProblemCard,
    Ticked,
)
from worksheets.conventions import CAMBRIDGE, NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._compound import PartSpec, PartText, bind_conv, compose_parts
from worksheets.templates._format import _calc_value, _dec_exact


def _poly_latex(b: int, c: int, a: int = 1) -> str:
    """LaTeX for ax^2 + bx + c, handling signs and unit coefficients.

    ``a`` defaults to 1 so the monic callers read unchanged.
    """
    b_term = (
        ""
        if b == 0
        else "+ x"
        if b == 1
        else "- x"
        if b == -1
        else f"+ {b}x"
        if b > 0
        else f"- {abs(b)}x"
    )
    c_term = "" if c == 0 else f"+ {c}" if c > 0 else f"- {abs(c)}"
    return f"{_lead(a)}x^2 {b_term} {c_term}".strip()


def _factor_eq(r: int) -> str:
    """'x ± |r| = 0' with sign normalised (avoids 'x - -4 = 0')."""
    return f"x - {r} = 0" if r >= 0 else f"x + {abs(r)} = 0"


@registers(monic_factorise_problem)
def template_monic_factorise(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    b, c = params["b"], params["c"]
    r1, r2 = sorted([params["root1"], params["root2"]])
    factor_sum = r1 + r2  # = -b
    factor_prod = c  # = mn

    factored_eq = MemoLine(sympy.latex(params["answer"]) + " = 0", engine=1)
    # the roots' mark, by hand: the verifier grades only the factors
    solutions = MemoLine(rf"x = {r1} \quad \text{{or}} \quad x = {r2}", hand=1)

    if detail == "full":
        # "-(m+n) = b ⟹ m+n = -b" makes the one sign flip in the method explicit.
        step_conditions = (
            rf"-(m+n) = {b} \;\Rightarrow\; m+n = {factor_sum}"
            rf", \quad mn = {factor_prod}"
        )
        # Zero-product property: show each factor = 0 so the root is transparent.
        # Note: space before {_factor_eq(...)} is required — \quad followed directly
        # by a letter is parsed as an unknown command (e.g. \quadx).
        zero_step = (
            rf"{_factor_eq(r1)} \;\Rightarrow\; x = {r1}"
            rf" \quad \text{{or}} \quad "
            rf"{_factor_eq(r2)} \;\Rightarrow\; x = {r2}"
        )
        steps = [
            r"(x-m)(x-n) = x^2 - (m+n)x + mn",
            step_conditions,
            rf"m = {r1}, \quad n = {r2}",
            factored_eq,
            zero_step,
            solutions,
        ]
    else:  # short — conditions + zero-product, skip the derivation scaffolding
        zero_step = (
            rf"{_factor_eq(r1)} \;\Rightarrow\; x = {r1}"
            rf" \quad \text{{or}} \quad "
            rf"{_factor_eq(r2)} \;\Rightarrow\; x = {r2}"
        )
        steps = [
            rf"m+n = {factor_sum}, \quad mn = {factor_prod}",
            factored_eq,
            zero_step,
            solutions,
        ]

    return ProblemCard(
        instruction="Factorise completely, then solve for $x$:",
        display_math=_poly_latex(b, c) + " = 0",
        worked_steps=steps,
    )


@registers(zero_product_atomic, sequence_fn=atomic_shuffled_n)
def template_zero_product_atomic(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    eq = params["equation_latex"]
    root = params["root_latex"]
    return ProblemCard(
        instruction="State the root:",
        display_math=eq,
        worked_steps=[rf"{eq} \;\Rightarrow\; x = {root}"],
    )


@registers(zero_product_standard)
def template_zero_product_standard(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    m, n = params["m_latex"], params["n_latex"]
    zero_step = (
        rf"x - {m} = 0 \;\Rightarrow\; x = {m}"
        rf" \quad \text{{or}} \quad "
        rf"x - {n} = 0 \;\Rightarrow\; x = {n}"
    )
    return ProblemCard(
        instruction="State all roots — you do not need to evaluate these expressions:",
        display_math=rf"(x - {m})(x - {n}) = 0",
        worked_steps=[
            zero_step,
            rf"x = {m} \quad \text{{or}} \quad x = {n}",
        ],
    )


@registers(zero_product_extension)
def template_zero_product_extension(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    p, q = params["p"], params["q"]
    p_sign = "+" if p > 0 else "-"
    p_abs = abs(p)
    q_str = "i" if q == 1 else rf"{q}i"
    neg_p = -p
    return ProblemCard(
        instruction=(
            r"State the root — you do not need to know what $i$ means, "
            r"just apply the rule:"
        ),
        display_math=rf"(x {p_sign} {p_abs} + {q_str}) = 0",
        worked_steps=[
            rf"x {p_sign} {p_abs} + {q_str} = 0 \;\Rightarrow\; x = {neg_p} - {q_str}"
        ],
    )


@registers(factorise_constraints)
def template_factorise_constraints(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    b, c = params["b"], params["c"]
    mn = int(params["answer_mn"])
    m_plus_n = int(params["answer_m_plus_n"])
    return ProblemCard(
        instruction=r"Using $(x-m)(x-n) = x^2-(m+n)x+mn$, write down $mn$ and $m+n$:",
        display_math=_poly_latex(b, c) + " = 0",
        worked_steps=[
            rf"-(m+n) = {b} \;\Rightarrow\; m+n = {m_plus_n}",
            rf"mn = {mn}",
        ],
    )


@registers(factorise_sign_case)
def template_factorise_sign_case(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    mn, s = params["mn"], params["m_plus_n"]
    case = params["sign_case"]
    if case == "both_positive":
        reasoning = (
            rf"mn = {mn} > 0 \Rightarrow \text{{same sign}};"
            rf"\; m+n = {s} > 0 \Rightarrow \text{{both positive}}"
        )
    elif case == "both_negative":
        reasoning = (
            rf"mn = {mn} > 0 \Rightarrow \text{{same sign}};"
            rf"\; m+n = {s} < 0 \Rightarrow \text{{both negative}}"
        )
    else:
        reasoning = rf"mn = {mn} < 0 \Rightarrow \text{{opposite signs}}"
    return ProblemCard(
        instruction=(
            "What are the signs of m and n?\n"
            "(A) both positive  (B) both negative  (C) opposite signs"
        ),
        display_math=rf"mn = {mn}, \quad m+n = {s}",
        worked_steps=[reasoning],
    )


@registers(factorise_enumerate)
def template_factorise_enumerate(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    mn, s = params["mn"], params["m_plus_n"]
    sign_label = params["sign_label"]
    r1, r2 = sorted([int(params["root1"]), int(params["root2"])])
    pairs = factor_pairs_for_display(mn, s)

    def _entry(a: int, b: int) -> str:
        check = r" \checkmark" if a + b == s else ""
        return rf"({a},\,{b})\!\to\!{a + b}{check}"

    table = r",\; ".join(_entry(a, b) for a, b in pairs)
    return ProblemCard(
        instruction=f"Find m and n — sign case: {sign_label}:",
        display_math=rf"mn = {mn}, \quad m+n = {s}",
        worked_steps=[
            table,
            rf"m = {r1}, \quad n = {r2}",
        ],
    )


# ── linear-equation family templates (ladder 1) ─────────────────────────────────


def _term(coeff: int, sym: str) -> str:
    """A signed leading term: '3x', '-x', 'x'. For the FIRST term of an expression."""
    if coeff == 1:
        return sym
    if coeff == -1:
        return f"-{sym}"
    return f"{coeff}{sym}"


def _add_term(coeff: int, sym: str) -> str:
    """A trailing term joined with its own sign: '+ 3y', '- y', '' (when 0)."""
    if coeff == 0:
        return ""
    if coeff == 1:
        return f"+ {sym}"
    if coeff == -1:
        return f"- {sym}"
    return f"+ {coeff}{sym}" if coeff > 0 else f"- {abs(coeff)}{sym}"


def _add_const(v: int) -> str:
    """A trailing constant with its own sign: '+ 5', '- 3', '' (when 0)."""
    if v == 0:
        return ""
    return f"+ {v}" if v > 0 else f"- {abs(v)}"


def _paren(v: int) -> str:
    """Wrap a negative in parentheses for substitution: '(-4)', '3'."""
    return f"({v})" if v < 0 else f"{v}"


def _lead(a: int) -> str:
    """A leading coefficient prefix: '' for 1, '-' for -1, else the number."""
    if a == 1:
        return ""
    if a == -1:
        return "-"
    return f"{a}"


@registers(linear_add_pos_problem)
def template_linear_add_pos(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, b, ans = params["a"], params["b"], params["answer"]
    steps = [rf"x = {b} - {a}", rf"x = {ans}"]
    return ProblemCard(
        instruction="Solve for $x$:",
        display_math=rf"x + {a} = {b}",
        worked_steps=steps,
    )


@registers(linear_expand)
def template_linear_expand(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, b, c, d, e = (params[k] for k in ("a", "b", "c", "d", "e"))
    ans = params["answer"]
    lhs_const = a + b * d  # a + bd  (constant after distributing -b·(cx - d))
    x_coeff = -b * c  # coefficient of x on the LHS after expanding
    rhs_const = e  # RHS is -(x - e) = -x + e
    collected_coeff = x_coeff + 1  # move -x from RHS: (-bc + 1)x
    collected_const = rhs_const - lhs_const
    full = [
        rf"{a} - {b * c}x + {b * d} = -x + {e}",
        rf"{lhs_const} {_add_term(x_coeff, 'x')} = -x + {e}",
        rf"{_term(collected_coeff, 'x')} = {collected_const}",
        rf"x = {ans}",
    ]
    short = full[-2:]
    return ProblemCard(
        instruction="Solve for $x$:",
        display_math=rf"{a} - {b}({c}x - {d}) = -(x - {e})",
        worked_steps=full if detail == "full" else short,
    )


@registers(linear_literal)
def template_linear_literal(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, b, c, ans = params["a"], params["b"], params["c"], params["answer"]
    full = [
        rf"{_term(a, 'x')} - {_term(c, 'x')} = {b}q",
        rf"{_term(a - c, 'x')} = {b}q",
        rf"x = {sympy.latex(ans)}",
    ]
    short = full[-2:]
    return ProblemCard(
        instruction="Solve for $x$ in terms of $q$:",
        display_math=rf"{_term(a, 'x')} - {b}q = {_term(c, 'x')}",
        worked_steps=full if detail == "full" else short,
    )


@registers(linear_rational)
def template_linear_rational(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    A, B, p, q = params["A"], params["B"], params["p"], params["q"]
    num_coeff, num_const = params["rhs_quad_coeff"], params["rhs_const"]
    ans = params["answer"]
    lhs = rf"\frac{{{_term(A, 'x')}}}{{x - {p}}} + \frac{{{_term(B, 'x')}}}{{x - {q}}}"
    rhs = rf"\frac{{{num_coeff}x^2 {_add_const(num_const)}}}{{(x - {p})(x - {q})}}"
    lin_coeff = -(A * q + B * p)  # coefficient of x once the x² terms cancel
    full = [
        rf"\text{{Restrictions: }} x \neq {p}, \; x \neq {q}",
        # multiply both sides by the LCD (x−p)(x−q)
        rf"{_term(A, 'x')}(x - {q}) + {_term(B, 'x')}(x - {p}) "
        rf"= {num_coeff}x^2 {_add_const(num_const)}",
        # expand the left side — the x² term matches the right side
        rf"{num_coeff}x^2 {_add_term(lin_coeff, 'x')} = {num_coeff}x^2 "
        rf"{_add_const(num_const)}",
        # subtract {num_coeff}x² from both sides — the x² terms cancel
        rf"{_term(lin_coeff, 'x')} = {num_const}",
        rf"x = {sympy.latex(ans)}",
    ]
    short = full[-2:]
    return ProblemCard(
        instruction="Solve for $x$ (state any restrictions):",
        display_math=rf"{lhs} = {rhs}",
        worked_steps=full if detail == "full" else short,
    )


@registers(linear_double_inequality)
def template_linear_double_inequality(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, b, p, q = params["a"], params["b"], params["p"], params["q"]
    lo, hi = params["answer_lower"], params["answer_upper"]
    # Subtract b from all three parts, then divide by a. Dividing by a negative reverses
    # both inequalities (so the constructed bounds are already min/max ordered).
    p2, q2 = p - b, q - b
    full = []
    if b != 0:  # skip the subtraction step when there's nothing to subtract
        full.append(rf"{p2} < {_term(a, 'x')} < {q2}")
    full.append(
        rf"\text{{divide all parts by }} {a} \text{{, reversing the inequalities}}"
        if a < 0
        else rf"\text{{divide all parts by }} {a}"
    )
    full.append(rf"{lo} < x < {hi}")
    short = full[-2:]
    return ProblemCard(
        instruction="Solve for $x$:",
        display_math=rf"{p} < {_term(a, 'x')} {_add_const(b)} < {q}",
        worked_steps=full if detail == "full" else short,
    )


@registers(simultaneous_2x2)
def template_simultaneous_2x2(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, b, c = params["a"], params["b"], params["c"]
    d, e, f = params["d"], params["e"], params["f"]
    x_ans, y_ans = params["answer_x"], params["answer_y"]
    eq1 = rf"{_term(a, 'x')} {_add_term(b, 'y')} = {c}"
    eq2 = rf"{_term(d, 'x')} {_add_term(e, 'y')} = {f}"
    # NB: KaTeX does not support \tag inside a cases environment — it throws and the
    # whole block falls back to raw source. Label the rows with an inline \quad (n).
    system = rf"\begin{{cases}} {eq1} \quad (1) \\ {eq2} \quad (2) \end{{cases}}"
    # Eliminate x: scale (1) by d and (2) by a so both have x-coefficient ad, then
    # subtract. (1)×d − (2)×a  ⇒  (bd − ae)y = cd − af.
    dmul = f"({d})" if d < 0 else f"{d}"
    amul = f"({a})" if a < 0 else f"{a}"
    y_coeff = b * d - a * e
    y_rhs = c * d - a * f
    dy = int(y_ans)  # answer_y is a sympy.Integer
    full = [
        rf"\text{{Eliminate }} x:\ (1)\times {dmul},\ (2)\times {amul}",
        rf"{_term(a * d, 'x')} {_add_term(b * d, 'y')} = {c * d}",
        rf"{_term(a * d, 'x')} {_add_term(a * e, 'y')} = {a * f}",
        rf"\text{{Subtract: }} {_term(y_coeff, 'y')} = {y_rhs} "
        rf"\;\Rightarrow\; y = {sympy.latex(y_ans)}",
        rf"\text{{Substitute into (1): }} {_term(a, 'x')} {_add_const(b * dy)} = {c} "
        rf"\;\Rightarrow\; x = {sympy.latex(x_ans)}",
        rf"x = {sympy.latex(x_ans)}, \quad y = {sympy.latex(y_ans)}",
    ]
    short = full[-2:]
    return ProblemCard(
        instruction="Solve the system for $x$ and $y$:",
        display_math=system,
        worked_steps=full if detail == "full" else short,
    )


# ── quadratics family templates (ladder 2) ──────────────────────────────────────


@registers(quadratic_factor_problem)
def template_quadratic_factor(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Expanded quadratic → factorise → read the roots off the zero-product rule.

    The question prints ``ax² + bx + c = 0``, not the factored form. Printing it
    factored — which this card used to do — leaves nothing to factorise: the
    student reads two numbers off the page, and the paper's factorising mark is
    paid for work the question never asked. The memo's first line is the
    factorisation, because that line is now graded (see quadratic_roots.py).
    """
    a = params["leading_coeff"]
    r1, r2 = sorted([params["root1"], params["root2"]])

    def _factor(r: int) -> str:  # (x − r), or just x when r == 0
        return "x" if r == 0 else rf"(x {_add_const(-r)})"

    def _zero(r: int) -> str:  # x − r = 0, or x = 0 when r == 0
        return "x = 0" if r == 0 else rf"x {_add_const(-r)} = 0"

    if r1 == r2:
        # A repeated root, written once, as the CAPS books do: a(x − r)² = 0, then
        # x − r = 0, then x = r. "x = r or x = r" reads as a mistake. The note says
        # "real" as well as "repeated": CAPS names the case "real and equal" (Gr 11,
        # Δ = 0), and a marker may look for the word.
        # (r1 == r2 == 0 is never drawn, so _factor is always bracketed here.)
        full = [
            MemoLine(rf"{_lead(a)}{_factor(r1)}^2 = 0", engine=1),
            rf"{_zero(r1)} \quad \text{{(repeated real roots)}}",
            MemoLine(rf"x = {r1}", engine=2),
        ]
    else:
        full = [
            MemoLine(rf"{_lead(a)}{_factor(r1)}{_factor(r2)} = 0", engine=1),
            rf"{_zero(r1)} \;\text{{ or }}\; {_zero(r2)}",
            MemoLine.of(  # a tick per root
                Ticked(rf"x = {r1}", engine=1),
                r" \;\text{ or }\; ",
                Ticked(rf"x = {r2}", engine=1),
            ),
        ]
    return ProblemCard(
        instruction="Solve for $x$ by factorising:",
        display_math=rf"{_poly_latex(params['b'], params['c'], a)} = 0",
        worked_steps=full if detail == "full" else full[-1:],
    )


@registers(quadratic_inequality)
@registers(quadratic_inequality_rational)
def template_quadratic_inequality(
    params: dict,
    detail: str = "full",
    display: str = "standard",
    *,
    conv: Conventions = NSC,
) -> ProblemCard:
    """``display="rearrange"`` prints the inequality with terms on the right.

    As with the formula item: where the paper prints it that way, collecting to
    one side is the first mark, and the memo gains that line."""
    if display not in ("standard", "rearrange"):
        raise ValueError(f"quadratic_inequality has no display {display!r}")
    a = params["a"]
    # generator stores these sorted lo, hi; integers, or Rationals in the p/q variant
    lo, hi = (sympy.latex(params[k]) for k in ("root1", "root2"))
    opens = "upwards" if a > 0 else "downwards"
    full = [
        MemoLine.of(  # a tick per critical value
            "Critical values: $",
            Ticked(rf"x = {lo}", engine=1),
            "$ or $",
            Ticked(rf"x = {hi}", engine=1),
            "$.",
        ),
        rf"The parabola opens {opens}, so the solution lies {params['region']} "
        rf"the critical values $x = {lo}$ and $x = {hi}$.",
        MemoLine(rf"$\therefore\; {params['solution_latex']}$", engine=1),
    ]
    # One method mark, by hand: the collecting where the paper prints terms on
    # both sides, otherwise the factors (the DBE memos tick whichever comes first)
    if "factored_latex" in params:  # the p/q variant: factorising is the work
        factored = params["factored_latex"]
    else:
        rel = params["polynomial_latex"].rsplit(" ", 2)[-2]
        roots = [sympy.Rational(params[k]) for k in ("root1", "root2")]
        factored = rf"{_factor_latex(a, roots)} {rel} 0"
    full.insert(
        0,
        MemoLine(
            rf"Factorise: ${factored}$.",
            hand=int(display != "rearrange"),
            key="factorise",
        ),
    )
    if display == "rearrange":
        full.insert(
            0,
            MemoLine(
                rf"Collect to one side: ${params['polynomial_latex']}$.",
                hand=1,
                key="collect",
            ),
        )
    return ProblemCard(
        instruction="Solve for $x$:",
        display_math=(
            params["rearrange_latex"]
            if display == "rearrange"
            else params["polynomial_latex"]
        ),
        worked_steps=full if detail == "full" else full[-2:],
    )


_NATURE_PHRASE = {
    "non_real": r"\Delta < 0 \;\Rightarrow\; \text{the roots are non-real}",
    "real_equal": r"\Delta = 0 \;\Rightarrow\; \text{the roots are real and equal}",
    "real_unequal_rational": (
        r"\Delta > 0 \text{ and a perfect square} \;\Rightarrow\; "
        r"\text{real, unequal, rational}"
    ),
    "real_unequal_irrational": (
        r"\Delta > 0 \text{, not a perfect square} \;\Rightarrow\; "
        r"\text{real, unequal, irrational}"
    ),
}


@registers(discriminant_nature)
def template_discriminant_nature(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, b, c = params["a"], params["b"], params["c"]
    disc = params["discriminant"]
    full = [
        rf"\Delta = b^2 - 4ac = {_paren(b)}^2 - 4{_paren(a)}{_paren(c)} = {disc}",
        _NATURE_PHRASE[params["nature"]],
    ]
    return ProblemCard(
        instruction="Determine the nature of the roots:",
        display_math=params["quadratic_latex"],
        worked_steps=full if detail == "full" else full,
    )


@registers(surd_equation)
def template_surd_equation(
    params: dict,
    detail: str = "full",
    display: str = "standard",
    *,
    conv: Conventions = NSC,
) -> ProblemCard:
    """``display="rearrange"`` prints the radical not isolated.

    Squaring only works once the radical stands alone, so where a paper prints
    √(ax+b) − x = c the isolating line is the item's first mark. The memo gains it
    whenever the card asks for it."""
    a, b, c, s = params["a"], params["b"], params["c"], params["s"]
    cands = sorted(params["candidate_roots"])
    valids = sorted(params["valid_roots"])
    rhs = rf"{_term(s, 'x')} {_add_const(c)}".strip()
    rhs_sq = "x^2" if rhs == "x" else f"({rhs})^2"
    # squared quadratic: x² + (2sc − a)x + (c² − b) = 0
    sq_x = 2 * s * c - a
    sq_c = c * c - b
    c1, c2 = cands  # two distinct candidates, by the generator
    valid_str = r" \;\text{ or }\; ".join(rf"x = {t}" for t in valids)
    # one method mark, by hand: isolating the radical where the paper prints it
    # not isolated, otherwise the squaring (the first step the DBE memo ticks)
    full = [
        MemoLine(
            rf"\text{{square both sides: }} {_term(a, 'x')} {_add_const(b)} = {rhs_sq}",
            hand=int(display != "rearrange"),
        ),
        rf"x^2 {_add_term(sq_x, 'x')} {_add_const(sq_c)} = 0",
        MemoLine.of(  # a tick per candidate root
            r"\text{candidate roots: } ",
            Ticked(rf"x = {c1}", engine=1),
            r" \;\text{ or }\; ",
            Ticked(rf"x = {c2}", engine=1),
        ),
        rf"\text{{keep only where }} {rhs} {conv.ge} 0",
        MemoLine(rf"\therefore {valid_str}", engine=1),
    ]
    if display == "rearrange":
        full.insert(
            0,
            MemoLine(
                rf"\text{{isolate the radical: }} {params['equation_latex']}", hand=1
            ),
        )
    return ProblemCard(
        instruction="Solve for $x$ (reject any extraneous roots):",
        display_math=(
            params["equation_rearrange_latex"]
            if display == "rearrange"
            else params["equation_latex"]
        ),
        worked_steps=full if detail == "full" else full[-3:],
    )


@registers(nonlinear_simultaneous)
def template_nonlinear_simultaneous(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m, k, p, q = params["m"], params["k"], params["p"], params["q"]
    (x1, y1), (x2, y2) = sorted(params["solution_pairs"])
    display = (
        rf"{params['line_latex']} \quad \text{{and}} \quad {params['parabola_latex']}"
    )
    full = [
        MemoLine(
            rf"\text{{equate: }} x^2 {_add_term(p, 'x')} {_add_const(q)} "
            rf"= {_term(m, 'x')} {_add_const(k)}",
            hand=1,
        ),
        MemoLine(rf"x^2 {_add_term(p - m, 'x')} {_add_const(q - k)} = 0", hand=1),
        MemoLine.of(  # a tick per root
            Ticked(rf"x = {x1}", engine=1),
            r" \;\text{ or }\; ",
            Ticked(rf"x = {x2}", engine=1),
        ),
        MemoLine.of(  # a tick per point
            rf"\text{{substitute into }} y = {_term(m, 'x')} {_add_const(k)}:\; ",
            Ticked(rf"({x1};\ {y1})", engine=1),
            r" \;\text{ and }\; ",
            Ticked(rf"({x2};\ {y2})", engine=1),
        ),
    ]
    return ProblemCard(
        instruction="Solve the system simultaneously:",
        display_math=display,
        worked_steps=full if detail == "full" else full[-2:],
    )


def _tick_if(text: str, engine: int) -> str | Ticked:
    """``text`` as a part earning ``engine`` ticks; plain where it earns none."""
    return Ticked(text, engine=engine) if engine else text


@registers(nonlinear_simultaneous_conic)
def template_nonlinear_simultaneous_conic(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Neither equation is ``y = …``, so the memo isolates a variable from the
    line and substitutes — the hand-marked 5th mark is that line."""
    (x1, y1), (x2, y2) = sorted(params["solution_pairs"])
    display = (
        rf"{params['line_latex']} \quad \text{{and}} \quad {params['conic_latex']}"
    )
    lx1, ly1, lx2, ly2 = (sympy.latex(v) for v in (x1, y1, x2, y2))
    var = params["isolate_latex"].split("=")[0].strip()
    other = "x" if var == "y" else "y"
    # the x-values' 2 marks sit on the line that shows them: the solved line when
    # it solves for x, otherwise the pairs
    x_marks = 2 if other == "x" else 0
    full = [
        MemoLine(rf"\text{{from the line: }} {params['isolate_latex']}", hand=1),
        rf"\text{{substitute: }} {params['quadratic_latex']}",
        MemoLine.of(  # a tick per root, where the x-values' marks sit here
            _tick_if(
                rf"{other} = {sympy.latex(x1 if other == 'x' else y1)}", x_marks // 2
            ),
            r" \;\text{ or }\; ",
            _tick_if(
                rf"{other} = {sympy.latex(x2 if other == 'x' else y2)}", x_marks // 2
            ),
        ),
        MemoLine.of(  # each pair earns its share: its pair mark (and its x-value's)
            Ticked(rf"({lx1};\ {ly1})", engine=(4 - x_marks) // 2),
            r" \;\text{ and }\; ",
            Ticked(rf"({lx2};\ {ly2})", engine=(4 - x_marks) // 2),
        ),
    ]
    return ProblemCard(
        instruction="Solve the system simultaneously:",
        display_math=display,
        worked_steps=full if detail == "full" else full[-2:],
    )


@registers(quadratic_formula)
def template_quadratic_formula(
    params: dict,
    detail: str = "full",
    display: str = "standard",
    *,
    conv: Conventions = NSC,
) -> ProblemCard:
    """``display="rearrange"`` prints the equation with terms on the right.

    The papers do it both ways, and it is not cosmetic: collecting to standard form
    is the item's first mark wherever the equation does not arrive as "= 0". When a
    slot prints that form the memo gains the collecting line, so the marker has the
    step the mark is for.
    """
    a, b = params["a"], params["b"]
    disc = params["discriminant"]
    rs, rl = params["root_small"], params["root_large"]
    two_a = 2 * a
    steps = [
        # 1. substitute a, b, c into the quadratic formula (the by-hand method line)
        MemoLine(
            r"x = \dfrac{-b \pm \sqrt{b^2 - 4ac}}{2a}"
            rf" = \dfrac{{{-b} \pm \sqrt{{{disc}}}}}{{{two_a}}}",
            hand=1,
        ),
        # 2. the two roots, correct to two decimal places
        MemoLine.of(  # a tick per root
            Ticked(rf"x = {conv.num_tex(f'{rs:.2f}')}", engine=1),
            r" \text{ or } ",
            Ticked(rf"x = {conv.num_tex(f'{rl:.2f}')}", engine=1),
        ),
    ]
    if display == "rearrange":
        steps.insert(
            0,
            MemoLine(
                rf"\text{{collect to standard form: }} {params['equation_latex']}",
                hand=1,
            ),
        )
    return ProblemCard(
        instruction=r"Solve for $x$ (correct to two decimal places):",
        display_math=(
            params["equation_rearrange_latex"]
            if display == "rearrange"
            else params["equation_latex"]
        ),
        worked_steps=steps if detail == "full" else steps[-1:],
    )


# ── algebra: a surd identity, rational and surd parts equated ─────────────────


def _lin2(terms: list[tuple[int, str]], const: int = 0) -> str:
    """A linear form in letters, first term signed: ``2p - 3``, ``a - 2p``."""
    live = [(c, sym) for c, sym in terms if c]
    head = _term(*live[0])
    tail = " ".join(_add_term(c, sym) for c, sym in live[1:])
    return " ".join(part for part in (head, tail, _add_const(const)) if part)


def _chain(
    form: str,
    value: int,
    coeff: int,
    sym: str,
    rhs: int,
    ans: int,
    given: str | None = None,
) -> str:
    """``form = value ⇒ coeff·sym = rhs ⇒ sym = ans``, the middle link dropped
    when it says nothing new; ``given`` leads, for a form with a value put in."""
    links = ([given] if given else []) + [f"{form} = {value}"]
    if _term(coeff, sym) != form:
        links.append(f"{_term(coeff, sym)} = {rhs}")
    if coeff != 1:
        links.append(f"{sym} = {ans}")
    elif len(links) == 1:
        links.append(f"{sym} = {ans}")
    return r" \;\Rightarrow\; ".join(links)


@registers(surd_identity_coefficients)
def template_surd_identity_coefficients(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p = params
    b, k, u, s = p["b"], p["k"], p["u"], p["s"]
    radicand = s * s * b
    first = str(u) if p["form"] == "int" else rf"\sqrt{{{u}}}"
    square = str(u * u) if p["form"] == "int" else str(u)
    sign = "+" if p["sign"] > 0 else "-"
    product = rf"({first} + \sqrt{{{k}}})({first} - \sqrt{{{k}}})"
    lhs = rf"{product} {sign} \sqrt{{{radicand}}}"
    rat = _lin2([(p["alpha"], "p")], p["beta"])
    sur = _lin2([(p["gamma"], "a"), (p["delta"], "p")])
    rat_part = f"({rat})" if p["beta"] else rat
    rhs = rf"{rat_part} + ({sur})\sqrt{{{b}}}"
    surd_val = p["sign"] * s
    gamma_a = surd_val - p["delta"] * p["p"]
    answer = rf"{p['combo']} = {p['answer']}"
    # a well-posed coincidence: the √b coefficient is the asked combination itself,
    # so the answer can be read off the √b parts; say so rather than leave the last
    # line looking like a repeat
    if sur.replace(" ", "") == p["combo"].replace(" ", ""):
        answer += rf"\quad\text{{(read straight off the }}\sqrt{{{b}}}\text{{ parts)}}"
    steps = [
        # the expanding, by hand
        MemoLine(rf"{product} = {square} - {k} = {p['rational']}", hand=1),
        rf"\sqrt{{{radicand}}} = \sqrt{{{s * s} \times {b}}} = {s}\sqrt{{{b}}}",
        rf"{p['rational']} {sign} {s}\sqrt{{{b}}} = {rhs}",
        MemoLine(
            r"\text{rational parts: }"
            + _chain(
                rat, p["rational"], p["alpha"], "p", p["rational"] - p["beta"], p["p"]
            ),
            engine=1,
        ),
        MemoLine(
            rf"\sqrt{{{b}}}\text{{ parts: }}"
            + _chain(
                rf"{_term(p['gamma'], 'a')} {_add_const(p['delta'] * p['p'])}",
                surd_val,
                p["gamma"],
                "a",
                gamma_a,
                p["a"],
                given=rf"{sur} = {surd_val}",
            ),
            engine=1,
        ),
        MemoLine(answer, engine=1),
    ]
    if detail != "full":
        steps = [steps[0], steps[1], steps[3], steps[4], steps[5]]
    return ProblemCard(
        instruction=(
            rf"If $p$ and $a$ are integers and the following is true, determine the "
            rf"value of ${p['combo']}$."
        ),
        # two lines, "= rhs" under the left side: one overran an A5 print column
        display_math=rf"\begin{{aligned}}&{lhs}\\ &\quad= {rhs}\end{{aligned}}",
        worked_steps=steps,
    )


def _then(n: int, body: str) -> str:
    """A later term: ``+ body``, ``- 2body``."""
    return f"{'-' if n < 0 else '+'} {_term(abs(n), body)}"


def _reciprocals(p: int, q: int, x: str = "x", y: str = "y") -> str:
    """p/x + q/y, with x and y written as given."""
    first = rf"\frac{{{abs(p)}}}{{{x}}}"
    second = rf"\frac{{{abs(q)}}}{{{y}}}"
    return f"{'-' if p < 0 else ''}{first} {'-' if q < 0 else '+'} {second}"


@registers(reciprocal_simultaneous)
def template_reciprocal_simultaneous(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """A line and p/x + q/y = k (2023 Nov P1 1.2): isolate the letter with
    coefficient 1, substitute, multiply by xy, factorise, then each root's partner
    (see ``content/problems/reciprocal_simultaneous.py``)."""
    b, c, p, q, k = (params[key] for key in ("b", "c", "p", "q", "k"))
    u, v = letters(params["isolate"])
    sub = params["sub"]
    sub_tex = sympy.latex(sub)
    line = sympy.latex(sympy.Eq(u + b * v, c))
    display = rf"{line} \quad \text{{and}} \quad {_reciprocals(p, q)} = {k}"
    # x and y once u is replaced: bare in a denominator, bracketed in a product
    if params["isolate"] == "x":
        bare, bracketed = (sub_tex, "y"), (f"({sub_tex})", "y")
    else:
        bare, bracketed = ("x", sub_tex), ("x", f"({sub_tex})")
    xs, ys = bracketed
    product = f"({sub_tex}){v}"
    quadratic = params["quadratic"]
    values = sorted(params["values"])
    if len(values) == 2:
        v_line = r" \;\text{ or }\; ".join(
            f"{v} = {sympy.latex(value)}" for value in values
        )
        u_line = r" \;\text{ or }\; ".join(
            f"{u} = {sympy.latex(sub.subs(v, value))}" for value in values
        )
    else:
        v_line = (
            rf"{v} = {sympy.latex(values[0])}\quad \text{{(equal roots: the line "
            r"touches the curve, one solution)}"
        )
        u_line = f"{u} = {sympy.latex(sub.subs(v, values[0]))}"
    answer = r" \;\text{ and }\; ".join(
        rf"({sympy.latex(x)};\ {sympy.latex(y)})"
        for x, y in sorted(params["solution_pairs"])
    )
    steps = [
        MemoLine(rf"{u} = {sub_tex}", hand=1),
        MemoLine(rf"{_reciprocals(p, q, *bare)} = {k}", hand=1),
        rf"\times xy:\quad {_term(p, ys)} {_then(q, xs)} = {_term(k, product)}",
        MemoLine(rf"{sympy.latex(quadratic)} = 0", hand=1),  # standard form
        rf"{sympy.latex(sympy.factor(quadratic))} = 0",
        MemoLine(v_line, engine=1),
        MemoLine(u_line, engine=1),
        answer,
    ]
    return ProblemCard(
        instruction="Solve for $x$ and $y$ simultaneously:",
        display_math=display,
        worked_steps=steps if detail == "full" else steps[-2:],
    )


@registers(factorised_roots)
def template_factorised_roots(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """k·(x − m)(x − n) = 0, already factorised (2024 Nov P1 1.1.1): each factor
    set to 0 (k cannot be), then the roots (see
    ``content/problems/factorised_roots.py``)."""
    k = params["k"]
    first, second = (factor(params[key]) for key in ("m", "n"))
    lead = {1: "", -1: "-"}.get(k, str(k))

    # x on its own, every other factor bracketed: x(x - 3), (x - 2)(x + 5);
    # a factor twice is squared: x^2, (x - 4)^2
    def bare(f):
        return sympy.latex(f) if f == factor(0) else f"({sympy.latex(f)})"

    equal = first == second
    product = f"{bare(first)}^2" if equal else bare(first) + bare(second)
    steps = []
    if k != 1:
        rest = "the squared factor is" if equal else "one of the other factors is"
        steps.append(rf"{k} \neq 0\text{{, so {rest} }} 0")
    if equal:
        if first != factor(0):
            steps.append(rf"{sympy.latex(first)} = 0")
        steps.append(
            MemoLine(
                rf"x = {params['first_root']}\quad \text{{(equal roots: one value)}}",
                engine=2,
            )
        )
    else:
        steps.append(
            rf"{sympy.latex(first)} = 0 \;\text{{ or }}\; {sympy.latex(second)} = 0"
        )
        # in the order of their factors, as the student reads them off
        steps.append(
            MemoLine.of(  # a tick per root
                Ticked(rf"x = {params['first_root']}", engine=1),
                r" \;\text{ or }\; ",
                Ticked(rf"x = {params['second_root']}", engine=1),
            )
        )
    return ProblemCard(
        instruction="Solve for $x$:",
        display_math=f"{lead}{product} = 0",
        worked_steps=steps if detail == "full" else steps[-1:],
    )


@registers(telescoping_product)
def template_telescoping_product(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """(1 + d/s)(1 + d/(s + d))···(1 + d/N) and the N that make it an integer
    (2024 Nov P1 1.3): each factor as (j + d)/j, the cancelling to (N + d)/s, then
    s dividing N + d with N on the list s, s + d, … (see
    ``content/problems/telescoping_product.py``)."""
    s, d, big = params["start"], params["step"], params["letter"]

    def plus(k) -> str:
        return rf"\left(1 + \frac{{{d}}}{{{k}}}\right)"

    def frac(top, bottom) -> str:
        return rf"\frac{{{top}}}{{{bottom}}}"

    def listed(values) -> str:
        return r";\ ".join(str(v) for v in values) + r";\ \ldots"

    top = f"{big} + {d}"
    on_list = (
        ""
        if d == 1
        else rf"\text{{, with }} {big} \in \{{{listed(range(s, s + 3 * d, d))}\}}"
    )
    if params["every"]:
        last = (
            rf"{s} \text{{ divides }} {d}\text{{, so it divides }} {top} \text{{ for "
            rf"every }} {big}\text{{: always an integer, }} {big} \in "
            rf"\{{{listed(params['members'])}\}}"
        )
    else:
        odd = (
            rf"\text{{ (}}{big}\text{{ odd, }} {big} {conv.ge} 3\text{{)}}"
            if (s, d) == (2, 1)
            else ""
        )
        last = (
            rf"{big} \in \{{{listed(params['members'])}\}}{odd}\text{{: }} "
            rf"{big} = {params['first']} + {params['period']}j,\ j {conv.ge} 0"
        )
    steps = [
        MemoLine(
            rf"= {frac(s + d, s)} \times {frac(s + 2 * d, s + d)} \times "
            rf"{frac(s + 3 * d, s + 2 * d)} \times \cdots \times "
            rf"{frac(big, f'{big} - {d}')} \times {frac(top, big)} = {frac(top, s)}",
            engine=1,
        ),
        MemoLine(
            rf"{frac(top, s)} \text{{ is an integer when {s} divides }} {top}{on_list}",
            hand=1,
        ),
        MemoLine(last, hand=1),
    ]
    return ProblemCard(
        instruction=(
            rf"Consider the product below. Its factors run from ${plus(s)}$ to "
            rf"${plus(big)}$, the denominators going up by {d} each time, with "
            rf"${big} {conv.ge} {s}$. Determine all the values of ${big}$ for "
            "which the product is an integer."
        ),
        display_math=(rf"{plus(s)}{plus(s + d)}{plus(s + 2 * d)} \cdots {plus(big)}"),
        worked_steps=steps if detail == "full" else steps[-1:],
    )


@registers(nonlinear_simultaneous_words)
def template_nonlinear_simultaneous_words(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Each sentence to an equation, substitute, collect, solve for y, then x
    from the line (2025 November P1 1.2)."""
    (xa, ya), (xb, yb) = sorted(params["solution_pairs"], key=lambda p: p[1])
    t = sympy.latex
    full = [
        MemoLine(rf"{params['line_latex']} \quad \ldots (1)", hand=1),
        MemoLine(rf"{params['product_latex']} \quad \ldots (2)", hand=1),
        MemoLine(rf"\text{{(1) in (2): }} {params['substituted_latex']}", hand=1),
        MemoLine(params["quadratic_latex"], hand=1),  # standard form
    ]
    if params["reduced_latex"] != params["quadratic_latex"]:
        full.append(params["reduced_latex"])
    full += [
        MemoLine(rf"y = {t(ya)} \;\text{{ or }}\; y = {t(yb)}", engine=1),
        # the pairs' mark, where the memo ticks it: on the x-values
        MemoLine(rf"x = {t(xa)} \;\text{{ or }}\; x = {t(xb)}", engine=1),
        rf"({t(xa)};\ {t(ya)}) \;\text{{ and }}\; ({t(xb)};\ {t(yb)})",
    ]
    return ProblemCard(
        instruction=(f"Calculate the values of $x$ and $y$ if {params['statement']}."),
        display_math="",
        worked_steps=full if detail == "full" else full[-3:],
    )


def _nr_coeff_x(c: int) -> str:
    return "x" if c == 1 else f"{c}x"


def _nr_frac(q: sympy.Rational) -> str:
    return str(q.p) if q.q == 1 else rf"\dfrac{{{q.p}}}{{{q.q}}}"


@registers(nested_radical_equation)
def template_nested_radical_equation(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """√(a√(1/x) + q) = 1/√x: square, isolate, square again, reject (see
    ``content/problems/nested_radical_equation.py``)."""
    p = params
    a, q, r, s = p["a"], p["q"], p["r"], p["s"]
    root = r"\sqrt{\dfrac{1}{x}}"
    inner = root if a == 1 else f"{a}{root}"
    over_x = r"\dfrac{1}{x}"
    a2 = r"\dfrac{1}{x}" if a == 1 else rf"\dfrac{{{a * a}}}{{x}}"
    rej, ans = _nr_frac(p["rejected"]), _nr_frac(p["x"])
    full = [
        MemoLine(
            rf"\left(\sqrt{{{inner} + {q}}}\right)^{{2}} = "
            rf"\left(\dfrac{{1}}{{\sqrt{{x}}}}\right)^{{2}}: \quad "
            rf"{inner} + {q} = {over_x}",
            hand=1,
        ),
        MemoLine(rf"{inner} = {over_x} - {q}", hand=1),
        MemoLine(
            rf"\left({inner}\right)^{{2}} = \left({over_x} - {q}\right)^{{2}}: \quad "
            rf"{a2} = \dfrac{{1}}{{x^{{2}}}} - \dfrac{{{2 * q}}}{{x}} + {q * q}",
            hand=1,
        ),
        MemoLine(rf"{p['x2']}x^{{2}} - {-p['x1']}x + 1 = 0", hand=1),
        rf"({_nr_coeff_x(r * r)} - 1)({_nr_coeff_x(s * s)} - 1) = 0",
        rf"x = {ans} \text{{ or }} x = {rej}; \text{{ at }} x = {rej}: "
        rf"{over_x} - {q} = {s * s} - {q} < 0, \text{{ so it is rejected}}",
        # the memo's "answer with selection"
        MemoLine(rf"\therefore x = {ans}", engine=1),
    ]
    return ProblemCard(
        instruction="Solve for $x$:",
        display_math=rf"\sqrt{{{inner} + {q}}} = \dfrac{{1}}{{\sqrt{{x}}}}",
        worked_steps=full if detail == "full" else full[-3:],
    )


@registers(integers_in_double_inequality)
def template_integers_in_double_inequality(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """List the integers n with lo < n <= hi (or lo <= n < hi): which end includes
    its bound, then the list (Cambridge 0580 2025 Specimen P4 1)."""
    lo, hi = params["lo"], params["hi"]
    lo_sign = "<" if params["lo_strict"] else conv.le
    hi_sign = "<" if params["hi_strict"] else conv.le

    def _end(bound: int, strict: bool) -> str:
        if strict:
            return rf"{bound} \text{{ is excluded }} (<)"
        return rf"{bound} \text{{ is included }} ({conv.le})"

    listed = sorted(int(n) for n in params["answer"])
    full = [
        rf"{_end(lo, params['lo_strict'])},\ {_end(hi, params['hi_strict'])}",
        MemoLine("n = " + r",\ ".join(str(n) for n in listed), engine=2),
    ]
    return ProblemCard(
        instruction="List the integers $n$ that satisfy the inequality.",
        display_math=rf"{lo} {lo_sign} n {hi_sign} {hi}",
        worked_steps=full if detail == "full" else full[-1:],
    )


@registers(factorise_by_grouping)
def template_factorise_by_grouping(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Factorise px + pq + sxy + sqy: each pair's common factor out, then the
    bracket they share (Cambridge 0580 2025 Specimen P4 10)."""
    p, q, s = params["p"], params["q"], params["s"]
    terms = f"{p}x {_add_const(p * q)} {_add_term(s, 'xy')} {_add_term(s * q, 'y')}"
    bracket = f"(x {_add_const(q)})"
    full = [
        MemoLine(
            rf"{p}{bracket} {_add_term(s, 'y' + bracket)}"
            r" \quad \text{(each pair's common factor out)}",
            engine=1,
        ),
        MemoLine(rf"= {bracket}({p} {_add_term(s, 'y')})", engine=1),
    ]
    return ProblemCard(
        instruction="Factorise completely.",
        display_math=terms,
        worked_steps=full if detail == "full" else full[-1:],
    )


@registers(factorise_common_factor)
def template_factorise_common_factor(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Factorise ax + b by its highest common factor (Cambridge 0580 2025 Specimen P1
    12(a))."""
    a, b, k, p, q = (params[n] for n in ("a", "b", "factor", "p", "q"))
    terms = f"{a}x {_add_const(b)}"
    sign = "+" if q > 0 else "-"
    full = [
        rf"\text{{highest common factor of {a} and {abs(b)}: {k}}}",
        rf"{terms} = {k} \times {_term(p, 'x')} {sign} {k} \times {abs(q)}",
        MemoLine(rf"= {k}({_term(p, 'x')} {_add_const(q)})", engine=1),
    ]
    return ProblemCard(
        instruction="Factorise fully.",
        display_math=terms,
        worked_steps=full if detail == "full" else full[-1:],
    )


@registers(linear_both_sides)
def template_linear_both_sides(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Solve ax + b = cx + d (Cambridge 0580 2025 Specimen P1 12(b))."""
    a, b, c, d, ans = (params[n] for n in ("a", "b", "c", "d", "answer"))
    sign = "-" if ans < 0 else ""
    full = [
        MemoLine(
            rf"{a}x - {_term(c, 'x')} = {d} {_add_const(-b)}"
            r" \quad \text{(}x\text{ terms left, numbers right)}",
            engine=1,
        ),
        rf"{a - c}x = {d - b}",
        MemoLine(rf"x = {sign}{_nr_frac(abs(ans))}", engine=1),
    ]
    return ProblemCard(
        instruction="Solve for $x$.",
        display_math=rf"{a}x {_add_const(b)} = {_term(c, 'x')} {_add_const(d)}",
        worked_steps=full if detail == "full" else [full[0], full[2]],
    )


@registers(linear_formula_subject)
def template_linear_formula_subject(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """w = at + b, t the subject (Cambridge 0580 2025 Specimen P1 19)."""
    w, t, a, b = (params[n] for n in ("whole", "subject", "a", "b"))
    left = f"{w} {_add_const(-b)}"
    undo = f"add {-b} to" if b < 0 else f"subtract {b} from"
    return ProblemCard(
        instruction=f"Make ${t}$ the subject of the formula.",
        display_math=rf"{w} = {a}{t} {_add_const(b)}",
        worked_steps=[
            MemoLine(
                rf"{left} = {a}{t} \quad \text{{({undo} both sides)}}",
                engine=1,
            ),
            MemoLine(rf"{t} = \dfrac{{{left}}}{{{a}}}", engine=1),
        ],
    )


@registers(simultaneous_one_multiplier)
def template_simultaneous_one_multiplier(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Two linear equations, one of them multiplied to eliminate a letter (Cambridge
    0580 2025 Specimen P1 23)."""
    rows = [params["first"], params["second"]]
    k, i, out = params["multiplier"], params["scaled"] - 1, params["out"]
    x, y = params["x"], params["y"]
    value = {"x": x, "y": y}

    def equation(row: tuple[int, int, int]) -> str:
        return rf"{_term(row[0], 'x')} {_add_term(row[1], 'y')} = {row[2]}"

    scaled = tuple(k * v for v in rows[i])
    other = rows[1 - i]
    gone = 0 if out == "x" else 1
    left = "y" if out == "x" else "x"
    names = [f"({i + 1}) \\times {k}", f"({2 - i})"]
    if scaled[gone] == -other[gone]:
        how = rf"{names[0]} + {names[1]}"
        rest = [p + q for p, q in zip(scaled, other)]
    else:
        # the way round that leaves a positive coefficient
        pairs = [(scaled, other), (other, scaled)]
        order = 0 if scaled[1 - gone] > other[1 - gone] else 1
        how = rf"{names[order]} - {names[1 - order]}"
        rest = [p - q for p, q in zip(*pairs[order])]
    lead, total = rest[1 - gone], rest[2]

    # back into the equation that was multiplied, the smaller numbers
    small = rows[i]
    known = small[1 - gone] * value[left]
    if gone:
        put_in = rf"{known} {_add_term(small[1], 'y')} = {small[2]}"
        if known == 0:
            put_in = rf"{_term(small[1], 'y')} = {small[2]}"
    else:
        put_in = rf"{_term(small[0], 'x')} {_add_const(known)} = {small[2]}"
    alone = rf"{how}\text{{: }} {_term(lead, left)} = {total}"
    solved = (
        [MemoLine(alone, engine=2)]  # nothing to divide by: method and value at once
        if lead == 1
        else [
            MemoLine(alone, engine=1),
            MemoLine(rf"{left} = {value[left]}", engine=1),
        ]
    )
    full = [
        rf"({i + 1}) \times {k}\text{{: }} {equation(scaled)}",
        *solved,
        rf"\text{{in }} ({i + 1})\text{{: }} {put_in}",
        MemoLine(rf"{out} = {value[out]}", engine=1),
    ]
    return ProblemCard(
        instruction="Solve the simultaneous equations.",
        display_math=(
            rf"\begin{{array}}{{ll}} {equation(rows[0])} & (1) \\ "
            rf"{equation(rows[1])} & (2) \end{{array}}"
        ),
        worked_steps=full if detail == "full" else [*solved, full[-1]],
    )


@registers(algebraic_fraction_simplify)
def template_algebraic_fraction_simplify(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Simplify (ap² + acp)/(bp² − br²): factorise top and bottom, cancel the
    shared bracket (Cambridge 0580 2025 Specimen P4 21)."""
    v, a, b, r, c = (params[k] for k in ("letter", "a", "b", "r", "c"))
    top = f"{a}{v}^{{2}} {_add_term(a * c, v)}"
    bottom = f"{b}{v}^{{2}} - {b * r * r}"
    shared = f"({v} {_add_const(c)})"
    other = f"({v} {_add_const(-c)})"
    plus, minus = f"({v} + {r})", f"({v} - {r})"

    def over(num: int, den: int) -> str:
        n = f"{num}{v}" if num != 1 else v
        d = f"{den}{other}" if den != 1 else other[1:-1]
        return rf"\dfrac{{{n}}}{{{d}}}"

    cancelled = (
        rf"\dfrac{{{a}{v}{shared}}}{{{b}{plus}{minus}}} = {over(a, b)}"
        r" \quad \text{(cancel the common bracket)}"
    )
    full = [
        MemoLine(rf"{top} = {a}{v}{shared}", engine=1),
        MemoLine(rf"{bottom} = {b}({v}^{{2}} - {r * r}) = {b}{plus}{minus}", engine=1),
        cancelled,
    ]
    g = math.gcd(a, b)
    if g > 1:
        full.append(rf"= {over(a // g, b // g)} \quad \text{{(and cancel {g})}}")
    full[-1] = MemoLine(full[-1], engine=1)  # the final form, whichever line it is
    return ProblemCard(
        instruction="Simplify.",
        display_math=rf"\dfrac{{{top}}}{{{bottom}}}",
        worked_steps=full if detail == "full" else full[2:],
    )


@registers(fraction_equation_cross_multiply)
def template_fraction_equation_cross_multiply(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """a y/(b y + c) = p/q: multiply by both denominators, expand, collect, divide
    (Cambridge 0580 2025 Specimen P4 18)."""
    v, a, b, c, p, q = (params[k] for k in ("letter", "a", "b", "c", "p", "q"))
    bracket = f"{b}{v} {_add_const(c)}"
    right = bracket if p == 1 else f"{p}({bracket})"
    k = q * a - p * b
    ans = params["answer"]
    sign = "-" if ans < 0 else ""
    full = [
        rf"{q} \times {a}{v} = {right}"
        r" \quad \text{(multiply both sides by both denominators)}",
        MemoLine(rf"{q * a}{v} = {p * b}{v} {_add_const(p * c)}", engine=2),
        rf"{_lead(k)}{v} = {p * c}",
    ]
    if k != 1:
        full.append(rf"{v} = {sign}{_nr_frac(abs(ans))}")
    full[-1] = MemoLine(full[-1], engine=1)  # the answer, whichever line it is
    return ProblemCard(
        instruction="Solve.",
        display_math=rf"\dfrac{{{a}{v}}}{{{bracket}}} = \dfrac{{{p}}}{{{q}}}",
        worked_steps=full if detail == "full" else full[-2:],
    )


@registers(root_formula_substitute_rearrange)
def template_root_formula_substitute_rearrange(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """y = √(k u² x): (a) substitute and take the root; (b) square, divide, x the
    subject (Cambridge 0580 2025 Specimen P4 15)."""
    y, u, x = params["y"], params["u"], params["x"]
    return ProblemCard(
        instruction=f"This formula connects ${y}$, ${u}$ and ${x}$.",
        display_math=rf"{params['y']} = \sqrt{{{_rf_radicand(params)}}}",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(ROOT_FORMULA_SUBSTITUTE_REARRANGE_PARTS, conv),
            root_formula_substitute_rearrange,
            params,
            detail,
        ),
    )


def _rf_radicand(p: dict) -> str:
    """k u² x as printed: the 1 left off."""
    k = "" if p["k"] == 1 else str(p["k"])
    return f"{k}{p['u']}^{{2}}{p['x']}"


def _root_formula_substitute_rearrange_value(p: dict, *, conv: Conventions) -> PartText:
    y, u, x, k, uv, xv = (p[n] for n in ("y", "u", "x", "k", "u_val", "x_val"))
    times = r" \times "
    head = "" if k == 1 else f"{k}{times}"
    return PartText(
        instruction=f"Find the value of ${y}$ when ${u} = {uv}$ and ${x} = {xv}$.",
        memo_steps=[
            rf"{y} = \sqrt{{{head}{uv}^{{2}}{times}{xv}}}"
            rf" = \sqrt{{{head}{uv * uv}{times}{xv}}} = \sqrt{{{k * uv * uv * xv}}}",
            MemoLine(rf"{y} = {p['answer_value']}", engine=2),
        ],
    )


def _root_formula_substitute_rearrange_subject(
    p: dict, *, conv: Conventions
) -> PartText:
    y, u, x, k = (p[n] for n in ("y", "u", "x", "k"))
    under = f"{u}^{{2}}" if k == 1 else f"{k}{u}^{{2}}"
    return PartText(
        instruction=(
            f"Rearrange the formula to write ${x}$ in terms of ${u}$ and ${y}$."
        ),
        memo_steps=[
            MemoLine(
                rf"{y}^{{2}} = {_rf_radicand(p)} \quad \text{{(square both sides)}}",
                engine=1,
            ),
            MemoLine(rf"{x} = \dfrac{{{y}^{{2}}}}{{{under}}}", engine=1),
        ],
    )


ROOT_FORMULA_SUBSTITUTE_REARRANGE_PARTS = (
    PartSpec("value", _root_formula_substitute_rearrange_value, default_marks=2),
    PartSpec("subject", _root_formula_substitute_rearrange_subject, default_marks=2),
)


@registers(linear_function_range)
def template_linear_function_range(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The range of f(x) = ax + b on a three-value domain: each value's image, then
    the set of them (Cambridge 0580 2025 Specimen P4 4)."""
    a, b = params["a"], params["b"]
    rule = f"{_term(a, 'x')} {_add_const(b)}".strip()

    def _set(values) -> str:
        return r"\{" + r",\ ".join(str(v) for v in values) + r"\}"

    times = {1: "", -1: "-"}.get(a, str(a))  # 3(-2), -(4), -2: a value after a
    # coefficient always in brackets, or -6 and 4 would print as -64

    def _times(x: int) -> str:
        return _paren(x) if not times else f"{times}({x})"

    full = [
        f"f({x}) = " + " ".join(filter(None, (_times(x), _add_const(b)))) + f" = {y}"
        for x, y in zip(params["domain"], params["images"], strict=True)
    ]
    full.append(MemoLine(r"\text{range} = " + _set(sorted(params["images"])), engine=2))
    return ProblemCard(
        instruction=(
            f"The domain of $f$ is ${_set(params['domain'])}$. Find the range of $f$."
        ),
        display_math=f"f(x) = {rule}",
        worked_steps=full if detail == "full" else full[-1:],
    )


@registers(bounds_greatest_speed)
def template_bounds_greatest_speed(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P4 23: a walk's distance to the
    nearest 100 m and time to the nearest minute; the greatest possible average
    speed (see ``content/problems/bounds_greatest_speed.py``)."""
    p = params
    d, du = _dec_exact(p["distance"], conv), _dec_exact(p["distance_upper"], conv)
    tl = _dec_exact(p["minutes_lower"], conv)
    half_tenth = _dec_exact(sympy.Rational(1, 20), conv)
    half_minute = _dec_exact(sympy.Rational(1, 2), conv)
    speed = _calc_value(p["speed"], ("sf", 3), conv, r"\ \text{km/h}")
    walk = conv.num_text(_dec_exact(p["distance"], CAMBRIDGE))
    full = [
        MemoLine(
            rf"\text{{upper bound of the distance}} = {d} + {half_tenth}"
            rf" = {du}\ \text{{km}}",
            engine=1,
        ),
        rf"\text{{lower bound of the time}} = {p['minutes']} - {half_minute}"
        rf" = {tl}\ \text{{min}}",
        r"\text{greatest speed} = \frac{\text{greatest distance}}"
        r"{\text{least time}}",
        MemoLine(rf"= \frac{{{du}}}{{{tl} \div 60}} = {speed}", engine=2),
    ]
    return ProblemCard(
        instruction=(
            f"A walk is {walk} km long, correct to the nearest 100 m, "
            f"and takes {p['minutes']} minutes, correct to the nearest minute. "
            "Calculate the greatest possible average speed of the walk, in "
            "kilometres per hour."
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
    )


@registers(line_curve_meet_2dp)
def template_line_curve_meet_2dp(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m, k, p, q = params["m"], params["k"], params["p"], params["q"]
    b, c, disc = params["b"], params["c"], params["disc"]
    xa, ya, xb, yb = params["xa"], params["ya"], params["xb"], params["yb"]
    line = _linear_latex(m, k)
    dp2 = ("dp", 2)

    def point(x, y) -> str:
        return f"({_dp2_tex(x, conv)}{conv.point_sep}{_dp2_tex(y, conv)})"

    full = [
        rf"{_poly_latex(p, q)} = {line}",
        rf"{_poly_latex(b, c)} = 0",
        rf"x = \dfrac{{{-b} \pm \sqrt{{{disc}}}}}{{2}}"
        + (
            rf" = \dfrac{{{-b} \pm {sympy.sqrt(disc)}}}{{2}}"
            if sympy.sqrt(disc).is_Integer
            else ""
        ),
        MemoLine.of(  # B4: the two x values, 2 marks each
            Ticked(rf"x = {_calc_value(xa, dp2, conv)}", engine=2),
            r" \;\text{ or }\; ",
            Ticked(rf"x = {_calc_value(xb, dp2, conv)}", engine=2),
        ),
        MemoLine.of(  # B6 with the y values, a mark each
            rf"y = {line}:\; A",
            Ticked(point(xa, ya), engine=1),
            r" \;\text{ and }\; B",
            Ticked(point(xb, yb), engine=1),
        ),
    ]
    return ProblemCard(
        instruction=(
            f"The line $y = {line}$ and the curve $y = {_poly_latex(p, q)}$ meet "
            "at two points, $A$ and $B$, with $A$ to the left of $B$. Find the "
            "coordinates of $A$ and of $B$, each correct to 2 decimal places."
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-2:],
    )


def _linear_latex(m: int, k: int) -> str:
    """mx + k as printed: '2x + 1', '-x', '4' (a level line)."""
    if m == 0:
        return f"{k}"
    return f"{_term(m, 'x')} {_add_const(k)}".strip()


def _dp2_tex(v, conv: Conventions) -> str:
    """A coordinate to 2 dp, or exactly where it is exact at 2 dp (1.5, not 1.50)."""
    rounded = rounded_text(v, ("dp", 2))
    if sympy.N(v - sympy.Rational(rounded), 30) == 0:
        return _dec_exact(v, conv)
    return conv.num_tex(rounded)


@registers(trinomial_factorise)
def template_trinomial_factorise(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Factorise ax² + bx + c, a ≠ 1: split bx by the two numbers with product ac and
    sum b, group, then the shared bracket."""
    a, b, c, p, q, r, s = (params[k] for k in ("a", "b", "c", "p", "q", "r", "s"))
    m, n = p * s, q * r  # ax² + mx = px(rx + s) and nx + c = q(rx + s)
    first = f"({_lead(p)}x {_add_const(q)})"
    shared = f"({_lead(r)}x {_add_const(s)})"
    product = f"{shared}^2" if (p, q) == (r, s) else f"{first}{shared}"
    numbers = [
        rf"ac = {a * c}, \quad b = {b}",
        rf"{_paren(m)} \times {_paren(n)} = {a * c} \quad \text{{and}} \quad "
        rf"{{{m}}} {_add_const(n)} = {b}",  # braced: a minus after a word is a sign
    ]
    answer = MemoLine(f"= {product}", engine=1)
    full = [
        *numbers,
        f"{a}x^2 {_add_term(m, 'x')} {_add_term(n, 'x')} {_add_const(c)}"
        r" \quad \text{(split the middle term)}",
        f"= {_lead(p)}x{shared} {_add_term(q, shared)}",
        answer,
    ]
    return ProblemCard(
        instruction="Factorise:",
        display_math=_poly_latex(b, c, a),
        worked_steps=full if detail == "full" else [*numbers, answer],
    )
