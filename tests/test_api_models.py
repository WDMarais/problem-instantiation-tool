"""
``GET /api/models`` and ``GET /api/models/{problem_id}?seed=``.

What these pin:

- the catalogue lists every model function in content/problems once, under the
  problem id its models carry;
- what the route shows is enough to redo the work: every value read back from its
  ``text``, every move's op looked up by its shown id in the op tables (found here
  from the tables themselves) and run on the shown inputs gives the shown results,
  and each value written again is what was shown (``text`` and ``latex`` both);
- the value kinds, and a value of an unknown type being loud;
- the route's refusals: an unknown type, a type without a model (saying so), a
  seed out of bounds or out of scope; behind the token, with the version.
"""

from __future__ import annotations

import importlib
import pkgutil
import re
from functools import cache
from pathlib import Path

import pytest
import sympy
from fastapi.testclient import TestClient

import content.problems
import content.steps
from content.model_catalogue import MODELS
from content.scope_predicates import PREDICATES
from demo.api import API_VERSION
from demo.app import app
from problem_instantiation_tool.schemas import Problem
from worksheets.generate import PROBLEMS
from worksheets.model_json import ModelJsonError, drawn_model, value_json
from worksheets.variants import variant

client = TestClient(app)

ROOT = Path(__file__).parent.parent
SEEDS = (1, 2, 3)


@pytest.fixture
def token(monkeypatch):
    monkeypatch.setenv("PIT_API_TOKENS", "sam:s3cret")
    return {"Authorization": "Bearer s3cret"}


# ── the catalogue ─────────────────────────────────────────────────────────────


def _model_functions() -> dict[str, object]:
    """Every ``model`` or ``<ask>_model`` function defined in a problem module."""
    out = {}
    for m in pkgutil.iter_modules(content.problems.__path__):
        mod = importlib.import_module(f"content.problems.{m.name}")
        for name, fn in vars(mod).items():
            if (
                callable(fn)
                and (name == "model" or name.endswith("_model"))
                and getattr(fn, "__module__", None) == mod.__name__
            ):
                out[f"{m.name}.{name}"] = fn
    return out


def test_every_model_function_is_in_the_catalogue_once():
    listed = [f.model for f in MODELS.values()]
    assert len(listed) == len(set(listed))
    missing = {n for n, fn in _model_functions().items() if fn not in listed}
    assert not missing, f"model functions with no MODELS entry: {sorted(missing)}"
    assert len(listed) == len(_model_functions())


def test_every_listed_type_is_a_problem_in_its_models_module():
    for pid, f in MODELS.items():
        assert pid in PROBLEMS
        mod = importlib.import_module(f.model.__module__)
        assert pid in {v.id for v in vars(mod).values() if isinstance(v, Problem)}


@pytest.mark.parametrize("problem_id", sorted(MODELS))
def test_a_types_model_carries_its_id(problem_id):
    params = variant(problem_id, 1).params
    assert MODELS[problem_id].model(params).problem_id == problem_id


# ── what the route shows is enough to redo the work ───────────────────────────


def _op_tables() -> dict[str, object]:
    """Every op by ``table.name``, from the step clusters and the problem modules."""
    out = {}
    for package in (content.steps, content.problems):
        for m in pkgutil.iter_modules(package.__path__):
            mod = importlib.import_module(f"{package.__name__}.{m.name}")
            for name, fn in (getattr(mod, "OPS", None) or {}).items():
                out[f"{m.name}.{name}"] = fn
    return out


OPS_BY_ID = _op_tables()


_WHOLE = re.compile(r"-?\d+")
_DECIMAL = re.compile(r"-?\d+(\.\d*)?(e[+-]?\d+)?")


