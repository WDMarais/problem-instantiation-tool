"""
The programme: the items a route can serve, and which skill each of their ops is.

An item is one ask of one problem (``arith_seq_find_n`` / ``which_term``). Its skills
are its moves' ops, qualified by catalogue: an op in a problem's ops is the same
function object as the one in its ``content.steps`` catalogue, so the catalogue is
found by identity, never by name (catalogues reuse names for different maths). An
op defined in the problem file itself is qualified by the problem id.

``PROGRAMME`` is the stand-in for a skill graph: an ordered hand list, new items
taken from the front. ``BOOKKEEPING`` names the skills a route records but never
schedules for their own sake (packing a point, writing f out from a, p, q).
"""

from __future__ import annotations

import importlib
import pkgutil
import random
from dataclasses import dataclass
from functools import cache
from typing import Callable

import content.steps
from content.problems import (
    arithmetic_sequence,
    circle_tangent,
    geometric_sequence,
    hyperbola_from_features,
    hyperbola_properties,
    parabola_properties,
    right_triangle_circumcentre,
    statistics_one_var,
)
from content.scope_predicates import PREDICATES
from content.steps import hyperbola, lines, parabola
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.exceptions import ProblemEngineError
from problem_instantiation_tool.model import Op, ProblemModel
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import Problem


class AmbiguousSkillError(ProblemEngineError):
    """An op's function sits in more than one catalogue under its name, so which
    skill it is would be a guess."""


class NoSeedInScopeError(ProblemEngineError):
    """Every seed tried for an item drew out of scope, so the route has nothing
    well-posed to serve for it."""


class UnknownItemError(ProblemEngineError):
    """An item key names no problem or no ask in the programme."""


@cache
def _catalogues() -> dict[str, dict[str, Op]]:
    out = {}
    for m in pkgutil.iter_modules(content.steps.__path__):
        mod = importlib.import_module(f"content.steps.{m.name}")
        if hasattr(mod, "OPS"):
            out[m.name] = mod.OPS
    return out


def qualify(ops: dict[str, Op], problem_id: str) -> dict[str, str]:
    """Each op name → its skill id, ``"<catalogue>.<op>"``, or
    ``"<problem_id>.<op>"`` for an op the problem defines itself."""
    out = {}
    for name, fn in ops.items():
        homes = [c for c, cat in _catalogues().items() if cat.get(name) is fn]
        if len(homes) > 1:
            raise AmbiguousSkillError(f"{problem_id}: op {name!r} is in {homes}")
        out[name] = f"{homes[0] if homes else problem_id}.{name}"
    return out


@dataclass(frozen=True)
class Family:
    """A problem with the model function and ops its card reads."""

    problem: Problem
    model: Callable[[dict], ProblemModel]
    ops: dict[str, Op]


@dataclass(frozen=True)
class Item:
    """One ask of one family: what a student is shown on a route."""

    family: Family
    ask: str

    @property
    def key(self) -> str:
        return f"{self.family.problem.id}/{self.ask}"

    @property
    def problem_id(self) -> str:
        return self.family.problem.id


# The hyperbola, parabola and circle modules don't name their ops (their tests
# import the catalogue), so those are named here.
_FAMILIES = (
    Family(
        arithmetic_sequence.nth_term_formula,
        arithmetic_sequence.nth_term_model,
        arithmetic_sequence.OPS,
    ),
    Family(
        arithmetic_sequence.find_term,
        arithmetic_sequence.find_term_model,
        arithmetic_sequence.OPS,
    ),
    Family(
        arithmetic_sequence.find_n,
        arithmetic_sequence.find_n_model,
        arithmetic_sequence.OPS,
    ),
    Family(
        geometric_sequence.nth_term_formula,
        geometric_sequence.nth_term_model,
        geometric_sequence.OPS,
    ),
    Family(
        geometric_sequence.find_term,
        geometric_sequence.find_term_model,
        geometric_sequence.OPS,
    ),
    Family(
        right_triangle_circumcentre.right_triangle_circumcentre,
        right_triangle_circumcentre.model,
        right_triangle_circumcentre.OPS,
    ),
    Family(circle_tangent.circle_tangent, circle_tangent.model, lines.OPS),
    Family(
        hyperbola_properties.hyperbola_properties,
        hyperbola_properties.model,
        hyperbola.OPS,
    ),
    Family(
        hyperbola_from_features.hyperbola_from_features,
        hyperbola_from_features.model,
        hyperbola.OPS,
    ),
    Family(
        parabola_properties.parabola_properties,
        parabola_properties.model,
        parabola.OPS,
    ),
    Family(
        statistics_one_var.problem, statistics_one_var.model, statistics_one_var.OPS
    ),
)

