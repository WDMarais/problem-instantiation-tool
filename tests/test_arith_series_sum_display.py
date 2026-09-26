"""
``arith_series_sum``'s ``display="stated"``: a and d named in words, no terms.
"""

import pytest

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.generate import PROBLEMS, REGISTRY

_ENTRY = PROBLEMS["arith_series_sum"]


def _params(seeds):
    eng = Engine(registry=InMemoryRegistry(REGISTRY))
    return [eng.instantiate("arith_series_sum", seed=s).params for s in seeds]


def test_stated_names_a_d_and_n_and_prints_no_terms():
    for p in _params(range(40)):
        card = _ENTRY.template(p, display="stated")
        assert f"first term ${p['a']}$" in card.instruction
        assert f"common difference ${p['d']}$" in card.instruction
        assert f"first ${p['n']}$ terms" in card.instruction
        assert card.display_math == ""


def test_stated_keeps_the_memo():
    for p in _params(range(10)):
        stated = _ENTRY.template(p, display="stated")
        assert stated.worked_steps == _ENTRY.template(p).worked_steps


def test_an_unknown_display_raises():
    with pytest.raises(ValueError, match="no display"):
        _ENTRY.template(_params([0])[0], display="unrearranged")
