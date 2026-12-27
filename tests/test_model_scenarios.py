"""
The named scenarios of the model catalogue (``Family.scenarios``): between them, or
seed 1 where a family has none, they show every run of moves the family's model has.

Two nets, since neither is enough alone. The model's source is read for the ops its
moves can name, which finds a rare branch no early seed draws; and the first seeds
are drawn, which finds a branch that repeats or drops an op the others have.
"""

from __future__ import annotations

import ast
import importlib
import inspect
import textwrap

import pytest

from content.model_catalogue import MODELS
from content.scope_predicates import PREDICATES
from placement.probes import shapes
from problem_instantiation_tool.model import replay, same
from worksheets.variants import _engine

_SEEDS = range(1, 13)
SCENARIOS = [(pid, name) for pid, f in MODELS.items() for name in f.scenarios]


def _moves(model) -> tuple:
    return tuple((a.key, tuple(mv.op for mv in a.moves)) for a in model.asks)


def _wiring(model) -> tuple:
    """The moves with the names each reads: two branches can use the same ops on
    different values (a code's slots filled from all letters or the allowed ones)."""
    return tuple(
        (mv.op, tuple(str(v) for v in mv.inputs.values() if isinstance(v, str | tuple)))
        for a in model.asks
        for mv in a.moves
    )


def _functions(fn) -> list[ast.AST]:
    """``fn`` and the functions of its own module it reaches, as syntax trees."""
    mod = importlib.import_module(fn.__module__)
    todo, seen = [fn.__name__], {}
    while todo:
        name = todo.pop()
        here = getattr(mod, name, None)
        if name in seen or getattr(here, "__module__", None) != mod.__name__:
            continue
        if not inspect.isfunction(here):
            continue
        seen[name] = ast.parse(textwrap.dedent(inspect.getsource(here)))
        todo += [n.id for n in ast.walk(seen[name]) if isinstance(n, ast.Name)]
    return list(seen.values())


def _strings(node: ast.AST) -> set[str]:
    """The strings an expression can be: a constant, or either side of an if-else."""
    if isinstance(node, ast.IfExp):
        return _strings(node.body) | _strings(node.orelse)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return {node.value}
    return set()


def _ops_named(fn) -> set[str]:
    """Every op a move in ``fn`` can name: written in the ``Move`` (or a ``_Step``, a
    module's own shorthand for one), or in a name the ``Move`` is given."""
    out = set()
    for tree in _functions(fn):
        firsts = [
            n.args[0]
            for n in ast.walk(tree)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id in ("Move", "_Step")
            and n.args
        ]
        names = {f.id for f in firsts if isinstance(f, ast.Name)}
        for f in firsts:
            out |= _strings(f)
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id in names for t in n.targets
            ):
                out |= _strings(n.value)
    return out


def test_the_source_reader_sees_an_op_chosen_by_an_if():
    named = _ops_named(MODELS["quadratic_factor"].model)
    assert {"monic_trinomial", "scaled_trinomial", "common_factor"} <= named
    assert {"cos_double", "sin_double"} <= _ops_named(
        MODELS["terminal_arm_compound"].model
    )


@pytest.mark.parametrize("pid", sorted(MODELS))
def test_every_op_the_model_can_name_is_in_a_scenario(pid):
    shown = {op for m in shapes(pid).values() for _, ops in _moves(m) for op in ops}
    missing = _ops_named(MODELS[pid].model) - shown
    assert not missing, f"{pid}: no scenario (content.model_catalogue) has {missing}"


@pytest.mark.parametrize("pid", sorted(MODELS))
def test_every_run_of_moves_the_first_seeds_draw_is_a_scenario(pid):
    known = {_moves(m) for m in shapes(pid).values()}
    for seed in _SEEDS:
        params = _engine().instantiate(pid, seed=seed).params
        assert _moves(MODELS[pid].model(params)) in known, (
            f"{pid} seed {seed}: a run of moves with no scenario"
        )


def test_a_familys_scenarios_differ_in_their_moves():
    for pid, fam in MODELS.items():
        runs = [_wiring(m) for m in shapes(pid).values()]
        assert len(set(runs)) == len(runs), pid
        assert len(fam.scenarios) != 1, f"{pid}: one shape needs no scenario"


@pytest.mark.parametrize("pid, name", SCENARIOS)
def test_a_scenario_is_in_scope_has_a_draws_params_and_replays(pid, name):
    fam = MODELS[pid]
    params = fam.scenarios[name]
    drawn = _engine().instantiate(pid, seed=1)
    # a branch can leave a param out (no x-intercept), so: the params of some draw
    assert params.keys() in [
        _engine().instantiate(pid, seed=s).params.keys() for s in _SEEDS
    ]
    if pid in PREDICATES:
        assert PREDICATES[pid](drawn.model_copy(update={"params": params})) == []
    model = fam.model(params)
    got = replay(model, fam.ops)
    for result, value in model.results().items():
        assert same(got[result], value), result
