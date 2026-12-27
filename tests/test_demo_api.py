"""
The JSON API — ``demo.api``.

What these pin:

- it is off unless tokens are configured, and every route needs one;
- the memo is withheld unless asked for, so a blind solve is the default;
- a seed range is bounded, because every seed in it is a live generation;
- a variant comes back as the generators' own values, with what has no JSON form
  written as its own text rather than crashing the request.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from demo.api import MAX_BODY_BYTES, MAX_SEEDS, BadTokensSetting, _jsonable
from demo.app import app
from worksheets.generate import PROBLEMS
from worksheets.variants import variant

FLAT = "quadratic_inequality"
COMPOUND = "hyperbola_properties"
SYMPY_PARAMS = "trig_graph_analysis"  # draws SymPy sets, which have no JSON form

client = TestClient(app)


@pytest.fixture
def token(monkeypatch):
    monkeypatch.setenv("PIT_API_TOKENS", "sam:s3cret,pipeline:other")
    return {"Authorization": "Bearer s3cret"}


@pytest.fixture
def off(monkeypatch):
    monkeypatch.delenv("PIT_API_TOKENS", raising=False)


ROUTES = ["/api/problems", f"/api/variants/{FLAT}?seeds=1"]


@pytest.mark.parametrize("route", ROUTES)
def test_the_api_is_off_where_no_token_is_configured(off, route):
    # a box that was never meant to serve this must not quietly do so
    assert client.get(route).status_code == 503


@pytest.mark.parametrize("route", ROUTES)
def test_every_route_wants_a_token(token, route):
    assert client.get(route).status_code == 401
    assert (
        client.get(route, headers={"Authorization": "Basic s3cret"}).status_code == 401
    )
    assert (
        client.get(route, headers={"Authorization": "Bearer nope"}).status_code == 403
    )
    assert client.get(route, headers=token).status_code == 200


def test_the_catalogue_lists_the_whole_library(token):
    body = client.get("/api/problems", headers=token).json()
    assert body["count"] == len(PROBLEMS)
    assert {p["problem_id"] for p in body["problems"]} == set(PROBLEMS)


def test_the_catalogue_says_where_a_type_is_used(token):
    body = client.get("/api/problems", headers=token).json()
    listing = {p["problem_id"]: p for p in body["problems"]}
    assert any(p["used_in"] for p in listing.values())
    compound = listing[COMPOUND]
    assert [p["suffix"] for p in compound["parts"]]
    assert compound["marks"] == sum(p["marks"] for p in compound["parts"])


def test_a_variant_is_the_library_layers_own_values(token):
    body = client.get(f"/api/variants/{FLAT}?seeds=7&memo=1", headers=token).json()
    (got,) = body["variants"]
    want = variant(FLAT, 7)
    assert got["instruction"] == want.instruction
    assert got["display_math"] == want.display_math
    assert got["memo_steps"] == list(want.memo_steps)
    assert got["params"] == _jsonable(want.params)


def test_the_memo_is_withheld_unless_asked_for(token):
    plain = client.get(f"/api/variants/{FLAT}?seeds=7", headers=token).json()
    assert "memo_steps" not in plain["variants"][0]
    revealed = client.get(f"/api/variants/{FLAT}?seeds=7&memo=1", headers=token).json()
    assert revealed["variants"][0]["memo_steps"]


def test_a_compounds_memo_is_withheld_part_by_part(token):
    plain = client.get(f"/api/variants/{COMPOUND}?seeds=7", headers=token).json()
    parts = plain["variants"][0]["parts"]
    assert parts and all("memo_steps" not in p for p in parts)
    with_memo = client.get(
        f"/api/variants/{COMPOUND}?seeds=7&memo=1", headers=token
    ).json()
    assert all(p["memo_steps"] for p in with_memo["variants"][0]["parts"])


def test_a_diagram_is_named_but_not_sent_unless_asked_for(token):
    plain = client.get(f"/api/variants/{COMPOUND}?seeds=7", headers=token).json()
    assert plain["variants"][0]["has_diagram"] is True
    full = client.get(
        f"/api/variants/{COMPOUND}?seeds=7&diagrams=1", headers=token
    ).json()
    assert full["variants"][0]["graph_svg"].lstrip().startswith("<svg")


def test_a_drawn_value_with_no_json_form_is_written_as_text(token):
    # SymPy sets and expressions reach the params; the ask must answer, not 500
    body = client.get(f"/api/variants/{SYMPY_PARAMS}?seeds=1", headers=token)
    assert body.status_code == 200
    assert body.json()["variants"][0]["params"]


@pytest.mark.parametrize(
    "spec,seeds",
    [("1-4", [1, 2, 3, 4]), ("3,9,40", [3, 9, 40]), ("1-2,7", [1, 2, 7])],
)
def test_seeds_can_be_a_range_or_a_list(token, spec, seeds):
    body = client.get(f"/api/variants/{FLAT}?seeds={spec}", headers=token).json()
    assert [v["seed"] for v in body["variants"]] == seeds
    assert body["seeds_asked"] == len(seeds)


@pytest.mark.parametrize(
    "spec", ["", "1-", "abc", "5-2", "0-3", f"1-{MAX_SEEDS + 1}", "-4"]
)
def test_an_ask_that_is_unbounded_or_unreadable_is_refused(token, spec):
    assert (
        client.get(f"/api/variants/{FLAT}?seeds={spec}", headers=token).status_code
        == 422
    )


@pytest.mark.parametrize(
    "spec",
    [
        "1-1000000000",  # refused before the range is spelled out
        ",".join(["1-150"] * 2),  # the count adds up across pieces
        "1" * 5000,  # past what int() will read: a 422, not a 500
        f"1-{'9' * 10}",
    ],
)
def test_a_huge_ask_is_refused_without_being_built(token, spec):
    reply = client.get(f"/api/variants/{FLAT}?seeds={spec}", headers=token)
    assert reply.status_code == 422
    assert "limit" in reply.json()["detail"] or "digits" in reply.json()["detail"]


def test_an_unknown_type_is_a_404(token):
    assert client.get("/api/variants/nope?seeds=1", headers=token).status_code == 404


def test_a_malformed_token_setting_is_loud(monkeypatch):
    monkeypatch.setenv("PIT_API_TOKENS", "no-colon-here")
    with pytest.raises(ValueError, match="name:token"):
        client.get("/api/problems")


def test_a_malformed_token_setting_keeps_the_token_out_of_the_log(monkeypatch):
    monkeypatch.setenv("PIT_API_TOKENS", "sam:s3cret,bare-t0ken")
    with pytest.raises(BadTokensSetting) as e:
        client.get("/api/problems")
    assert "entry 2" in str(e.value) and "t0ken" not in str(e.value)


def test_a_token_that_is_not_ascii_is_a_wrong_token(token):
    sent = {"Authorization": "Bearer s3crét".encode("latin-1")}
    assert client.get("/api/problems", headers=sent).status_code == 403


@pytest.mark.parametrize("spec", ["²", "٣", "1-٣"])
def test_a_seed_is_written_in_the_digits_0_to_9(token, spec):
    r = client.get(
        "/api/variants/quadratic_inequality", params={"seeds": spec}, headers=token
    )
    assert r.status_code == 422 and "want" in r.json()["detail"]


# what Python's JSON reader takes and its writer refuses, where the field can't hold it
UNWRITABLE = {
    "nan": '{"problem_id": "x", "seed": NaN, "answers": []}',
    "infinity": '{"problem_id": "x", "seed": 1, "answers": Infinity}',
    "surrogate": '{"problem_id": "\\ud800", "seed": 1, "answers": []}',
}


@pytest.mark.parametrize("body", UNWRITABLE.values(), ids=UNWRITABLE)
def test_a_refusal_does_not_repeat_what_was_sent(token, body):
    r = client.post("/api/grade", content=body, headers=token | JSON)
    assert r.status_code == 422, r.text
    (error,) = r.json()["detail"]
    assert "input" not in error and error["loc"] and error["msg"]


def test_a_value_with_no_utf8_form_is_unreadable_not_a_crash(token):
    steps = client.get("/api/answer_format/quadratic_inequality", headers=token).json()[
        "steps"
    ]
    answers = ", ".join(['{"value": "\\ud83d"}'] * len(steps))
    body = (
        f'{{"problem_id": "quadratic_inequality", "seed": 1, "answers": [{answers}]}}'
    )
    r = client.post("/api/grade", content=body, headers=token | JSON)
    assert r.status_code == 200, r.text
    assert not any(s["value_read"] for s in r.json()["steps"])


def _grade_body(pad: int) -> str:
    head = '{"problem_id": "nope", "seed": 1, "answers": [], "pad": "'
    return head + "x" * pad + '"}'


JSON = {"content-type": "application/json"}


def test_a_body_past_the_limit_is_a_413_before_it_is_parsed(token):
    big = _grade_body(MAX_BODY_BYTES)
    reply = client.post("/api/grade", content=big, headers=token | JSON)
    assert reply.status_code == 413
    assert str(MAX_BODY_BYTES) in reply.json()["detail"]
    assert reply.headers["X-Content-Type-Options"] == "nosniff"


def test_a_streamed_body_past_the_limit_is_counted_and_refused(token):
    def chunks():  # no Content-Length: sent chunked
        for _ in range(8):
            yield b"x" * (MAX_BODY_BYTES // 4)

    reply = client.post("/api/grade", content=chunks(), headers=token | JSON)
    assert reply.status_code == 413


def test_a_body_within_the_limit_reaches_the_route(token):
    reply = client.post("/api/grade", content=_grade_body(1000), headers=token | JSON)
    assert reply.status_code == 404  # the route's own answer: no type 'nope'
