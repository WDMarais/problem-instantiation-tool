"""Scope verdicts remembered by the params they were given.

Every predicate in `content/scope/` reads only `instance.params` and is pure, so
its verdict is a function of the params. Several gated problems draw from small
spaces (48 to 140 distinct draws in 400) behind predicates costing 30 to 70 ms,
so a seed sweep asks the same question thousands of times. This keeps one
bounded table per problem and answers repeats from it.

The key keeps types apart (`2`, `Integer(2)` and `2.0` are three keys) and
sorts unordered containers, so it never depends on hash order. A value of a type
it doesn't know makes the draw uncacheable: the predicate runs as before. The
table stores a SHA-256 digest of the key, not the key: keys average 0.7 kB, and
a full sweep fills about 1250 entries per problem in each of 8 workers.
"""

from __future__ import annotations

import hashlib
from collections import OrderedDict
from collections.abc import Callable
from decimal import Decimal
from fractions import Fraction

from sympy import Basic, srepr

MAX_PER_PROBLEM = 4096

_PLAIN = (int, float, str, bool, type(None), Fraction, Decimal)


class UncacheableParamError(Exception):
    """A param value of a type the key doesn't know how to spell exactly."""


def _key(v: object) -> tuple:
    if isinstance(v, Basic):
        return ("sympy", srepr(v))
    if type(v) in _PLAIN:
        return (type(v).__name__, repr(v))
    if type(v) in (list, tuple):
        return (type(v).__name__, tuple(_key(x) for x in v))
    if type(v) in (set, frozenset):
        return (type(v).__name__, tuple(sorted((_key(x) for x in v), key=repr)))
    if type(v) is dict:
        items = ((_key(k), _key(x)) for k, x in v.items())
        return ("dict", tuple(sorted(items, key=repr)))
    raise UncacheableParamError(type(v).__qualname__)


def params_key(params: dict) -> tuple:
    """An exact, order-free key for a params dict (raises if it can't be one)."""
    return _key(dict(params))


# One table per (problem, predicate): a test that swaps a problem's predicate in
# gets a fresh table, never verdicts the real predicate left behind.
_tables: dict[tuple[str, Callable], OrderedDict[bytes, tuple]] = {}


def verdict(problem_id: str, predicate: Callable, instance) -> list:
    """`predicate(instance)`, answered from the table when these params were seen."""
    try:
        key = hashlib.sha256(repr(params_key(instance.params)).encode()).digest()
    except UncacheableParamError:
        return predicate(instance)
    table = _tables.setdefault((problem_id, predicate), OrderedDict())
    if key in table:
        table.move_to_end(key)
        return list(table[key])
    reasons = predicate(instance)
    table[key] = tuple(reasons)
    if len(table) > MAX_PER_PROBLEM:
        table.popitem(last=False)
    return list(reasons)


def clear() -> None:
    """Forget every verdict (tests)."""
    _tables.clear()