BOOKKEEPING = frozenset({"hyperbola.intersect", "hyperbola.write_f"})

_ENGINE = Engine(InMemoryRegistry({f.problem.id: f.problem for f in _FAMILIES}))


def params_at(family: Family, seed: int) -> dict:
    """The family's params at a seed, drawn as the paper draws them."""
    return _ENGINE.instantiate(family.problem.id, seed=seed).params


def draw(family: Family, seed: int) -> ProblemModel:
    """The family's model at a seed."""
    return family.model(params_at(family, seed))


def _asks(family: Family) -> tuple[str, ...]:
    # an ask list is the problem's shape, the same at every seed (checked in tests)
    return tuple(a.key for a in draw(family, 1).asks)


@cache
def programme() -> tuple[Item, ...]:
    """Every item, in the order a new student meets them."""
    return tuple(Item(f, a) for f in _FAMILIES for a in _asks(f))


def _reads(value) -> tuple[str, ...]:
    if isinstance(value, str):
        return (value,)
    if isinstance(value, tuple) and all(isinstance(v, str) for v in value):
        return value
    return ()


def attempt_asks(model: ProblemModel, ask: str) -> tuple[str, ...]:
    """The asks an attempt at ``ask`` works through, in the model's order: the ask
    and every earlier ask whose results its moves read, however indirectly. On a
    compound, finding A needs M first (A sits √a from M), so an attempt at A is an
    attempt at M too."""
    made_by = {n: a.key for a in model.asks for m in a.moves for n in m.results}
    wanted, todo = set(), [ask]
    while todo:
        key = todo.pop()
        if key in wanted:
            continue
        wanted.add(key)
        for m in model.ask(key).moves:
            for v in m.inputs.values():
                todo.extend(made_by[n] for n in _reads(v) if n in made_by)
    return tuple(a.key for a in model.asks if a.key in wanted)


@cache
def item_skills(key: str) -> tuple[str, ...]:
    """The skills an attempt at the item exercises (its own ask's moves and those
    of the asks it needs, ``attempt_asks``), in move order, each once."""
    it = item(key)
    names = qualify(it.family.ops, it.problem_id)
    model = draw(it.family, 1)
    seen: dict[str, None] = {}
    for a in attempt_asks(model, it.ask):
        for m in model.ask(a).moves:
            seen[names[m.op]] = None
    return tuple(seen)


def item(key: str) -> Item:
    for it in programme():
        if it.key == key:
            return it
    raise UnknownItemError(f"no item {key!r} in the programme")


def fresh_seed(student: str, key: str, day: int) -> int:
    """A seed for this student, item and day: deterministic, and different from
    day to day, so a review is new numbers, not a repeat. Never a draw the
    problem's F1 predicate puts out of scope."""
    pid = item(key).problem_id
    predicate = PREDICATES.get(pid)
    rng = random.Random(f"{student}|{key}|{day}")
    for _ in range(50):
        seed = rng.randrange(1, 10_000)
        if predicate is None or not predicate(_ENGINE.instantiate(pid, seed=seed)):
            return seed
    raise NoSeedInScopeError(f"{key}: 50 seeds drawn, none in scope")
