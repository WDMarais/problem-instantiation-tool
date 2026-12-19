"""In-scope predicates (F1) for the problems in
``content.problems.venn_totals_independence``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.venn_totals_independence import venn_totals_independence
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(venn_totals_independence)
def venn_totals_independence_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: everyone in at least one of three sets, each set's total, the
    three "these two only" counts and one set's "only" count. The tutee fills the
    Venn diagram, finds P(at least two), and tests a pair for independence. In
    scope when the seven regions solve uniquely from those counts (a linear
    system handed to SymPy here) to whole numbers, none negative and not all 0;
    and the stored centre, only regions, counts, P(X)·P(Y), P(X and Y) and
    verdict agree with that solution — independently of the generator."""
    g = instance.params
    key, pair = g["key"], g["pair"]
    if key not in ("a", "b", "c") or pair not in ("ab", "ac", "bc"):
        return [f"key {key!r} or pair {pair!r} is not a set or a pair of sets"]
    names = ("a", "b", "c", "ab", "ac", "bc", "abc")
    r = dict(zip(names, sympy.symbols("r_a r_b r_c r_ab r_ac r_bc r_abc")))

    def in_set(s: str, values: dict):
        return sum(v for n, v in values.items() if s in n)

    equations = [sympy.Eq(in_set(s, r), g[f"n_{s}"]) for s in "abc"]
    equations += [sympy.Eq(r[q], g[f"{q}_only"]) for q in ("ab", "ac", "bc")]
    equations.append(sympy.Eq(r[key], g[f"{key}_only"]))
    solved = sympy.solve(equations, list(r.values()), dict=True)
    if len(solved) != 1 or len(solved[0]) != 7:
        return ["the counts do not fix the seven regions"]
    region = {n: solved[0][v] for n, v in r.items()}
    if any(not v.is_Integer or v < 0 for v in region.values()):
        return [f"a region is not a whole number of at least 0: {region}"]
    total = sum(region.values())
    if total == 0:
        return ["nobody is in any set"]
    x, y = pair
    product = sympy.Rational(in_set(x, region), total) * sympy.Rational(
        in_set(y, region), total
    )
    both = sympy.Rational(region[pair] + region["abc"], total)
    want = {
        "abc": region["abc"],
        "onlys": (region["a"], region["b"], region["c"]),
        "n_two": region["ab"] + region["ac"] + region["bc"] + region["abc"],
        "n_total": total,
        "product": product,
        "p_xy": both,
        "verdict": "independent" if both == product else "not_independent",
    }
    return [f"{k} = {g[k]!r}, not {v!r}" for k, v in want.items() if g[k] != v]
