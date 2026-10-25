"""
Trigonometry — ``reduce_to_compound_ratio`` (2026 May/June P2 6.1): a sum of two
products of ratios at angles past 90°, which reduce to a compound-angle expansion
in a special angle α and a non-special β; then, given that the expression is p, a
double angle of α ± β in terms of p.

    6.1.1  without a calculator, simplify to a single trigonometric ratio  (5)
    6.1.2  hence, if the expression is p, determine sin 2θ or cos 2θ        (3)

**The method.** Each of the four factors is f(φ) with φ = 180° ± r or 360° ± r,
r ∈ {α, β}; reducing it gives ±f(r). The reduced products are the expansion of
f(α ± β):

    cos(α ± β) = cos α cos β ∓ sin α sin β
    sin(α ± β) = sin α cos β ± cos α sin β

so the expression is f(θ) with θ = α ± β. In 6.1.2, f(θ) = p with θ acute: the
other ratio is √(1 − p²) (the triangle with hypotenuse 1), and

    sin 2θ = 2 sin θ cos θ = 2p√(1 − p²)
    cos 2θ = 2cos²θ − 1 = 2p² − 1      (f = cos)
           = 1 − 2sin²θ = 1 − 2p²      (f = sin)

The source's is cos 30° cos 5° − sin 30° sin 5° = cos 35°, then sin 70°.

**The draw.** f and the sign of the expansion; α ∈ {30°, 45°, 60°}; β a multiple
of 5° that is not a multiple of 15° (so θ is not special and p is a genuine
unknown) below 45°, with θ strictly between 0° and 90° (6.1.2's triangle needs θ
acute). Each factor's reduction is drawn from the four; the first product's two
reductions must leave it positive (so the answer is f(θ), not −f(θ)), and the
printed sign between the products is whatever makes the second product's net sign
the expansion's. The factors of each product are printed in either order.

Engine-graded: the single ratio (1 of 6.1.1's 5, exact form) and the expression in
p (2 of 6.1.2's 3). The reductions and the expansion are hand-marked lines.

Anchor: 2026 May/June P2 Q6.1 (5 + 3).
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

P = sympy.Symbol("p")
_ALPHAS = (30, 45, 60)
_BETAS = tuple(b for b in range(5, 45, 5) if b % 15)  # 5, 10, 20, 25, 35, 40
_SHIFTS = ("180-", "180+", "360-", "360+")

# The sign a reduction leaves: f(180° ± r) and f(360° ± r) are ±f(r).
_SIGN = {
    ("sin", "180-"): 1,
    ("sin", "180+"): -1,
    ("sin", "360-"): -1,
    ("sin", "360+"): 1,
    ("cos", "180-"): -1,
    ("cos", "180+"): -1,
    ("cos", "360-"): 1,
    ("cos", "360+"): 1,
}


def _expansion(f: str, op: int) -> tuple[tuple[str, str], tuple[str, str], int]:
    """f(α ± β) as (fα, fβ) and (fα, fβ) for its two products, and the sign
    between them."""
    if f == "cos":
        return ("cos", "cos"), ("sin", "sin"), -op
    return ("sin", "cos"), ("cos", "sin"), op


def _phi(shift: str, r: int) -> int:
    base, sign = int(shift[:3]), (1 if shift[3] == "+" else -1)
    return base + sign * r


def _factor(fn: str, r: int, rng: random.Random, shift: str | None = None) -> dict:
    shift = shift or rng.choice(_SHIFTS)
    return {"fn": fn, "r": r, "shift": shift, "phi": _phi(shift, r)}


def _product(fns, alpha, beta, rng, *, positive: bool) -> list[dict]:
    """The two factors of one product, α's first; ``positive`` keeps redrawing
    until their reductions leave it positive."""
    while True:
        pair = [_factor(fns[0], alpha, rng), _factor(fns[1], beta, rng)]
        if not positive or _net(pair) > 0:
            return pair


def _net(pair: list[dict]) -> int:
    return (
        _SIGN[pair[0]["fn"], pair[0]["shift"]] * _SIGN[pair[1]["fn"], pair[1]["shift"]]
    )


def _ratio_latex(fn: str, deg: int, sign: int = 1) -> str:
    return rf"{'-' if sign < 0 else ''}\{fn} {deg}^\circ"


def _gen(rng: random.Random) -> dict:
    f = rng.choice(("cos", "sin"))
    op = rng.choice((1, -1))
    alpha = rng.choice(_ALPHAS)
    beta = rng.choice([b for b in _BETAS if 0 < alpha + op * b < 90])
    theta = alpha + op * beta
    fns1, fns2, between = _expansion(f, op)
    first = _product(fns1, alpha, beta, rng, positive=True)
    second = _product(fns2, alpha, beta, rng, positive=False)
    printed_sign = between * _net(second)
    # either order within each product, as printed
    shown1 = first if rng.random() < 0.5 else first[::-1]
    shown2 = second if rng.random() < 0.5 else second[::-1]

    def prod(pair):
        return r".".join(rf"\{x['fn']} {x['phi']}^\circ" for x in pair)

    expr_latex = f"{prod(shown1)}{'+' if printed_sign > 0 else '-'}{prod(shown2)}"
    reductions = [
        rf"\{x['fn']} {x['phi']}^\circ="
        + _ratio_latex(x["fn"], x["r"], _SIGN[x["fn"], x["shift"]])
        for x in shown1 + shown2
    ]

    def reduced(pair):
        parts = []
        for x in pair:
            s = _ratio_latex(x["fn"], x["r"], _SIGN[x["fn"], x["shift"]])
            parts.append(f"({s})" if s.startswith("-") else s)
        return r".".join(parts)

    sym = "+" if op > 0 else "-"
    standard = (
        rf"\{fns1[0]} {alpha}^\circ\{fns1[1]} {beta}^\circ"
        rf"{'+' if between > 0 else '-'}\{fns2[0]} {alpha}^\circ\{fns2[1]} {beta}^\circ"
    )
    reduce_steps = [
        r",\quad ".join(reductions[:2]),
        r",\quad ".join(reductions[2:]),
        rf"\text{{so the expression}}={reduced(shown1)}"
        rf"{'+' if printed_sign > 0 else '-'}{reduced(shown2)}",
        rf"={standard}",
        rf"=\{f}({alpha}^\circ{sym}{beta}^\circ)=\{f} {theta}^\circ",
    ]

    target = rng.choice(("sin", "cos"))
    other = "sin" if f == "cos" else "cos"
    root = sympy.sqrt(1 - P**2)
    if target == "sin":
        answer_hence = 2 * P * root
        hence_steps = [
            rf"\{f} {theta}^\circ=p,\ {theta}^\circ\text{{ acute}}"
            rf"\ \Rightarrow\ \{other} {theta}^\circ=\sqrt{{1-p^2}}"
            r"\quad\text{(the triangle with hypotenuse }1\text{)}",
            rf"\sin {2 * theta}^\circ=2\sin {theta}^\circ\cos {theta}^\circ",
            r"=2p\sqrt{1-p^2}",
        ]
    elif f == "cos":
        answer_hence = 2 * P**2 - 1
        hence_steps = [
            rf"\cos {2 * theta}^\circ=2\cos^2 {theta}^\circ-1",
            r"=2p^2-1",
        ]
    else:
        answer_hence = 1 - 2 * P**2
        hence_steps = [
            rf"\cos {2 * theta}^\circ=1-2\sin^2 {theta}^\circ",
            r"=1-2p^2",
        ]

    fn = sympy.cos if f == "cos" else sympy.sin
    return {
        "f": f,
        "op": op,
        "alpha": alpha,
        "beta": beta,
        "theta": theta,
        "factors": tuple(
            (x["fn"], x["phi"]) for x in shown1 + shown2
        ),  # as printed, the first product's two then the second's
        "printed_sign": printed_sign,
        "expr_latex": expr_latex,
        "reduce_steps": tuple(reduce_steps),
        "answer_reduce": fn(sympy.pi * theta / 180),
        "answer_reduce_latex": rf"\{f} {theta}^\circ",
        "target": target,
        "target_latex": rf"\{target} {2 * theta}^\circ",
        "answer_hence": answer_hence,
        "hence_steps": tuple(hence_steps),
        "variant": f"rcr:{f}:{op}:{target}",
    }


reduce_to_compound_ratio = Problem(
    id="reduce_to_compound_ratio",
    type_id="reduce_to_compound_ratio",
    name="Reduce to a compound-angle expansion, hence a double angle in terms of p",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_reduce",
            "part": "reduce",
            "require_exact_form": True,
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 2,
            "param_key": "answer_hence",
            "part": "hence",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="6.1", marks=8),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry

    engine = Engine(
        registry=InMemoryRegistry(
            {reduce_to_compound_ratio.id: reduce_to_compound_ratio}
        )
    )
    for seed in range(8):
        p = engine.instantiate(reduce_to_compound_ratio.id, seed=seed).params
        print(
            f"seed {seed}: {p['expr_latex']}  → {p['answer_reduce_latex']}"
            f"  → {p['target_latex']} = {p['answer_hence']}"
        )
