"""
The items that test a graph node: every move, in any modelled family drawn at a
seed, whose skill is that node (``content.graph.skills``), as a "do the next line"
item asking for just that move.

A node's ``probes`` list the problems whose memo has the step, modelled or not; the
items come from the models, so a family whose moves map to the node gives items
whether or not it is listed, and a listed probe with no model gives none.

``items_for`` gives them all (placement test, step 2). ``question`` picks the one a
placement asks (step 4), and is stricter about what counts as evidence for the node;
``askable`` are the nodes it can do that for. Board: placement-test.md.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from functools import cache
from typing import Any

import sympy

from content.graph.algebra import ALGEBRA
from content.graph.skills import NODES_OF
from content.model_catalogue import MODELS
from content.scope_predicates import PREDICATES
from placement.next_lines import NextLines, grade, next_lines
from problem_instantiation_tool.exceptions import ProblemEngineError
from problem_instantiation_tool.model import ProblemModel, same
from srs.items import qualify
from worksheets.variants import variant, variants


class NoQuestionError(ProblemEngineError):
    """No draw tried gives a fair item for the node: nothing maps to it alone, or in
    every draw the answer could be copied from what the step reads."""


COPIED: dict[str, str] = {
    "zero_product.nonzero": "the answer is k itself, printed in the equation",
}
"""Skills whose item is always answered by copying, so a pass says nothing."""

_ROUNDS = 100  # quadratic_factor draws a difference of squares about 1 time in 12
_LAST_SEED = 9999  # the seeds a page can have


def _items(node_skills: set[str], pid: str, seed: int) -> list[NextLines]:
    """One item per move of ``pid``'s draw at ``seed`` whose skill is one of these."""
    fam = MODELS[pid]
    q = qualify(fam.ops, pid)
    model = fam.model(variant(pid, seed).params)
    return [
        next_lines(model, a.key, k)
        for a in model.asks
        for k, mv in enumerate(a.moves)
        if q[mv.op] in node_skills
    ]


def _families(skills: set[str]) -> list[str]:
    return [p for p, f in MODELS.items() if skills & set(qualify(f.ops, p).values())]


def items_for(node_id: str, seed: int) -> list[NextLines]:
    """One item per move that is ``node_id``, across the modelled families drawn at
    ``seed``, in catalogue order and then move order."""
    skills = {s for s, nodes in NODES_OF.items() if node_id in nodes}
    return [i for pid in _families(skills) for i in _items(skills, pid, seed)]


def shapes(pid: str) -> dict[str, ProblemModel]:
    """The family's model at each of its scenarios, by name, or at seed 1 where every
    draw has the same moves: between them, every move it has."""
    fam = MODELS[pid]
    drawn = fam.scenarios or {"seed 1": variant(pid, 1).params}
    return {name: fam.model(params) for name, params in drawn.items()}


def coverage() -> dict[str, tuple[str, ...]]:
    """Each algebra node, with the families that have a move that is it."""
    out: dict[str, set[str]] = {n: set() for n in ALGEBRA.nodes}
    for pid, fam in MODELS.items():
        skills = qualify(fam.ops, pid)
        moves = (mv for m in shapes(pid).values() for a in m.asks for mv in a.moves)
        for skill in {skills[mv.op] for mv in moves}:
            for node in NODES_OF.get(skill, {}):
                out[node].add(pid)
    return {n: tuple(sorted(pids)) for n, pids in out.items()}


@dataclass(frozen=True)
class Question:
    """The item a placement asks for ``node``: ``item``, cut from ``problem_id``'s
    draw at ``seed``."""

    node: str
    problem_id: str
    seed: int
    item: NextLines

    def passed(self, typed: dict[str, Any]) -> bool:
        """Whether the typed values (by result name, parsed) do the move. A box left
        blank is a miss: the item asks for one move, and it wasn't done."""
        verdicts = grade(self.item, MODELS[self.problem_id].ops, typed)
        return all(v.status in ("correct", "follow_through") for v in verdicts)


@cache
def _own_skills(node_id: str) -> frozenset[str]:
    """The skills that are this node and no other. A miss on a move that is several
    nodes at once can't say which of them failed."""
    return frozenset(
        s
        for s, nodes in NODES_OF.items()
        if set(nodes) == {node_id} and s not in COPIED
    )


@cache
def askable() -> frozenset[str]:
    """The nodes ``question`` has items for."""
    return frozenset(n for n in ALGEBRA.nodes if _own_skills(n))


def _read(item: NextLines) -> list[Any]:
    """The values the asked moves read by name: on the page, for the copying."""
    env = {**item.givens, **item.shown}
    names = [
        n
        for mv in item.asked
        for v in mv.inputs.values()
        for n in (v if isinstance(v, tuple) else (v,))
        if isinstance(n, str)
    ]
    return [env[n] for n in names if n in env]


def _equal(a: Any, b: Any) -> bool:
    try:
        return same(a, b)
    except (TypeError, ValueError, AttributeError, sympy.SympifyError):
        return False  # two kinds of value that don't compare


def _printed_coefficients(item: NextLines) -> list[list[Any]]:
    """The coefficients of each expanded polynomial the item prints, highest power
    first, as they are read off it."""
    out = []
    for v in (*item.givens.values(), *item.shown.values()):
        if not isinstance(v, sympy.Expr) or len(v.free_symbols) != 1:
            continue
        (letter,) = v.free_symbols
        if v.is_polynomial(letter) and v == sympy.expand(v):
            out.append(sympy.Poly(v, letter).all_coeffs())
    return out


def copied(item: NextLines) -> bool:
    """Whether copying the asked results off the page is marked right. Three ways:

    - they are values their move reads, in the order it reads them: both roots kept
      where the step is to reject one. The same values in another order (5 > x > −1
      written −1 < x < 5) are not a copy;
    - an earlier ask did the same move, so its results are shown;
    - they are the coefficients of a polynomial printed expanded (a "show that").
    """
    if set(item.asked_names()) <= item.shown.keys():
        return True
    asked = list(item.expected().values())
    if len(asked) > 1 and any(
        len(asked) == len(printed) and all(map(_equal, asked, printed))
        for printed in _printed_coefficients(item)
    ):
        return True
    read = iter(_read(item))
    return all(any(_equal(v, r) for r in read) for v in item.expected().values())


def in_scope(pid: str, seed: int) -> bool:
    """Whether the family's own scope takes this draw (no predicate: always)."""
    return pid not in PREDICATES or bool(variants(pid, [seed]).variants)


def question(node_id: str, seed: int, nth: int = 0) -> Question:
    """The ``nth`` question a placement with this ``seed`` asks on the node: the same
    arguments give the same question. Each node and try has draws of its own, as a
    draw shared with another node could show the answer to this one.

    The node's listed ``probes`` are tried before other families."""
    skills = set(_own_skills(node_id))
    rng = random.Random(f"{seed}|{node_id}|{nth}")
    families = _families(skills)
    rng.shuffle(families)
    listed = ALGEBRA.nodes[node_id].probes
    families.sort(key=lambda p: p not in listed)
    for _ in range(_ROUNDS if families else 0):
        for pid in families:
            at = rng.randint(1, _LAST_SEED)
            fair = [i for i in _items(skills, pid, at) if not copied(i)]
            if fair and in_scope(pid, at):
                return Question(node_id, pid, at, rng.choice(fair))
    raise NoQuestionError(f"{node_id}: no fair item from {families or 'any family'}")
