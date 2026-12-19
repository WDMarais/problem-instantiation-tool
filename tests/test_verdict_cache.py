"""The verdict cache answers exactly what the predicate answers (numbers only)."""

from __future__ import annotations

from fractions import Fraction

import pytest
from sympy import Integer, Interval, Rational

from content.scope_predicates import PREDICATES
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets import verdict_cache
from worksheets.generate import REGISTRY
from worksheets.verdict_cache import UncacheableParamError, params_key, verdict

ENGINE = Engine(registry=InMemoryRegistry(REGISTRY))


@pytest.mark.parametrize("problem_id", sorted(PREDICATES))
def test_cached_verdicts_match_the_predicate(problem_id):
    predicate = PREDICATES[problem_id]
    verdict_cache.clear()
    for seed in range(12):
        instance = ENGINE.instantiate(problem_id, seed=seed)
        params_key(instance.params)  # every served param type has an exact key
        direct = list(predicate(instance))
        assert verdict(problem_id, predicate, instance) == direct
        assert verdict(problem_id, predicate, instance) == direct  # from the table


def test_the_key_keeps_number_types_apart():
    keys = {params_key({"a": v}) for v in (2, Integer(2), 2.0, Fraction(2), "2", True)}
    assert len(keys) == 6


def test_the_key_ignores_order_where_there_is_none():
    assert params_key({"a": 1, "b": frozenset({"x", "y", "z"})}) == params_key(
        {"b": frozenset({"z", "y", "x"}), "a": 1}
    )
    assert params_key({"a": [1, 2]}) != params_key({"a": [2, 1]})
    assert params_key({"a": [1, 2]}) != params_key({"a": (1, 2)})


def test_the_key_spells_sympy_exactly():
    assert params_key({"a": Rational(1, 2)}) != params_key({"a": 0.5})
    assert params_key({"a": Interval(0, 1)}) != params_key({"a": Interval.open(0, 1)})


def test_an_unknown_type_runs_the_predicate_every_time():
    class Odd:
        pass

    with pytest.raises(UncacheableParamError):
        params_key({"a": Odd()})

    calls = []

    class Instance:
        params = {"a": Odd()}

    def predicate(instance):
        calls.append(1)
        return ["out"]

    verdict_cache.clear()
    assert verdict("zz", predicate, Instance()) == ["out"]
    assert verdict("zz", predicate, Instance()) == ["out"]
    assert len(calls) == 2


def test_the_table_is_bounded(monkeypatch):
    monkeypatch.setattr(verdict_cache, "MAX_PER_PROBLEM", 3)
    verdict_cache.clear()

    class Instance:
        def __init__(self, a):
            self.params = {"a": a}

    def predicate(instance):
        return []

    for a in range(10):
        verdict("zz", predicate, Instance(a))
    assert len(verdict_cache._tables[("zz", predicate)]) == 3


def test_a_swapped_in_predicate_is_consulted():
    class Instance:
        params = {"a": 1}

    verdict_cache.clear()
    assert verdict("zz", lambda i: [], Instance()) == []
    assert verdict("zz", lambda i: ["out"], Instance()) == ["out"]
