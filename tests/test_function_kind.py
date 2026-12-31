"""
What kind of relation a graph shows, by tapping: ``function_kind``.

The generator's answers are never trusted: they are read again off the points the figure
is drawn from, by counting how often vertical and horizontal lines cross them and by
following them from left to right. The taps are marked through the engine, the model is
replayed, and the F1 predicate is exercised both ways.
"""

import copy
import functools
import itertools
import types

import pytest

from content.model_catalogue import MODELS
from content.problems import function_kind as module
from content.scope.function_kind import function_kind_in_scope
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.generate import PROBLEMS
from worksheets.templates.function_kinds import EDGE, runs_of
from worksheets.variants import _engine

ID = "function_kind"
_SEEDS = range(1, 151)
ALL = [
    (shape, h, k, up, right)
    for shape in itertools.chain(*module.SHAPES.values())
    for h, k in itertools.product((-2, 1), repeat=2)
    for up, right in itertools.product((1, -1), repeat=2)
]


@functools.cache
def _draws():
    return [(s, _engine().instantiate(ID, seed=s)) for s in _SEEDS]


def _most(runs, axis: int) -> int:
    """The most times a line across the figure crosses the runs: vertical lines for axis
    0, horizontal for axis 1. A run lying along such a line counts as many."""
    most = 0
    for i in range(-117, 118):
        line = i * EDGE / 118 + 0.00137  # never through a sampled point
        hits = sum(
            (a[axis] - line) * (b[axis] - line) < 0
            for run in runs
            for a, b in itertools.pairwise(run)
        )
        most = max(most, hits)
    along = any(len({round(q[axis], 9) for q in run}) == 1 for run in runs)
    return 99 if along else most


def _ways(runs) -> set:
    """The directions the runs go in from left to right."""
    ways = set()
    for run in runs:
        for (x1, y1), (x2, y2) in itertools.pairwise(run):
            slope = (x2 - x1) * (y2 - y1)
            ways.add("up" if slope > 0 else "down" if slope < 0 else "level")
    return ways


def _read_off(p) -> list[str]:
    runs = runs_of(p)
    one_y, one_x = _most(runs, 0) <= 1, _most(runs, 1) <= 1
    kind = (
        "not a function"
        if not one_y
        else "a one-to-one function"
        if one_x
        else "a many-to-one function"
    )
    way = {("up",): "increasing", ("down",): "decreasing"}.get(
        tuple(_ways(runs)), "neither"
    )
    return [kind, "a function" if one_x else "not a function", way]


@pytest.mark.parametrize("shape", list(itertools.chain(*module.SHAPES.values())))
def test_the_answers_are_what_the_drawn_points_show(shape):
    for args in (a for a in ALL if a[0] == shape):
        p = module.drawn(*args)
        assert [b["accepted"] for b in p["blanks"]] == [[w] for w in _read_off(p)], args


def _marks(inst, picks):
    attempt = SolutionAttempt(steps=[SubmittedStep(picks)])
    return inst.verifier.rate(attempt).marks_awarded


def test_a_mark_for_each_right_tap():
    options = (module.KINDS, module.INVERSES, module.WAYS)
    for seed, inst in _draws()[:20]:
        want = _read_off(inst.params)
        for picks in itertools.product(*options):
            right = sum(a == b for a, b in zip(picks, want, strict=True))
            assert _marks(inst, list(picks)) == right, (seed, picks)


def test_the_memo_gives_each_answer_a_mark_and_a_reason():
    for seed, inst in _draws():
        lines = PROBLEMS[ID].template(inst.params).worked_steps
        assert [getattr(s, "engine", 0) for s in lines] == [1, 0, 1, 0, 1, 0], seed
        for line, want in zip(lines[::2], _read_off(inst.params), strict=True):
            assert f"<b>{want}</b>" in str(line), seed


def test_a_hyperbola_is_asked_about_each_branch():
    for shape in ("hyperbola", "line"):
        card = PROBLEMS[ID].template(module.drawn(shape, 1, 1, 1, 1))
        assert ("each branch" in card.response.rows[2].lead) is (shape == "hyperbola")


def test_each_kind_and_every_shape_is_drawn():
    ps = [i.params for _, i in _draws()]
    assert {p["shape"] for p in ps} == set(itertools.chain(*module.SHAPES.values()))
    kinds = [p["kind"] for p in ps]
    assert all(kinds.count(k) > len(ps) / 5 for k in module.KINDS)
    assert {p["way"] for p in ps} == set(module.WAYS)


def test_the_model_replays():
    fam = MODELS[ID]
    for seed, inst in _draws():
        m = fam.model(inst.params)
        got = replay(m, fam.ops)
        assert all(same(got[k], v) for k, v in m.results().items()), seed


# ── F1 predicate (independent, both directions) ───────────────────────────────


def _scope(p):
    return function_kind_in_scope(types.SimpleNamespace(params=p))


def test_every_draw_is_in_scope():
    for seed, inst in _draws():
        assert function_kind_in_scope(inst) == [], seed
    for args in ALL:
        assert _scope(module.drawn(*args)) == [], args


@pytest.mark.parametrize(
    "change, reason",
    [
        (lambda p: p.update(shape="spiral"), "no shape"),
        (lambda p: p.update(h=3), "off the figure"),
        (lambda p: p.update(up=2), "off the figure"),
        (lambda p: p.update(up=-1), "do not accept"),
        (lambda p: p["blanks"][0].update(accepted=["not a function"]), "do not accept"),
        (lambda p: p["blanks"][1].update(multi=True), "choice of one"),
    ],
)
def test_the_predicate_rejects(change, reason):
    p = copy.deepcopy(module.drawn("line", 1, 1, 1, 1))
    change(p)
    assert any(reason in r for r in _scope(p)), _scope(p)


@pytest.mark.parametrize("args", [("vertical", 0, 1, 1, 1), ("horizontal", 1, 0, 1, 1)])
def test_a_line_over_an_axis_is_refused(args):
    assert any("over an axis" in r for r in _scope(module.drawn(*args)))
