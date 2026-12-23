"""
``POST /api/check/{problem_id}?seed=``: a student's values, checked move by move.

The verdicts are recomputed here from what ``/api/models`` shows (its moves, op
ids and values) and the values sent, by replaying each op from the catalogue on
the student's own values: never from ``model.check`` itself. Values go in as a
student types them, in maths notation (``(3 ; 4)``, ``x ∈ (−3 ; −1]``, ``2 or 6``),
written by this file's own writer.
"""

from __future__ import annotations

import re

import pytest
import sympy
from fastapi.testclient import TestClient

from content.model_catalogue import MODELS
from content.scope_predicates import PREDICATES
from demo.api import API_VERSION
from demo.app import app
from tests.test_api_models import OPS_BY_ID, _drawn, _equal, _read
from tests.test_maths_reader import _interval
from worksheets.grading import UnreadableValueError, ValueOverLimitError, read_value

client = TestClient(app)
AUTH = {"Authorization": "Bearer s3cret"}
TYPES = sorted(MODELS)


@pytest.fixture
def token(monkeypatch):
    monkeypatch.setenv("PIT_API_TOKENS", "sam:s3cret")


def _post(problem_id: str, seed: int, values: dict, reveal: bool = True):
    return client.post(
        f"/api/check/{problem_id}?seed={seed}",
        json={"values": values, "reveal": reveal},
        headers=AUTH,
    )


# ── writing a value as a student types it ─────────────────────────────────────

_WORD = re.compile(r"[A-Za-z_]{2,}")


def _number(v) -> str | None:
    """A number or expression the way it is typed: SymPy's own ``str`` already is,
    as long as the only function is sqrt and every letter stands alone."""
    if isinstance(v, bool) or not isinstance(v, int | float | sympy.Expr):
        return None
    if isinstance(v, sympy.Expr) and (v.has(sympy.E) or v.has(sympy.zoo)):
        return None
    s = str(v)
    if _WORD.search(s.replace("sqrt", "")):
        return None
    try:  # a power with a letter in it (2**x) is past the reader's grammar
        read_value(s)
    except (UnreadableValueError, ValueOverLimitError):
        return None
    return s


def _is_number(v) -> bool:
    return (
        isinstance(v, int | float)
        and not isinstance(v, bool)
        or (isinstance(v, sympy.Expr) and v.is_number)
    )


def _typed(v):
    """``v`` as a student sends it, or None where this writer has no form for it
    (a log, a trig function, a name longer than a letter)."""
    if isinstance(v, bool | str):
        return v
    if isinstance(v, tuple) and v and all(map(_is_number, v)):
        parts = [_number(x) for x in v]
        return None if None in parts else f"({' ; '.join(parts)})"
    if isinstance(v, frozenset) and v and all(map(_is_number, v)):
        parts = [_number(x) for x in v]
        return None if None in parts else " or ".join(parts)
    if isinstance(v, tuple | list | frozenset):
        parts = [_typed(x) for x in v]
        return None if not parts or None in parts else parts
    if isinstance(v, dict):
        parts = {k: _typed(x) for k, x in v.items()}
        return None if None in parts.values() else parts
    if (
        isinstance(v, sympy.FiniteSet)
        and v.args
        and all(isinstance(a, sympy.Tuple) for a in v.args)
    ):
        parts = [_typed(tuple(a)) for a in v.args]
        return None if None in parts else " and ".join(parts)
    if isinstance(v, sympy.Set):
        return _interval(v)
    return _number(v)


# ── replaying the shown moves ─────────────────────────────────────────────────


def _givens(body: dict) -> dict:
    env = {}
    for given in [body["givens"]] + [a["givens"] for a in body["asks"]]:
        env.update({name: _read(j) for name, j in given.items()})
    return env


def _moves(body: dict):
    for ask in body["asks"]:
        for move in ask["moves"]:
            yield ask, move


def _inputs(move: dict, env: dict) -> dict:
    out = {}
    for k, i in move["inputs"].items():
        if "ref" in i:
            out[k] = env[i["ref"]]
        elif "refs" in i:
            out[k] = tuple(env[r] for r in i["refs"])
        else:
            out[k] = _read(i["value"])
    return out


def _follow(move: dict, env: dict) -> list | None:
    """What the move gives from ``env``, or None where its op can't run on it."""
    try:
        return list(OPS_BY_ID[move["op"]](**_inputs(move, env)))
    except Exception:  # the op refusing a student's value: no follow-through
        return None