def _read(j: dict):
    """A shown value back as a value, from its ``text`` alone for the maths: a
    whole number as an int and a decimal as a float, as a model holds them (an op
    may treat ``int / int`` and SymPy's ``Integer / Integer`` differently)."""
    kind = j["kind"]
    if kind == "blank":
        return None
    if kind in ("truth", "label"):
        return j["value"]
    if kind == "number" and _WHOLE.fullmatch(j["text"]):
        return int(j["text"])
    if kind == "number" and _DECIMAL.fullmatch(j["text"]):
        return float(j["text"])
    if kind in ("number", "expression", "set"):
        names = {n: sympy.Symbol(n) for n in j["symbols"]}
        return sympy.parse_expr(j["text"], local_dict=names)
    if kind == "tuple":
        return tuple(_read(x) for x in j["items"])
    if kind == "list":
        return [_read(x) for x in j["items"]]
    if kind == "record":
        return {k: _read(x) for k, x in j["fields"].items()}
    raise AssertionError(f"unknown kind {kind!r}")


def _plain(v):
    """``v`` with each symbol swapped for a plain one of the same name: a model's
    symbols may carry assumptions (``real=True``), and a parsed one carries none."""
    return v.xreplace({x: sympy.Symbol(x.name) for x in v.free_symbols})


def _equal(a, b) -> bool:
    """The same value, in whatever form: ``6 - 6*x`` is ``6*(1 - x)``."""
    if isinstance(a, (tuple, list)):
        return (
            type(a) is type(b)
            and len(a) == len(b)
            and all(_equal(x, y) for x, y in zip(a, b))
        )
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_equal(a[k], b[k]) for k in a)
    if a is None or isinstance(a, (bool, str)):
        return a == b
    sa, sb = (_plain(sympy.sympify(v)) for v in (a, b))
    if sa == sb:
        return True
    if isinstance(sa, sympy.Expr) and isinstance(sb, sympy.Expr):
        return sympy.simplify(sa - sb) == 0
    return False


@cache
def _drawn(problem_id: str, seed: int) -> dict:
    return drawn_model(problem_id, seed)


def _pairs(body: dict, model) -> list[tuple[str, dict, object]]:
    """Every shown value beside the model's own: givens, an input's own values and
    results."""
    out = [(n, body["givens"][n], v) for n, v in model.givens.items()]
    for shown, ask in zip(body["asks"], model.asks, strict=True):
        out += [(n, shown["givens"][n], v) for n, v in ask.givens.items()]
        for sm, move in zip(shown["moves"], ask.moves, strict=True):
            for n, v in move.inputs.items():
                if "value" in sm["inputs"][n]:
                    out.append((n, sm["inputs"][n]["value"], v))
            out += [(n, sm["results"][n], v) for n, v in move.results.items()]
    return out


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("problem_id", sorted(MODELS))
def test_every_shown_value_reads_back_as_the_models(problem_id, seed):
    model = MODELS[problem_id].model(variant(problem_id, seed).params)
    for name, shown, value in _pairs(_drawn(problem_id, seed), model):
        assert _equal(_read(shown), value), (name, shown, value)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("problem_id", sorted(MODELS))
def test_the_shown_moves_redo_from_what_is_shown(problem_id, seed):
    body = _drawn(problem_id, seed)
    assert (body["problem_id"], body["seed"]) == (problem_id, seed)
    env = {}
    for given in [body["givens"]] + [a["givens"] for a in body["asks"]]:
        for name, j in given.items():
            env[name] = _read(j)
    for ask in body["asks"]:
        made = set()
        for move in ask["moves"]:
            op = OPS_BY_ID[move["op"]]
            inputs = {}
            for k, i in move["inputs"].items():
                if "ref" in i:
                    inputs[k] = env[i["ref"]]
                elif "refs" in i:
                    inputs[k] = tuple(env[r] for r in i["refs"])
                else:
                    inputs[k] = _read(i["value"])
            got = op(**inputs)
            assert len(got) == len(move["results"]), move["op"]
            for (name, shown), value in zip(move["results"].items(), got):
                where = (ask["key"], move["op"], name)
                assert _equal(value, _read(shown)), where
                env[name] = _read(shown)
                made.add(name)
        assert set(ask["answers"]) <= made


# ── value kinds ───────────────────────────────────────────────────────────────

x = sympy.Symbol("x")


