"""
Probability — ``outfit_counting``: one wardrobe, three parts (NSC P1 counting
question, the multiplication principle three ways).

A wardrobe lists ties, trousers and shirts by colour and number. An outfit is one of
each, so:

- **total** — every outfit: (ties) × (trousers) × (shirts);
- **restricted** — outfits that never put colour c₁ beside colour c₂. c₁ comes in
  ties and shirts, c₂ only in shirts, and neither in trousers, so the outfits to
  remove are exactly a c₁ tie with a c₂ shirt: total − n(c₁ ties) × (trousers) ×
  n(c₂ shirts). That construction is what keeps the restriction one product, as the
  source's is; a c₂ that also came as a tie would make it inclusion–exclusion;
- **only_prob** — the chance that an outfit uses only colours s₁ and s₂: the product
  of each category's s₁-or-s₂ items over the total. s₁ comes in all three
  categories and s₂ in trousers, so every category has at least one; s₂ may also
  turn up as a tie or a shirt.

The four colours are distinct and the rest of each category is drawn from the
others, so the parts' answers move independently. Every answer is a count or an
exact fraction; nothing is solved for, so there is no F1 surface (the counts are
checked by brute enumeration in the tests).
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

COLOURS = (
    "blue",
    "red",
    "green",
    "black",
    "brown",
    "grey",
    "pink",
    "white",
    "yellow",
    "purple",
)
CATEGORIES = ("ties", "trousers", "shirts")
_COUNTS = {"ties": range(2, 9), "trousers": range(1, 3), "shirts": range(1, 6)}


def _items(colours: list[str], category: str, rng: random.Random):
    rng.shuffle(colours)
    return tuple((c, rng.choice(_COUNTS[category])) for c in colours)


def _count(items, colours) -> int:
    return sum(n for c, n in items if c in colours)


def _gen(rng: random.Random) -> dict:
    c1, c2, s1, s2 = rng.sample(COLOURS, 4)
    rest = [c for c in COLOURS if c not in (c1, c2, s1, s2)]
    wardrobe = {
        "ties": _items([c1, s1, rng.choice([*rest, s2])], "ties", rng),
        "trousers": _items([s1, s2, *rng.sample(rest, 2)], "trousers", rng),
        "shirts": _items([c1, c2, s1, *rng.sample([*rest, s2], 2)], "shirts", rng),
    }
    return {
        **wardrobe,
        # the pair in the order the question words it
        "pair": (c1, c2) if rng.random() < 0.5 else (c2, c1),
        **analyse(wardrobe, c1, c2, (s1, s2)),
    }


def analyse(wardrobe: dict, c1: str, c2: str, s: tuple[str, str]) -> dict:
    """Every answer off one wardrobe: c1 and c2 kept apart (c1 a tie or a shirt, c2
    only a shirt), and only colours ``s``."""
    sizes = {cat: _count(items, COLOURS) for cat, items in wardrobe.items()}
    total = sizes["ties"] * sizes["trousers"] * sizes["shirts"]
    c1_ties = _count(wardrobe["ties"], (c1,))
    c2_shirts = _count(wardrobe["shirts"], (c2,))
    forbidden = c1_ties * sizes["trousers"] * c2_shirts
    only = {cat: _count(items, s) for cat, items in wardrobe.items()}
    only_count = only["ties"] * only["trousers"] * only["shirts"]
    return {
        "c1": c1,
        "c2": c2,
        "s": s,
        "sizes": sizes,
        "c1_ties": c1_ties,
        "c2_shirts": c2_shirts,
        "only": only,
        "total": total,
        "forbidden": forbidden,
        "restricted": total - forbidden,
        "only_count": only_count,
        "only_prob": sympy.Rational(only_count, total),
    }


def _step(kind: str, key: str, part: str) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part}


outfit_counting = Problem(
    id="outfit_counting",
    type_id="outfit_counting",
    name="Outfits from a wardrobe: total, a colour restriction, a probability",
    artifact_type="practice",
    problem_spec=_gen,
    # One answer mark per part; the products behind them are hand-marked lines.
    verifier_spec=[
        _step("numeric_equality", "total", "total"),
        _step("numeric_equality", "restricted", "restricted"),
        _step("symbolic_equality", "only_prob", "only_prob"),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P1",
        question="10.1",  # the wardrobe, 10.1.1–10.1.3
        marks=5,
    ),
)
