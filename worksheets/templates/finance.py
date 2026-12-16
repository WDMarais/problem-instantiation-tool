"""
Finance & annuities templates: simple and compound interest, nominal and effective
rates, future- and present-value annuities, and depreciation.
"""

from __future__ import annotations

import math
from decimal import ROUND_DOWN, Decimal
from fractions import Fraction

import sympy

from content.problems.compound_periodic import (
    appreciation,
    compound_amount,
    compound_principal,
    compound_rate,
)
from content.problems.depreciation import (
    depreciation_amount,
    depreciation_rate,
    depreciation_rate_ratio,
    depreciation_to_zero,
)
from content.problems.finance import effective_rate, lump_plus_annuity, simple_interest
from content.problems.future_value_annuity import (
    fv_annuity_amount,
    fv_annuity_deposit,
    fv_annuity_n,
)
from content.problems.home_loan_term_total import home_loan_term_total
from content.problems.interest_simple_compound import interest_simple_compound
from content.problems.loan_deferred_final_payment import loan_deferred_final_payment
from content.problems.loan_extra_payment import loan_extra_payment
from content.problems.monthly_growth_rate import monthly_growth_rate
from content.problems.nominal_effective import (
    effective_to_nominal,
    nominal_to_effective,
)
from content.problems.present_value_annuity import (
    pv_annuity_amount,
    pv_annuity_n,
    pv_annuity_payment,
    pv_annuity_total_interest,
)
from problem_instantiation_tool.verifier import rounded_text
from worksheets.cards import (
    MemoLine,
    ProblemCard,
    Ticked,
)
from worksheets.conventions import CAMBRIDGE, NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._compound import (
    PartSpec,
    PartText,
    bind_conv,
    compose_parts,
)
from worksheets.templates._format import (
    _calc_long,
    _calc_value,
    _dec_exact,
    _half_up,
)

# ── finance / annuities: display helpers ────────────────────────────────────────


_COMP_WORD = {1: "annually", 2: "semi-annually", 4: "quarterly", 12: "monthly"}
_PERIOD_WORD = {1: "year", 2: "half-year", 4: "quarter", 12: "month"}


def _timing_phrase(timing: str, m: int) -> str:
    """ "at the end of each month" (ordinary) / "start of each month" (due)."""
    edge = "start" if timing == "due" else "end"
    return f"at the {edge} of each {_PERIOD_WORD.get(m, 'period')}"


# ── finance / annuities: compound-interest templates ────────────────────────────


