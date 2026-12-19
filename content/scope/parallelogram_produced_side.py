"""In-scope predicates (F1) for the problems in
``content.problems.parallelogram_produced_side``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math
from fractions import Fraction

from content.problems.parallelogram_produced_side import parallelogram_produced_side
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(parallelogram_produced_side)
def parallelogram_produced_side_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a parallelogram ABCD with AD produced to E, EB crossing DC at F,
    AB, EB and the ratio AD : DE (or AD : AE). The tutee finds FB or EF by the
    prop theorem (DF ∥ AB), proves △EDF ||| △EAB, and finds DF from it, then FC
    with DC = AB. In scope when the ratio is in lowest terms, both lengths solved
    from the printed numbers are positive wholes that are the answers, and the
    drawing is that figure: ABCD a parallelogram, E on AD produced at the printed
    ratio, F on both DC and EB, the drawn EB : AB the printed one, and room for
    the letters (DF and FC at least 0,2 of AB, AD 0,35, DE 0,3, AE at most 2 AB)
    — checked from the drawn points alone, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    m, n, ab, eb = p["m"], p["n"], p["ab"], p["eb"]
    if not all(isinstance(x, int) and x > 0 for x in (m, n, ab, eb)):
        return [f"m, n, AB, EB = {m!r}, {n!r}, {ab!r}, {eb!r} are not positive wholes"]
    named = (
        p["ratio_form"] in ("DE", "AE")
        and p["prop_ask"] in ("FB", "EF")
        and p["length_ask"] in ("FC", "DF")
    )
    if not named:
        return ["the ratio form or a length asked is not a named one"]
    lab = p["labels"]
    letters = [lab[k] for k in ("A", "B", "C", "D", "E", "F")]
    if len(set(letters)) != 6 or "I" in letters:
        reasons.append(f"the letters {lab!r} are not six distinct point letters")
    if math.gcd(m, n) != 1:
        reasons.append(f"the ratio {m} : {n} is not in lowest terms")
    # DF ∥ AB in △EAB: FB/EB = AD/AE, EF/EB = DE/AE; DF/AB = ED/EA (||| △s)
    ae = m + n
    on_eb = {"FB": Fraction(eb * m, ae), "EF": Fraction(eb * n, ae)}
    df = Fraction(ab * n, ae)
    on_dc = {"DF": df, "FC": ab - df}
    for name, want, key in (
        (p["prop_ask"], on_eb[p["prop_ask"]], "answer_prop"),
        (p["length_ask"], on_dc[p["length_ask"]], "answer_length"),
    ):
        if want.denominator != 1 or want <= 0:
            reasons.append(f"{name} solves to {want}, not one positive whole value")
        elif p[key] != want:
            reasons.append(f"the answer {p[key]} is not the solved {name} = {want}")
    pt = {k: (float(x), float(y)) for k, (x, y) in p["pts"].items()}
    a, b, c, d, e, f = (pt[k] for k in ("A", "B", "C", "D", "E", "F"))
    unit = math.dist(a, b)
    if not (
        math.isclose(a[0] + c[0], b[0] + d[0], abs_tol=1e-9 * unit)
        and math.isclose(a[1] + c[1], b[1] + d[1], abs_tol=1e-9 * unit)
    ):
        reasons.append("ABCD is not a parallelogram")
    ad, de, a_e = math.dist(a, d), math.dist(d, e), math.dist(a, e)
    if not math.isclose(ad + de, a_e, rel_tol=1e-9):
        reasons.append("E is not on AD produced")
    elif not math.isclose(ad / de, m / n, rel_tol=1e-9):
        reasons.append(f"the drawn AD : DE is not the printed {m} : {n}")
    dc, eb_drawn = math.dist(d, c), math.dist(e, b)
    df_d, fc_d = math.dist(d, f), math.dist(f, c)
    if not math.isclose(df_d + fc_d, dc, rel_tol=1e-9):
        reasons.append("F is not on DC")
    if not math.isclose(math.dist(e, f) + math.dist(f, b), eb_drawn, rel_tol=1e-9):
        reasons.append("F is not on EB")
    if not math.isclose(eb_drawn / unit, eb / ab, rel_tol=1e-9):
        reasons.append(f"the drawn EB : AB is not the printed {eb} : {ab}")
    roomy = (
        min(df_d, fc_d) >= 0.2 * unit - 1e-9
        and ad >= 0.35 * unit - 1e-9
        and de >= 0.3 * unit - 1e-9
        and a_e <= 2.0 * unit + 1e-9
    )
    if not roomy:
        reasons.append("the drawn figure leaves no label room at D, E or F")
    return reasons