def _replay(body: dict, sent: dict) -> list[tuple[str, str, str, str]]:
    """(ask, op, name, status) per result, from the shown moves and the values
    ``sent`` (as SymPy), by the rule /api/check states."""
    env, out = _givens(body), []
    for ask, move in _moves(body):
        followed = _follow(move, env)
        for n, (name, shown) in enumerate(move["results"].items()):
            expected = _read(shown)
            f = None if followed is None else followed[n]
            if name not in sent:
                status = "missing"
                env[name] = expected if f is None else f
            else:
                env[name] = value = sent[name]
                if _equal(value, expected):
                    status = "correct"
                elif f is not None and _equal(value, f):
                    status = "follow_through"
                else:
                    status = "wrong"
            out.append((ask["key"], move["op"], name, status))
    return out


def _verdicts(response) -> list[tuple[str, str, str, str]]:
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["api_version"] == API_VERSION
    return [(v["ask"], v["op"], v["name"], v["status"]) for v in body["verdicts"]]


# ── every type: right values, then one mistake carried through ────────────────


@pytest.mark.parametrize("problem_id", TYPES)
def test_the_models_own_values_typed_in_are_correct(problem_id, token):
    body = _drawn(problem_id, 1)
    shown = {
        name: _read(j)
        for _, move in _moves(body)
        for name, j in move["results"].items()
    }
    typed = {n: t for n, v in shown.items() if (t := _typed(v)) is not None}
    got = _verdicts(_post(problem_id, 1, typed))
    for ask, op, name, status in got:
        assert status == ("correct" if name in typed else "missing"), (ask, op, name)
    assert [g[:3] for g in got] == [
        (a["key"], m["op"], n) for a, m in _moves(body) for n in m["results"]
    ]


def _first_number(body: dict):
    for _, move in _moves(body):
        for name, j in move["results"].items():
            v = _read(j)
            if _is_number(v) and _typed(v + 1) is not None:
                return name, v + 1
    return None


def _carried(problem_id: str) -> tuple[list, list, str]:
    """The first numeric result sent one too big, and every later result as what
    its move gives from the student's values so far: the verdicts served, the
    verdicts replaying the shown moves on those values gives, and the name got
    wrong."""
    body = _drawn(problem_id, 1)
    first = _first_number(body)
    if first is None:
        pytest.skip("no numeric result to get wrong")
    wrong_name, wrong = first
    env, sent, typed, seen = _givens(body), {}, {}, False
    for _, move in _moves(body):
        followed = _follow(move, env)
        for n, (name, shown) in enumerate(move["results"].items()):
            if name == wrong_name:
                value, seen = wrong, True
            elif seen and followed is not None:
                value = followed[n]
            else:
                value = _read(shown)
            env[name] = value
            if (t := _typed(value)) is not None:
                sent[name], typed[name] = value, t
            else:  # not typed, so not sent: missing, which reads what the move gives
                env[name] = _read(shown) if followed is None else followed[n]
    return _verdicts(_post(problem_id, 1, typed)), _replay(body, sent), wrong_name


@pytest.mark.parametrize("problem_id", TYPES)
def test_a_mistake_carried_through_earns_follow_through(problem_id, token):
    got, want, wrong_name = _carried(problem_id)
    assert got == want
    # a name can recur in a later ask (the same quantity again): its first is wrong
    assert next(s for _, _, name, s in got if name == wrong_name) == "wrong"


@pytest.mark.parametrize(
    "problem_id", ["arith_series_term_sum_sigma", "circle_diameter_tangent"]
)
def test_follow_through_shows_where_a_mistake_feeds_later_moves(problem_id, token):
    """So the test above cannot pass on 'wrong' and 'correct' alone: in these
    types the first numeric result feeds later moves."""
    got, _, _ = _carried(problem_id)
    assert sum(s == "follow_through" for *_, s in got) >= 2


# ── the reveal, the unreadable, the bounds ────────────────────────────────────

PID = "hyperbola_properties"


def test_the_reveal_shows_expected_and_followed_values(token):
    body = _drawn(PID, 4)
    plain = _post(PID, 4, {}, reveal=False).json()["verdicts"]
    assert all(set(v) == {"ask", "op", "name", "status"} for v in plain)
    shown = {n: j for _, m in _moves(body) for n, j in m["results"].items()}
    for v in _post(PID, 4, {}).json()["verdicts"]:
        assert v["status"] == "missing"
        assert v["expected"] == shown[v["name"]]
        assert v["followed"] == shown[v["name"]]  # from the givens, as the model


def _a_number_result(problem_id: str) -> str:
    body = _drawn(problem_id, 1)
    for _, move in _moves(body):
        for name, j in move["results"].items():
            if j["kind"] == "number":
                return name
    raise AssertionError(f"{problem_id}: no number result")


def test_a_letter_where_a_number_belongs_is_unreadable(token):
    name = _a_number_result(PID)
    got = _post(PID, 1, {name: "y"}).json()["verdicts"]
    (v,) = [v for v in got if v["name"] == name]
    assert (v["status"], v["why"]) == ("unreadable", "want a number")