@registers(simple_interest)
def template_simple_interest(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p, r, t = params["principal"], params["rate"], params["years"]
    ans = params["answer"]
    sub = (
        rf"A = {conv.money_tex(p, 0)}"
        rf"\left(1 + \frac{{{conv.num_tex(r)} \times {t}}}{{100}}\right)"
    )
    full = [
        r"A = P\left(1 + \frac{rt}{100}\right)",
        sub,
        rf"A = {conv.money_tex(ans)}",
    ]
    return ProblemCard(
        instruction=(
            f"{conv.money_text(p, 0)} is invested at {conv.num_text(r)}% p.a. simple"
            f" interest for "
            f"{t} years. Determine the accumulated amount."
        ),
        display_math="",
        worked_steps=full if detail == "full" else [rf"{sub} = {conv.money_tex(ans)}"],
    )


@registers(compound_amount)
def template_compound_amount(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p, r, m = params["principal"], params["rate"], params["compounding"]
    n = params["years"]
    periods, i = params["periods"], params["per_period_rate"]
    ans = params["answer"]
    sub = rf"A = {conv.money_tex(p, 0)}(1 + {conv.dec(i)})^{{{periods}}}"
    full = [
        rf"i = \frac{{{conv.num_tex(r)}\%}}{{{m}}} = {conv.dec(i)}, "
        rf"\quad N = {m}\times{n} = {periods}",
        r"A = P(1 + i)^{N}",
        sub,
        MemoLine(rf"A = {conv.money_tex(ans)}", engine=3),
    ]
    return ProblemCard(
        instruction=(
            f"{conv.money_text(p, 0)} is invested at {conv.num_text(r)}% p.a."
            f" compounded {_COMP_WORD[m]} "
            f"for {n} years. Determine the accumulated amount."
        ),
        display_math="",
        worked_steps=full if detail == "full" else [rf"{sub} = {conv.money_tex(ans)}"],
    )


@registers(compound_principal)
def template_compound_principal(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, r, m = params["target_amount"], params["rate"], params["compounding"]
    n, periods, i = params["years"], params["periods"], params["per_period_rate"]
    ans = params["answer"]
    sub = rf"P = \frac{{{conv.money_tex(a, 0)}}}{{(1 + {conv.dec(i)})^{{{periods}}}}}"
    full = [
        rf"i = \frac{{{conv.num_tex(r)}\%}}{{{m}}} = {conv.dec(i)}, \quad N ="
        rf" {periods}",
        r"P = \frac{A}{(1 + i)^{N}}",
        sub,
        MemoLine(rf"P = {conv.money_tex(ans)}", engine=2),
    ]
    return ProblemCard(
        instruction=(
            f"What amount, invested now at {conv.num_text(r)}% p.a. compounded"
            f" {_COMP_WORD[m]}, "
            f"grows to {conv.money_text(a, 0)} in {n} years?"
        ),
        display_math="",
        worked_steps=full if detail == "full" else [rf"{sub} = {conv.money_tex(ans)}"],
    )


@registers(compound_rate)
def template_compound_rate(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p, a, m = params["principal"], params["amount"], params["compounding"]
    n, periods, ans = params["years"], params["periods"], params["answer"]
    ratio = a / p
    i = ans / (100 * m)
    full = [
        r"A = P(1 + i)^{N}",
        rf"(1 + i)^{{{periods}}} = \frac{{A}}{{P}} = {conv.dec(ratio)}",
        rf"i = {conv.dec(ratio)}^{{1/{periods}}} - 1 = {conv.dec(i)}",
        MemoLine(rf"r = i \times {m} \times 100 = {conv.num_tex(ans)}\%", engine=3),
    ]
    return ProblemCard(
        instruction=(
            f"{conv.money_text(p, 0)} grows to {conv.money_text(a)} in {n} years with"
            f" interest "
            f"compounded {_COMP_WORD[m]}. Determine the nominal annual interest rate."
        ),
        display_math="",
        worked_steps=full
        if detail == "full"
        else [full[1], rf"r = {conv.num_tex(ans)}\%"],
    )


@registers(appreciation)
def template_appreciation(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    price, r, n, ans = (
        params["price"],
        params["rate"],
        params["years"],
        params["answer"],
    )
    sub = rf"A = {conv.money_tex(price, 0)}(1 + {conv.dec(r / 100)})^{{{n}}}"
    full = [r"A = P(1 + i)^{n}", sub, MemoLine(rf"A = {conv.money_tex(ans)}", engine=2)]
    return ProblemCard(
        instruction=(
            f"An item costing {conv.money_text(price, 0)} rises in price by"
            f" {conv.num_text(r)}% per year. "
            f"What will it cost in {n} years?"
        ),
        display_math="",
        worked_steps=full if detail == "full" else [rf"{sub} = {conv.money_tex(ans)}"],
    )


# ── finance / annuities: nominal ↔ effective templates ──────────────────────────


def _rate2(pct: float, conv: Conventions) -> str:
    """A worked rate as the memo writes it, to 2 dp: 12,550881...% → 12{,}55."""
    return conv.num_tex(f"{_half_up(pct):.2f}")


@registers(nominal_to_effective)
def template_nominal_to_effective(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    i_nom, m, ans = params["nominal_rate"], params["compounding"], params["answer"]
    full = [
        r"1 + i_{\text{eff}} = \left(1 + \frac{i^{(m)}}{m}\right)^{m}",
        rf"1 + i_{{\text{{eff}}}} = "
        rf"\left(1 + \frac{{{conv.num_tex(i_nom)}\%}}{{{m}}}\right)^{{{m}}}",
        MemoLine(rf"i_{{\text{{eff}}}} = {_rate2(ans, conv)}\%", engine=2),
    ]
    return ProblemCard(
        instruction=(
            f"Convert a nominal rate of {conv.num_text(i_nom)}% p.a. compounded"
            f" {_COMP_WORD[m]} "
            f"to an effective annual rate."
        ),
        display_math="",
        worked_steps=full
        if detail == "full"
        else [rf"i_{{\text{{eff}}}} = {_rate2(ans, conv)}\%"],
    )


@registers(effective_to_nominal)
def template_effective_to_nominal(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    i_eff, m, ans = params["effective_rate"], params["compounding"], params["answer"]
    full = [
        r"1 + i_{\text{eff}} = \left(1 + \frac{i^{(m)}}{m}\right)^{m}",
        rf"i^{{(m)}} = {m}\left[(1 + {conv.dec(i_eff / 100)})^{{1/{m}}} - 1\right]",
        MemoLine(rf"i^{{(m)}} = {_rate2(ans, conv)}\%", engine=2),
    ]
    return ProblemCard(
        instruction=(
            f"Convert an effective annual rate of {conv.num_text(i_eff)}% to a nominal"
            f" rate "
            f"compounded {_COMP_WORD[m]}."
        ),
        display_math="",
        worked_steps=full
        if detail == "full"
        else [rf"i^{{(m)}} = {_rate2(ans, conv)}\%"],
    )


# ── finance / annuities: future-value annuity templates ─────────────────────────


@registers(fv_annuity_amount)
def template_fv_annuity_amount(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    x, r, m = params["deposit"], params["rate"], params["compounding"]
    n, periods, timing = params["years"], params["periods"], params["timing"]
    ans, i = params["answer"], params["rate"] / (100 * params["compounding"])
    due = r"\times(1 + i)" if timing == "due" else ""
    sub = (
        rf"F = {conv.money_tex(x)}\cdot\frac{{(1 + {conv.dec(i)})^{{{periods}}} - 1}}"
        rf"{{{conv.dec(i)}}}{due}"
    )
    full = [
        rf"i = \frac{{{conv.num_tex(r)}\%}}{{{m}}} = {conv.dec(i)}, \quad N ="
        rf" {periods}",
        rf"F = x\cdot\frac{{(1 + i)^{{N}} - 1}}{{i}}{due}",
        sub,
        MemoLine(rf"F = {conv.money_tex(ans)}", engine=4),
    ]
    return ProblemCard(
        instruction=(
            f"{conv.money_text(x)} is deposited {_timing_phrase(timing, m)} at"
            f" {conv.num_text(r)}% p.a. "
            f"compounded {_COMP_WORD[m]} for {n} years. Determine the future value."
        ),
        display_math="",
        worked_steps=full if detail == "full" else [rf"{sub} = {conv.money_tex(ans)}"],
    )


@registers(fv_annuity_deposit)
def template_fv_annuity_deposit(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, r, m = params["target_amount"], params["rate"], params["compounding"]
    n, periods, timing = params["years"], params["periods"], params["timing"]
    ans, i = params["answer"], params["rate"] / (100 * params["compounding"])
    due = r"\div(1 + i)" if timing == "due" else ""
    sub = (
        rf"x = \frac{{{conv.money_tex(a, 0)}\times {conv.dec(i)}}}"
        rf"{{(1 + {conv.dec(i)})^{{{periods}}} - 1}}{due}"
    )
    full = [
        rf"i = \frac{{{conv.num_tex(r)}\%}}{{{m}}} = {conv.dec(i)}, \quad N ="
        rf" {periods}",
        rf"x = \frac{{F\cdot i}}{{(1 + i)^{{N}} - 1}}{due}",
        sub,
        MemoLine(rf"x = {conv.money_tex(ans)}", engine=4),
    ]
    return ProblemCard(
        instruction=(
            f"What regular deposit, made {_timing_phrase(timing, m)}, accumulates "
            f"to {conv.money_text(a, 0)} in {n} years at {conv.num_text(r)}% p.a."
            f" compounded "
            f"{_COMP_WORD[m]}?"
        ),
        display_math="",
        worked_steps=full if detail == "full" else [rf"{sub} = {conv.money_tex(ans)}"],
    )


@registers(fv_annuity_n)
def template_fv_annuity_n(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    x, r, m = params["deposit"], params["rate"], params["compounding"]
    a, i, ans = params["target_amount"], params["per_period_rate"], params["answer"]
    solved = math.log(1 + a * i / x) / math.log(1 + i)
    full = [
        rf"F = x\cdot\frac{{(1 + i)^{{n}} - 1}}{{i}}, \quad i = {conv.dec(i)}",
        r"n = \frac{\ln\left(1 + \frac{F\,i}{x}\right)}{\ln(1 + i)}",
        MemoLine(
            rf"n \approx {conv.num_tex(f'{solved:.2f}')} \;\Rightarrow\; "
            rf"n = {ans}\ \text{{deposits (round up)}}",
            engine=4,
        ),
    ]
    return ProblemCard(
        instruction=(
            f"How many deposits of {conv.money_text(x)} reach at least"
            f" {conv.money_text(a)} at "
            f"{conv.num_text(r)}% p.a. compounded {_COMP_WORD[m]}?"
        ),
        display_math="",
        worked_steps=full if detail == "full" else [full[-1]],
    )


# ── finance / annuities: present-value annuity templates ────────────────────────


@registers(pv_annuity_amount)
def template_pv_annuity_amount(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    x, r, m = params["payment"], params["rate"], params["compounding"]
    n, periods, timing = params["years"], params["periods"], params["timing"]
    ans, i = params["answer"], params["rate"] / (100 * params["compounding"])
    due = r"\times(1 + i)" if timing == "due" else ""
    sub = (
        rf"P = {conv.money_tex(x)}\cdot\frac{{1 - (1 + {conv.dec(i)})^{{-{periods}}}}}"
        rf"{{{conv.dec(i)}}}{due}"
    )
    full = [
        # i and N, a mark each, where the paper pays for them by hand
        MemoLine.of(
            Ticked(rf"i = \frac{{{conv.num_tex(r)}\%}}{{{m}}} = {conv.dec(i)}", hand=1),
            r", \quad ",
            Ticked(rf"N = {periods}", hand=1),
        ),
        rf"P = x\cdot\frac{{1 - (1 + i)^{{-N}}}}{{i}}{due}",
        sub,
        MemoLine(rf"P = {conv.money_tex(ans)}", engine=3),
    ]
    return ProblemCard(
        instruction=(
            f"A loan is repaid by payments of {conv.money_text(x)}"
            f" {_timing_phrase(timing, m)} "
            f"at {conv.num_text(r)}% p.a. compounded {_COMP_WORD[m]} over {n} years."
            f" Determine "
            f"the loan amount (present value)."
        ),
        display_math="",
        worked_steps=full if detail == "full" else [rf"{sub} = {conv.money_tex(ans)}"],
    )


@registers(pv_annuity_payment)
def template_pv_annuity_payment(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p, r, m = params["loan_amount"], params["rate"], params["compounding"]
    n, periods, timing = params["years"], params["periods"], params["timing"]
    ans, i = params["answer"], params["rate"] / (100 * params["compounding"])
    due = r"\div(1 + i)" if timing == "due" else ""
    sub = (
        rf"x = \frac{{{conv.money_tex(p, 0)}\times {conv.dec(i)}}}"
        rf"{{1 - (1 + {conv.dec(i)})^{{-{periods}}}}}{due}"
    )
    full = [
        rf"i = \frac{{{conv.num_tex(r)}\%}}{{{m}}} = {conv.dec(i)}, \quad N ="
        rf" {periods}",
        rf"x = \frac{{P\cdot i}}{{1 - (1 + i)^{{-N}}}}{due}",
        sub,
        MemoLine(rf"x = {conv.money_tex(ans)}", engine=4),
    ]
    return ProblemCard(
        instruction=(
            f"A loan of {conv.money_text(p, 0)} is repaid by equal payments "
            f"{_timing_phrase(timing, m)} over {n} years at {conv.num_text(r)}% p.a."
            f" compounded "
            f"{_COMP_WORD[m]}. Determine the payment."
        ),
        display_math="",
        worked_steps=full if detail == "full" else [rf"{sub} = {conv.money_tex(ans)}"],
    )


@registers(pv_annuity_n)
def template_pv_annuity_n(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    x, r, m = params["payment"], params["rate"], params["compounding"]
    pv, i, mode = params["present_value"], params["per_period_rate"], params["mode"]
    ans = params["answer"]
    solved = -math.log(1 - pv * i / x) / math.log(1 + i)
    rounding = "round up" if mode == "loan" else "round down"
    full = [
        rf"P = x\cdot\frac{{1 - (1 + i)^{{-n}}}}{{i}}, \quad i = {conv.dec(i)}",
        r"n = \frac{-\ln\left(1 - \frac{P\,i}{x}\right)}{\ln(1 + i)}",
        MemoLine(
            rf"n \approx {conv.num_tex(f'{solved:.2f}')} \;\Rightarrow\; "
            rf"n = {ans}\ \text{{payments ({rounding})}}",
            engine=5,
        ),
    ]
    if mode == "loan":
        instruction = (
            f"A loan of {conv.money_text(pv)} is repaid by payments of"
            f" {conv.money_text(x)} at "
            f"{conv.num_text(r)}% p.a. compounded {_COMP_WORD[m]}. How many payments"
            f" clear "
            f"the loan?"
        )
    else:
        instruction = (
            f"A fund of {conv.money_text(pv)} allows withdrawals of"
            f" {conv.money_text(x)} at "
            f"{conv.num_text(r)}% p.a. compounded {_COMP_WORD[m]}. How many full "
            f"withdrawals are possible?"
        )
    return ProblemCard(
        instruction=instruction,
        display_math="",
        worked_steps=full if detail == "full" else [full[-1]],
    )


@registers(pv_annuity_total_interest)
def template_pv_annuity_total_interest(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p, periods = params["loan_amount"], params["periods"]
    x, ans = params["instalment"], params["answer"]
    r, m, n = params["rate"], params["compounding"], params["years"]
    full = [
        r"\text{Total interest} = xN - P",
        rf"= {conv.money_tex(x)}\times {periods} - {conv.money_tex(p, 0)}",
        MemoLine.of(  # the total paid, then the interest
            Ticked(rf"= {conv.money_tex(x * periods)}", engine=1),
            rf" - {conv.money_tex(p, 0)} = ",
            Ticked(conv.money_tex(ans), engine=1),
        ),
    ]
    return ProblemCard(
        instruction=(
            f"A loan of {conv.money_text(p, 0)} is repaid by {periods} payments of"
            f" {conv.money_text(x)} "
            f"(at {conv.num_text(r)}% p.a. compounded {_COMP_WORD[m]} over {n} years). "
            f"Determine the total interest paid."
        ),
        display_math="",
        worked_steps=full
        if detail == "full"
        else [full[0], rf"= {conv.money_tex(ans)}"],
    )


@registers(home_loan_term_total)
def template_home_loan_term_total(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a house bought with a deposit and a loan:
    the term, then the total paid by a whole year (see
    ``content/problems/home_loan_term_total.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            f"A house costs {conv.money_text(p['price'], 0)}. The buyer pays a deposit"
            f" of "
            f"{conv.money_text(p['deposit'], 0)} and takes a loan for the rest at "
            f"{conv.num_text(p['rate'])}% p.a. compounded monthly. The loan is repaid"
            f" in "
            f"instalments of {conv.money_text(p['payment'], 0)} at the end of each"
            f" month, the "
            f"first one month after the loan is granted."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(HOME_LOAN_PARTS, conv), home_loan_term_total, p, detail
        ),
    )


def _loan_term(p: dict, conv: Conventions) -> PartText:
    loan, x = p["loan"], p["payment"]
    i = rf"\frac{{{conv.dec(p['rate'] / 100)}}}{{12}}"
    rest = Fraction(1) - Fraction(loan) * Fraction(str(p["rate"])) / (1200 * x)
    rest_tex = rf"\dfrac{{{rest.numerator}}}{{{rest.denominator}}}"
    months = conv.num_tex(f"{_half_up(p['months']):.2f}")
    years = conv.num_tex(f"{_half_up(p['years']):.2f}")
    return PartText(
        "How long, in years, will it take to pay off the loan? Give your answer "
        "correct to two decimal places.",
        [
            MemoLine(
                rf"P = {conv.money_tex(p['price'], 0)} -"
                rf" {conv.money_tex(p['deposit'], 0)} = "
                rf"{conv.money_tex(loan, 0)}",
                engine=1,
            ),
            # the substitution, by hand
            MemoLine(
                rf"{conv.money_tex(loan, 0)} = \dfrac{{{conv.money_tex(x, 0)}\left[1"
                rf" - \left(1 + {i}"
                rf"\right)^{{-n}}\right]}}{{{i}}}",
                hand=1,
            ),
            rf"\left(1 + {i}\right)^{{-n}} = 1 - \dfrac{{{conv.money_tex(loan, 0)}"
            rf" \times {i}}}"
            rf"{{{conv.money_tex(x, 0)}}} = {rest_tex}",
            # the use of logs by hand, the months graded
            MemoLine.of(
                Ticked(
                    rf"n = -\dfrac{{\log {rest_tex}}}{{\log\left(1 + {i}\right)}}",
                    hand=1,
                ),
                " = ",
                Ticked(rf"{months} \ \text{{months}}", engine=1),
            ),
            MemoLine(
                rf"\dfrac{{n}}{{12}} = \dfrac{{{months}}}{{12}} = {years} "
                r"\ \text{years}",
                engine=1,
            ),
        ],
    )


def _loan_total(p: dict, conv: Conventions) -> PartText:
    x, y = p["payment"], p["years_on"]
    return PartText(
        f"How much will the buyer have paid in total towards the house by the end of "
        f"{y} years after the loan is granted?",
        [
            # the instalments' count by hand, their sum graded
            MemoLine.of(
                Ticked(
                    rf"\text{{Instalments}} = {conv.money_tex(x, 0)} \times 12 \times"
                    rf" {y}",
                    hand=1,
                ),
                " = ",
                Ticked(conv.money_tex(p["paid"], 0), engine=1),
            ),
            MemoLine(
                rf"\text{{Total}} = {conv.money_tex(p['paid'], 0)} +"
                rf" {conv.money_tex(p['deposit'], 0)} = "
                rf"{conv.money_tex(p['total'], 0)}",
                engine=1,
            ),
        ],
    )


HOME_LOAN_PARTS = (
    PartSpec("term", _loan_term, default_marks=5),
    PartSpec("total", _loan_total, default_marks=3),
)


@registers(effective_rate)
def template_effective_rate(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    r, m = params["nominal_rate"], params["compounding"]
    i, ans = params["per_period_rate"], params["answer"]
    full = [
        r"1 + i_{\text{eff}} = \left(1 + \frac{i^{(m)}}{m}\right)^{m}",
        rf"i_{{\text{{eff}}}} = \left(1 + {conv.dec(i)}\right)^{{{m}}} - 1",
        MemoLine(rf"i_{{\text{{eff}}}} = {conv.num_tex(f'{ans:.2f}')}\%", engine=2),
    ]
    return ProblemCard(
        instruction=(
            f"An investment earns {conv.num_text(r)}% p.a. compounded {_COMP_WORD[m]}. "
            f"Calculate the annual effective interest rate (as a percentage, correct "
            f"to two decimal places)."
        ),
        display_math="",
        worked_steps=full if detail == "full" else [full[-1]],
    )


@registers(lump_plus_annuity)
def template_lump_plus_annuity(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p, x, r = params["principal"], params["deposit"], params["rate"]
    i, n_lump, n_ann = params["per_period_rate"], params["n_lump"], params["n_ann"]
    lump_fv, annuity_fv, ans = params["lump_fv"], params["annuity_fv"], params["answer"]
    lump_years, deposit_years = params["lump_years"], params["deposit_years"]
    defer_years = params["defer_years"]
    full = [
        rf"i = \frac{{{conv.num_tex(r)}\%}}{{12}} = {conv.dec(i)}",
        rf"\text{{lump: }} {conv.money_tex(p, 0)}(1 + {conv.dec(i)})^{{{n_lump}}} ="
        rf" {conv.money_tex(lump_fv)}",
        rf"\text{{deposits: }} {conv.money_tex(x)}\cdot"
        rf"\frac{{(1 + {conv.dec(i)})^{{{n_ann}}} - 1}}{{{conv.dec(i)}}} ="
        rf" {conv.money_tex(annuity_fv)}",
        MemoLine(
            rf"\text{{total}} = {conv.money_tex(lump_fv)} +"
            rf" {conv.money_tex(annuity_fv)} = {conv.money_tex(ans)}",
            engine=6,
        ),
    ]
    return ProblemCard(
        instruction=(
            f"{conv.money_text(p, 0)} is invested at {conv.num_text(r)}% p.a."
            f" compounded monthly. "
            f"After {defer_years} year(s), monthly deposits of {conv.money_text(x)}"
            f" begin and "
            f"continue for {deposit_years} year(s), the last made on the valuation "
            f"date. Calculate the total in the account immediately after the final "
            f"deposit, {lump_years} years after the initial investment."
        ),
        display_math="",
        worked_steps=full if detail == "full" else [full[-1]],
    )


# ── finance / annuities: depreciation templates ─────────────────────────────────


@registers(depreciation_amount)
def template_depreciation_amount(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p, r, n = params["book_price"], params["rate"], params["years"]
    model, ans = params["model"], params["answer"]
    if model == "straight_line":
        word = "straight-line"
        sub = rf"A = {conv.money_tex(p, 0)}(1 - {conv.dec(r / 100)}\times {n})"
        formula = r"A = P(1 - i\cdot n)"
    else:
        word = "reducing-balance"
        sub = rf"A = {conv.money_tex(p, 0)}(1 - {conv.dec(r / 100)})^{{{n}}}"
        formula = r"A = P(1 - i)^{n}"
    full = [formula, sub, MemoLine(rf"A = {conv.money_tex(ans)}", engine=2)]
    return ProblemCard(
        instruction=(
            f"A {conv.money_text(p, 0)} asset depreciates at {conv.num_text(r)}% p.a."
            f" on a {word} basis. "
            f"Determine its book value after {n} years."
        ),
        display_math="",
        worked_steps=full if detail == "full" else [rf"{sub} = {conv.money_tex(ans)}"],
    )


@registers(depreciation_rate)
def template_depreciation_rate(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p, a, n, ans = (
        params["book_price"],
        params["book_value"],
        params["years"],
        params["answer"],
    )
    full = [
        r"A = P(1 - i\cdot n)",
        rf"{conv.money_tex(a)} = {conv.money_tex(p, 0)}(1 - i\times {n})",
        MemoLine(
            rf"i = \frac{{1 - A/P}}{{{n}}} \;\Rightarrow\; r = {conv.num_tex(ans)}\%",
            engine=2,
        ),
    ]
    return ProblemCard(
        instruction=(
            f"A {conv.money_text(p, 0)} asset depreciates on a straight-line basis to "
            f"{conv.money_text(a)} after {n} years. Determine the annual depreciation"
            f" rate."
        ),
        display_math="",
        worked_steps=full if detail == "full" else [rf"r = {conv.num_tex(ans)}\%"],
    )


def _frac_tex(q) -> str:
    return rf"\tfrac{{{q.numerator}}}{{{q.denominator}}}"


@registers(depreciation_rate_ratio)
def template_depreciation_rate_ratio(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    k, n, ans = params["remaining"], params["years"], params["answer"]
    lost = 1 - k
    if params["given_as"] == "lost":
        given = f"loses ${_frac_tex(lost)}$ of its purchase price over {n} years"
        setup = rf"A = P - {_frac_tex(lost)}P = {_frac_tex(k)}P"
    elif k == Fraction(1, 2):
        given = f"halves in value over {n} years"
        setup = r"A = \tfrac{1}{2}P"
    else:
        given = f"is worth ${_frac_tex(k)}$ of its purchase price after {n} years"
        setup = rf"A = {_frac_tex(k)}P"
    full = [
        setup,
        rf"{_frac_tex(k)}P = P(1 - i\times {n})",
        MemoLine(
            rf"i = \frac{{1 - {_frac_tex(k)}}}{{{n}}} \;\Rightarrow\; "
            rf"r = {conv.num_tex(ans)}\%",
            engine=2,
        ),
    ]
    return ProblemCard(
        instruction=(
            f"An asset depreciating on a straight-line basis {given}. "
            "Determine the annual depreciation rate."
        ),
        display_math="",
        worked_steps=full if detail == "full" else [rf"r = {conv.num_tex(ans)}\%"],
    )


@registers(depreciation_to_zero)
def template_depreciation_to_zero(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    p, r, ans = params["book_price"], params["rate"], params["answer"]
    # 100/r exactly when it ends (8, 12,5); a repeating one is cut and dotted
    # (6,66…), as the other finance memos carry a calculator value. Only a
    # fraction of a year is rounded up: 100/10 is 10 years, nothing to round
    years = sympy.Rational(100) / sympy.Rational(str(r))
    ends = set(sympy.factorint(years.q)) <= {2, 5}
    shown = conv.num_tex(Decimal(years.p) / years.q) if ends else _dots(years, 2, conv)
    rounding = "" if years.is_integer else " (round up)"
    full = [
        r"A = P(1 - i\cdot n) = 0",
        rf"n = \frac{{1}}{{i}} = \frac{{100}}{{{conv.num_tex(r)}}} = {shown}",
        MemoLine(rf"n = {ans}\ \text{{years{rounding}}}", engine=2),
    ]
    return ProblemCard(
        instruction=(
            f"A {conv.money_text(p, 0)} asset depreciates at {conv.num_text(r)}% p.a."
            f" on a straight-line "
            f"basis. After how many years is its book value zero?"
        ),
        display_math="",
        worked_steps=full if detail == "full" else [full[-1]],
    )


def _dots(x, places: int, conv: Conventions) -> str:
    r"""A worked value cut (not rounded) to ``places`` decimals and trailed by
    dots, as a memo carries a calculator value forward: ``1{,}04429\ldots``.
    A value that ends within the places is printed whole."""
    digits = Decimal(str(sympy.N(x, 40)))
    cut = digits.quantize(Decimal(1).scaleb(-places), ROUND_DOWN)
    body = f"{cut:f}".replace(".", conv.decimal_tex)
    return body if cut == digits else rf"{body}\ldots"


def _rate1(rate, conv: Conventions) -> str:
    """A rate to one decimal place: ``8{,}7``, ``10{,}0``."""
    return conv.num_tex(f"{float(rate):.1f}")


@registers(monthly_growth_rate)
def template_monthly_growth_rate(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P1 6.1: a deposit grown over some
    months, then r and the effective rate (see
    ``content/problems/monthly_growth_rate.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            f"A deposit of {conv.money_text(p['principal'], 0)} grows to "
            f"{conv.money_text(float(p['amount']))} in {p['months']} months. Interest"
            f" is "
            r"earned at $r\%$ p.a., compounded monthly."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(MONTHLY_GROWTH_RATE_PARTS, conv),
            monthly_growth_rate,
            params,
            detail,
        ),
    )


_PER_MONTH = r"\left(1 + \frac{r}{1200}\right)"


def _monthly_growth_rate_rate(p: dict, conv: Conventions) -> PartText:
    n, big_p, a = p["months"], p["principal"], float(p["amount"])
    return PartText(
        r"Calculate $r$, correct to one decimal place.",
        [
            rf"A = P{_PER_MONTH}^{{n}}",
            MemoLine(
                rf"{conv.money_tex(a)} ="
                rf" {conv.money_tex(big_p, 0)}{_PER_MONTH}^{{{n}}}",
                hand=1,
            ),
            rf"{_PER_MONTH}^{{{n}}} ="
            rf" \frac{{{conv.money_tex(a)}}}{{{conv.money_tex(big_p, 0)}}} = "
            rf"{_dots(p['factor'], 5, conv)}",
            MemoLine(rf"1 + \frac{{r}}{{1200}} = {_dots(1 + p['i'], 5, conv)}", hand=1),
            rf"r = 1200 \times {_dots(p['i'], 5, conv)} ="
            rf" {_dots(p['rate_exact'], 2, conv)}",
            MemoLine(rf"r = {_rate1(p['rate'], conv)}\%", engine=1),
        ],
    )


def _monthly_growth_rate_effective(p: dict, conv: Conventions) -> PartText:
    rate = _rate1(p["rate"], conv)
    return PartText(
        "Use $r$, correct to one decimal place, to calculate the effective annual "
        "interest rate, correct to two decimal places.",
        [
            rf"1 + i_{{\text{{eff}}}} = {_PER_MONTH}^{{12}}",
            MemoLine(
                rf"1 + i_{{\text{{eff}}}} = "
                rf"\left(1 + \frac{{{rate}}}{{1200}}\right)^{{12}}"
                rf" = {_dots(1 + p['effective'] / 100, 5, conv)}",
                hand=1,
            ),
            MemoLine(
                rf"i_{{\text{{eff}}}} = {_rate2(p['effective'], conv)}\%", engine=1
            ),
        ],
    )


MONTHLY_GROWTH_RATE_PARTS = (
    PartSpec("rate", _monthly_growth_rate_rate, default_marks=3),
    PartSpec("effective", _monthly_growth_rate_effective, default_marks=2),
)


_MONTH_NAMES = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def _lx_date(p: dict, after: int) -> str:
    """The 1st of the month ``after`` months past the loan's start."""
    m = p["start_month"] - 1 + after
    return f"1 {_MONTH_NAMES[m % 12]} {p['start_year'] + m // 12}"


@registers(loan_extra_payment)
def template_loan_extra_payment(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a loan, its interest, and an extra payment
    that clears it sooner (see ``content/problems/loan_extra_payment.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            f"A loan of {conv.money_text(p['loan'], 0)} is granted on {_lx_date(p, 0)}"
            f" at "
            f"{conv.num_text(p['rate'])}% p.a. compounded monthly. It is to be repaid"
            f" over "
            f"{p['years']} years in monthly instalments of"
            f" {conv.money_text(p['instalment'])}, "
            f"the first on {_lx_date(p, 1)}."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(LOAN_EXTRA_PAYMENT_PARTS, conv), loan_extra_payment, p, detail
        ),
    )


def _lx_total_interest(p: dict, conv: Conventions) -> PartText:
    return PartText(
        f"Calculate the total interest paid over the {p['years']} years.",
        [
            MemoLine(
                rf"\text{{Total paid}} = {conv.money_tex(p['instalment'])} \times "
                rf"{p['months']} = {conv.money_tex(p['paid'])}",
                engine=1,
            ),
            MemoLine(
                rf"\text{{Interest}} = {conv.money_tex(p['paid'])} -"
                rf" {conv.money_tex(p['loan'], 0)} = "
                rf"{conv.money_tex(p['interest'])}",
                engine=1,
            ),
        ],
    )


def _lx_annuity(x: str, i: str, n) -> str:
    return rf"\dfrac{{{x}\left[1 - \left(1 + {i}\right)^{{-{n}}}\right]}}{{{i}}}"


def _lx_months_earlier(p: dict, conv: Conventions) -> PartText:
    x = conv.money_tex(p["instalment"])
    i = rf"\frac{{{conv.dec(p['rate'] / 100)}}}{{12}}"
    k, left = p["k"], p["left"]
    paid_with = conv.money_text(p["instalment"] + p["extra"])
    n = conv.num_tex(f"{_half_up(p['n']):.2f}")
    return PartText(
        f"On {_lx_date(p, k)} the borrower pays {paid_with}: the instalment due "
        f"plus an extra {conv.money_text(p['extra'], 0)}. After that the instalments"
        f" carry "
        "on as before. How many months earlier will the loan be paid off?",
        [
            # n by hand; then i and the substitution by hand, the balance graded
            MemoLine(
                rf"\text{{Instalments paid by {_lx_date(p, k)}: }} {k}, "
                rf"\text{{ so }} {p['months']} - {k} = {left} \text{{ remain}}",
                hand=1,
            ),
            MemoLine.of(
                Ticked(rf"\text{{Balance}} = {_lx_annuity(x, i, left)}", hand=2),
                " = ",
                Ticked(conv.money_tex(p["owed"]), engine=1),
            ),
            MemoLine(
                rf"{conv.money_tex(p['owed'])} - {conv.money_tex(p['extra'], 0)} ="
                rf" {conv.money_tex(p['reduced'])}",
                engine=1,
            ),
            MemoLine(
                rf"{conv.money_tex(p['reduced'])} = {_lx_annuity(x, i, 'n')}", hand=1
            ),
            rf"n = -\dfrac{{\log\left(1 - \dfrac{{{conv.money_tex(p['reduced'])}"
            rf" \times {i}}}"
            rf"{{{x}}}\right)}}{{\log\left(1 + {i}\right)}} = {n}",
            MemoLine(
                rf"\text{{{p['payments']} more payments, the last a smaller one: }} "
                rf"{left} - {p['payments']} = {p['earlier']} \text{{ months earlier}}",
                engine=1,
            ),
        ],
    )


LOAN_EXTRA_PAYMENT_PARTS = (
    PartSpec("total_interest", _lx_total_interest, default_marks=2),
    PartSpec("months_earlier", _lx_months_earlier, default_marks=7),
)


def _ld_end_of(p: dict, after: int) -> str:
    """The end of the month ``after`` months past the loan's month."""
    m = p["start_month"] - 1 + after
    return f"the end of {_MONTH_NAMES[m % 12]} {p['start_year'] + m // 12}"


def _ld_i(p: dict, conv: Conventions) -> str:
    return rf"\frac{{{conv.dec(p['rate'] / 100)}}}{{12}}"


@registers(loan_deferred_final_payment)
def template_loan_deferred_final_payment(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a loan whose first payments are missed: the
    months to the final payment, then the final payment (see
    ``content/problems/loan_deferred_final_payment.py``)."""
    p = params
    d = p["missed"]
    missed = "payment" if d == 1 else f"{d} monthly payments"
    return ProblemCard(
        instruction=(
            f"A loan of {conv.money_text(p['loan'], 0)} is granted at"
            f" {_ld_end_of(p, 0)} at "
            f"{conv.num_text(p['rate'])}% p.a. compounded monthly. The borrower misses"
            f" the "
            f"first {missed}, makes the first repayment of "
            f"{conv.money_text(p['payment'], 0)} at {_ld_end_of(p, d + 1)}, and then"
            f" pays "
            f"{conv.money_text(p['payment'], 0)} at the end of every month until the"
            f" loan "
            "is settled."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(LOAN_DEFERRED_FINAL_PAYMENT_PARTS, conv),
            loan_deferred_final_payment,
            p,
            detail,
        ),
    )


def _ld_months(p: dict, conv: Conventions) -> PartText:
    x, i, a = (
        conv.money_tex(p["payment"], 0),
        _ld_i(p, conv),
        conv.money_tex(p["grown"]),
    )
    n = conv.num_tex(f"{_half_up(p['n']):.2f}")
    return PartText(
        "How many months after the loan is granted will the final payment be made?",
        [
            MemoLine(
                rf"A = {conv.money_tex(p['loan'], 0)}\left(1 +"
                rf" {i}\right)^{{{p['missed']}}} "
                rf"= {a}",
                engine=1,
            ),
            MemoLine(rf"{a} = {_lx_annuity(x, i, 'n')}", hand=1),  # substitution
            # the use of logs by hand, n graded
            MemoLine.of(
                Ticked(
                    rf"n = -\dfrac{{\log\left(1 - \dfrac{{{a} \times {i}}}{{{x}}}"
                    rf"\right)}}{{\log\left(1 + {i}\right)}}",
                    hand=1,
                ),
                " = ",
                Ticked(n, engine=1),
            ),
            MemoLine(
                rf"\text{{{p['full']} full payments and a smaller one: }} "
                rf"{p['missed']} + {p['payments']} = {p['months']} \text{{ months}}",
                engine=1,
            ),
        ],
    )


def _ld_final(p: dict, conv: Conventions) -> PartText:
    x, i, left = (
        conv.money_tex(p["payment"], 0),
        _ld_i(p, conv),
        conv.money_tex(p["left"]),
    )
    part = _dots(p["part"], 4, conv)
    return PartText(
        "Calculate the amount of the final payment.",
        [
            MemoLine(rf"n - {p['full']} = {part}", engine=1),
            # the substitution by hand, the balance graded
            MemoLine.of(
                Ticked(
                    rf"\text{{Owed after {p['full']} payments}} = "
                    rf"{_lx_annuity(x, i, part)}",
                    hand=1,
                ),
                " = ",
                Ticked(left, engine=1),
            ),
            MemoLine(
                rf"\text{{Final payment}} = {left} \times \left(1 + {i}\right) = "
                rf"{conv.money_tex(p['final'])}",
                engine=1,
            ),
        ],
    )


LOAN_DEFERRED_FINAL_PAYMENT_PARTS = (
    PartSpec("months", _ld_months, default_marks=5),
    PartSpec("final", _ld_final, default_marks=4),
)


@registers(interest_simple_compound)
def template_interest_simple_compound(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for Cambridge 0580 2025 Specimen P4 14: an
    amount in two equal halves, one at simple and one at compound interest; (a)
    the values after n years, the percentage increase, the years for the compound
    half to pass a target; (b) the rate of a separate compound investment (see
    ``content/problems/interest_simple_compound.py``)."""
    p = params
    half = p["half"]
    return ProblemCard(
        instruction=(
            f"An amount of {conv.money_text(2 * half, 0)} is invested in two equal "
            f"halves. One {conv.money_text(half, 0)} earns simple interest at "
            f"{_isc_rate_text(p['s'], conv)}% per year and the other "
            f"{conv.money_text(half, 0)} earns compound interest at "
            f"{_isc_rate_text(p['c'], conv)}% per year."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(INTEREST_SIMPLE_COMPOUND_PARTS, conv),
            interest_simple_compound,
            params,
            detail,
        ),
    )


_ISC_CENTS = ("dp", 2)
_ISC_SF3 = ("sf", 3)
_ISC_PCT = r"\%"


def _isc_rate_text(rate: sympy.Rational, conv: Conventions) -> str:
    """A rate in prose: ``2.5`` (``2,5`` for NSC)."""
    return conv.num_text(_dec_exact(rate, CAMBRIDGE))


def _isc_money(x: sympy.Rational, conv: Conventions) -> str:
    """An amount exact to the cent in math: whole dollars bare (``$2400``), else
    to the cent (``$2450.50``)."""
    return conv.money_tex(float(x), 0 if x == int(x) else 2)


def _isc_calc_money(x: sympy.Expr, conv: Conventions) -> str:
    r"""A calculator amount: unrounded, then to the cent (``2343.3188\ldots =
    $2343.32``); once where the two agree."""
    longer = _calc_long(x, _ISC_CENTS, conv)
    cents = sympy.Rational(rounded_text(x, _ISC_CENTS))
    shown = conv.money_tex(float(cents))
    if longer == _dec_exact(cents, conv):
        return shown
    return f"{conv.currency_tex}{longer} = {shown}"


def _isc_factor(rate: sympy.Rational, conv: Conventions) -> str:
    """The yearly multiplier 1 + rate/100, exactly: ``1.025``."""
    return _dec_exact(1 + rate / 100, conv)


def _interest_simple_compound_values(p: dict, *, conv: Conventions) -> PartText:
    half, n = p["half"], p["n"]
    return PartText(
        f"Find the value of each investment after {n} years.",
        [
            MemoLine(
                rf"\text{{simple interest}} = \frac{{{half} \times "
                rf"{_dec_exact(p['s'], conv)} \times {n}}}{{100}}"
                rf" = {_isc_money(p['interest'], conv)}",
                engine=2,
            ),
            MemoLine(
                rf"\text{{simple interest investment}} = {half} + "
                rf"{_dec_exact(p['interest'], conv)}"
                rf" = {_isc_money(p['simple_value'], conv)}",
                engine=1,
            ),
            MemoLine(
                rf"\text{{compound interest investment}} = {half} \times "
                rf"{_isc_factor(p['c'], conv)}^{{{n}}}"
                rf" = {_isc_calc_money(p['compound_value'], conv)}",
                engine=2,
            ),
        ],
    )


def _interest_simple_compound_increase(p: dict, *, conv: Conventions) -> PartText:
    half = p["half"]
    compound_interest = p["compound_value"] - half
    total = p["interest"] + compound_interest
    total_long = _calc_long(total, _ISC_CENTS, conv)
    increase = _calc_value(p["increase"], _ISC_SF3, conv, _ISC_PCT)
    return PartText(
        f"Find the percentage increase in the whole {conv.money_text(2 * half, 0)}"
        f" after {p['n']} years.",
        [
            rf"\text{{total interest}} = {_dec_exact(p['interest'], conv)} + "
            rf"{_calc_long(compound_interest, _ISC_CENTS, conv)} = {total_long}",
            MemoLine(
                rf"\text{{percentage increase}} = \frac{{{total_long}}}{{{2 * half}}}"
                rf" \times 100 = {increase}",
                engine=2,
            ),
        ],
    )


def _interest_simple_compound_years(p: dict, *, conv: Conventions) -> PartText:
    half, years, target = p["half"], p["years"], p["target"]
    factor = 1 + p["c"] / 100
    shown = _isc_factor(p["c"], conv)

    def trial(k: int, sign: str) -> str:
        value = half * factor**k
        return (
            rf"{half} \times {shown}^{{{k}}} = {_calc_long(value, _ISC_CENTS, conv)}"
            rf" {sign} {target}"
        )

    return PartText(
        "Find the least whole number of years after which the compound interest "
        f"investment is worth more than {conv.money_text(target, 0)}.",
        [
            trial(years - 1, conv.le),
            trial(years, ">"),
            MemoLine(rf"{years} \text{{ years}}", engine=3),
        ],
    )


def _interest_simple_compound_rate(p: dict, *, conv: Conventions) -> PartText:
    bp, by, ba = p["b_principal"], p["b_years"], p["b_amount"]
    factor = 1 + p["rate"] / 100
    return PartText(
        f"A separate investment of {conv.money_text(bp, 0)} earns compound interest"
        f" at $r$% per year. After {by} years it is worth "
        f"{conv.money_text(ba, 0)}. Find $r$.",
        [
            rf"{bp}\left(1 + \frac{{r}}{{100}}\right)^{{{by}}} = {ba}",
            rf"1 + \frac{{r}}{{100}} = \sqrt[{by}]{{\frac{{{ba}}}{{{bp}}}}}"
            rf" = {_calc_long(factor, ('dp', 4), conv)}",
            MemoLine(rf"r = {_calc_value(p['rate'], _ISC_SF3, conv)}", engine=3),
        ],
    )


INTEREST_SIMPLE_COMPOUND_PARTS = (
    PartSpec("values", _interest_simple_compound_values, default_marks=5),
    PartSpec("increase", _interest_simple_compound_increase, default_marks=2),
    PartSpec("years", _interest_simple_compound_years, default_marks=3),
    PartSpec("rate", _interest_simple_compound_rate, default_marks=3),
)