@pytest.mark.parametrize(
    "value, want",
    [
        (None, {"kind": "blank"}),
        (True, {"kind": "truth", "value": True}),
        ("ge", {"kind": "label", "value": "ge"}),
        (3, {"kind": "number", "latex": "3", "text": "3", "symbols": []}),
        (0.25, {"kind": "number", "latex": "0.25", "text": "0.25", "symbols": []}),
        (
            sympy.sqrt(2) / 2,
            {
                "kind": "number",
                "latex": r"\frac{\sqrt{2}}{2}",
                "text": "sqrt(2)/2",
                "symbols": [],
            },
        ),
        (
            x**2 - 3 * x,
            {
                "kind": "expression",
                "latex": "x^{2} - 3 x",
                "text": "x**2 - 3*x",
                "symbols": ["x"],
            },
        ),
        (
            frozenset({3, -3}),
            {
                "kind": "set",
                "latex": r"\left\{-3, 3\right\}",
                "text": "FiniteSet(-3, 3)",
                "symbols": [],
            },
        ),
        (
            sympy.Union(sympy.Interval.open(-sympy.oo, -3), sympy.FiniteSet(1)),
            {
                "kind": "set",
                "latex": r"\left(-\infty, -3\right) \cup \left\{1\right\}",
                "text": "Union(FiniteSet(1), Interval.open(-oo, -3))",
                "symbols": [],
            },
        ),
        (
            (1, [2], {"a": "lt"}),
            {
                "kind": "tuple",
                "items": [
                    {"kind": "number", "latex": "1", "text": "1", "symbols": []},
                    {
                        "kind": "list",
                        "items": [
                            {"kind": "number", "latex": "2", "text": "2", "symbols": []}
                        ],
                    },
                    {
                        "kind": "record",
                        "fields": {"a": {"kind": "label", "value": "lt"}},
                    },
                ],
            },
        ),
    ],
)
def test_value_kinds(value, want):
    assert value_json(value) == want
    assert _equal(_read(want), value)


def test_a_value_of_an_unknown_type_is_loud():
    with pytest.raises(ModelJsonError, match="bytes"):
        value_json(b"raw")


# ── the route ─────────────────────────────────────────────────────────────────

PID = "hyperbola_properties"


def test_the_list_names_every_type_with_a_model(token):
    r = client.get("/api/models", headers=token)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["api_version"] == API_VERSION
    assert body["problem_ids"] == sorted(MODELS)
    assert body["count"] == len(MODELS)


def test_the_route_serves_the_drawn_model(token):
    r = client.get(f"/api/models/{PID}?seed=4", headers=token)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body.pop("api_version") == API_VERSION
    assert body == drawn_model(PID, 4)


def test_an_unknown_type_is_a_404(token):
    r = client.get("/api/models/nope?seed=1", headers=token)
    assert r.status_code == 404
    assert r.json()["detail"] == "no problem type 'nope'"


def test_a_type_without_a_model_is_a_404_that_says_so(token):
    pid = min(set(PROBLEMS) - set(MODELS))
    r = client.get(f"/api/models/{pid}?seed=1", headers=token)
    assert r.status_code == 404
    body = r.json()
    assert body["api_version"] == API_VERSION
    assert "has no structured model yet" in body["detail"]
    assert "GET /api/models" in body["detail"]


@pytest.mark.parametrize("seed", ["", "?seed=0", "?seed=1000000000", "?seed=x"])
def test_a_seed_out_of_bounds_is_a_422(token, seed):
    r = client.get(f"/api/models/{PID}{seed}", headers=token)
    assert r.status_code == 422, r.text
    assert r.json()["api_version"] == API_VERSION


def test_a_seed_out_of_scope_is_a_422(token, monkeypatch):
    monkeypatch.setitem(PREDICATES, PID, lambda instance: ["drawn too close"])
    r = client.get(f"/api/models/{PID}?seed=1", headers=token)
    assert r.status_code == 422
    assert r.json()["detail"] == f"{PID} seed 1: drawn too close"


def test_the_route_wants_a_token(token):
    assert client.get(f"/api/models/{PID}?seed=1").status_code == 401
    assert client.get("/api/models").status_code == 401