def test_text_outside_the_grammar_is_unreadable_and_named(token):
    name = _a_number_result(PID)
    got = _post(PID, 1, {name: "__import__('os')"}).json()["verdicts"]
    (v,) = [v for v in got if v["name"] == name]
    assert v["status"] == "unreadable" and v["why"]


def test_a_json_number_reads_as_its_digits(token):
    body = _drawn(PID, 1)
    for _, move in _moves(body):
        for name, j in move["results"].items():
            v = _read(j)
            if isinstance(v, int | sympy.Integer):
                got = _post(PID, 1, {name: int(v)}).json()["verdicts"]
                assert [x["status"] for x in got if x["name"] == name] == ["correct"]
                return
    pytest.skip("no whole-number result")


def test_a_name_the_model_lacks_is_a_422(token):
    r = _post(PID, 1, {"no_such_result": "1"})
    assert r.status_code == 422
    assert "no_such_result" in r.json()["detail"]


def test_a_value_over_the_length_limit_is_a_422(token):
    name = _a_number_result(PID)
    r = _post(PID, 1, {name: "1+" * 150 + "1"})
    assert r.status_code == 422
    assert "length" in r.json()["detail"]


def test_more_values_than_any_model_has_is_a_422(token):
    r = _post(PID, 1, {f"v{i}": "1" for i in range(101)})
    assert r.status_code == 422


def test_values_must_be_an_object(token):
    r = client.post(f"/api/check/{PID}?seed=1", json={"values": ["1"]}, headers=AUTH)
    assert r.status_code == 422


def test_an_unknown_type_is_a_404(token):
    assert _post("no_such_type", 1, {}).status_code == 404


def test_a_type_without_a_model_is_a_404_that_says_so(token):
    from worksheets.generate import PROBLEMS

    pid = next(p for p in sorted(PROBLEMS) if p not in MODELS)
    r = _post(pid, 1, {})
    assert r.status_code == 404
    assert "has no structured model yet" in r.json()["detail"]


@pytest.mark.parametrize("seed", ["0", "1000000000", "x"])
def test_a_seed_out_of_bounds_is_a_422(token, seed):
    r = client.post(f"/api/check/{PID}?seed={seed}", json={"values": {}}, headers=AUTH)
    assert r.status_code == 422


def test_a_seed_out_of_scope_is_a_422(token, monkeypatch):
    monkeypatch.setitem(PREDICATES, PID, lambda instance: ["drawn too close"])
    r = _post(PID, 1, {})
    assert r.status_code == 422
    assert r.json()["detail"] == f"{PID} seed 1: drawn too close"


def test_the_route_wants_a_token(token):
    r = client.post(f"/api/check/{PID}?seed=1", json={"values": {}})
    assert r.status_code == 401


def test_the_briefs_example_holds(token):
    """docs/api-brief.md's example, as served."""
    values = {
        "x_asymptote": "4",
        "y_asymptote": "8",
        "m_x": "4",
        "m_y": "8",
        "solution_set": "3 ≤ x < 4",
        "a_prime": "(−7 ; 12)",
    }
    got = {n: s for _, _, n, s in _verdicts(_post(PID, 4, values, reveal=False))}
    assert {n: got[n] for n in values} == {
        "x_asymptote": "correct",
        "y_asymptote": "wrong",
        "m_x": "correct",
        "m_y": "follow_through",
        "solution_set": "correct",
        "a_prime": "correct",
    }
    assert got["d_y"] == "missing"


# ── the notation follows the type's syllabus ──────────────────────────────────

CAMBRIDGE_PID = "fraction_tree_complete"  # on the 0580 specimen Paper 4


def _a_decimal(problem_id: str, seed: int) -> tuple[str, str]:
    """A result whose shown value is a fraction with an exact decimal: its name and
    that decimal with a point."""
    for v in _post(problem_id, seed, {}).json()["verdicts"]:
        x = _read(v["expected"])
        if isinstance(x, sympy.Rational) and not x.is_integer:
            q = x.q
            while q % 2 == 0:
                q //= 2
            while q % 5 == 0:
                q //= 5
            if q == 1:
                places = len(str(x.q)) + 2
                return v["name"], f"{float(x):.{places}f}".rstrip("0")
    raise AssertionError(f"{problem_id} seed {seed} shows no exact decimal")


def test_the_reply_names_its_notation(token):
    assert _post(PID, 1, {}).json()["notation"] == "nsc"
    assert _post(CAMBRIDGE_PID, 1, {}).json()["notation"] == "cambridge"


def test_a_cambridge_type_reads_a_decimal_point_not_a_comma(token):
    name, point = _a_decimal(CAMBRIDGE_PID, 1)
    comma = point.replace(".", ",")

    def status(typed):
        got = _post(CAMBRIDGE_PID, 1, {name: typed}).json()["verdicts"]
        return next(v for v in got if v["name"] == name)["status"]

    assert status(point) == "correct"
    assert status(comma) == "unreadable"  # 2,5 is not a Cambridge decimal
