"""A read-only JSON view of the library, for someone auditing it at scale.

The site's own pages are for a reader: one variant, rendered, with the maths typeset.
This is the other audience — a pipeline that wants to ask "show me two hundred draws
of this one problem type" and read the values. Same generators, same live generation,
no stored pool; only the shape of the answer differs.

Three things are deliberate:

**The unit is the problem type, not the page.** ``problem_id`` + ``seed`` addresses a
variant, and a finding reported against that pair is reproducible by asking again.
It is a different address from the site's, where a seed names a whole page.

**The memo is withheld unless asked for.** ``memo=1`` reveals it. The default is a
problem with no answer attached, so the honest path — solve it yourself, then compare
— is the path of least resistance, and a pipeline that wants to check our memo against
its own working has to say so.

**The maths is unrendered LaTeX.** Typesetting is the expensive half of a page and
useless to a machine reader.

Access is a bearer token per person, listed in ``PIT_API_TOKENS``. That is not a login:
there is no account, nothing stored about anybody, and no password to reset. It exists
so the endpoints are attributable and revocable one at a time. With none configured the
API is off, so a box that was never meant to serve it does not quietly do so.
"""

from __future__ import annotations

import logging
import os
import re
import secrets
import time
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from markdown_it import MarkdownIt
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from content.model_catalogue import MODELS, NoModelError, family
from content.op_catalogue import GRAPH_RELATION, catalogue
from demo.guard import GenerationTimedOut, Guard
from problem_instantiation_tool.exceptions import ProblemNotFoundError
from worksheets.generate import PROBLEMS
from worksheets.grading import (
    GradeRequestError,
    SeedOutOfScopeError,
    answer_format,
    grade,
)
from worksheets.model_check import CheckRequestError, checked
from worksheets.model_json import drawn_model
from worksheets.paper import DRAFT_PAPERS, PAPERS
from worksheets.variants import Variant, variants

# in every reply under /api, errors included; docs/api-brief.md "Changelog" says what
# each one changed. The minor number moves when something is added or newly refused,
# the major one when a request that worked would now be read differently.
API_VERSION = "1.3"
MAX_SEEDS = 200  # per request: every one of them is a live generation
MAX_SEED_DIGITS = 9  # a seed is a number to type, not a payload
# a /grade body at its largest (30 answers of 200-character values and 300-character
# reasons) is about 16 KiB of JSON
MAX_BODY_BYTES = 32 * 1024
# a whole request's time, under nginx's 120 s for /api/; each draw or grading inside
# it is held to the site's own per-page limit as well (PIT_GENERATION_TIMEOUT)
MAX_REQUEST_SECONDS = 100
# ASCII digits only: "²" is a digit to str.isdigit and \d takes "٣"
_ONE = re.compile(r"[0-9]+")
_RANGE = re.compile(r"([0-9]+)-([0-9]+)")

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


def _under_api(path: str) -> bool:
    return path == router.prefix or path.startswith(router.prefix + "/")


def _versioned(body: dict) -> dict:
    """A reply as sent: ``api_version`` first, then the route's own keys."""
    return {"api_version": API_VERSION, **body}


# ── what an error looks like ──────────────────────────────────────────────────
# Installed on the app (demo/app.py ERROR_HANDLERS), since a router has no handlers
# of its own. Under /api an error is the usual {"detail": ...} plus the version;
# anywhere else the body has no version, and is otherwise FastAPI's or Starlette's.


async def refused(request: Request, e: StarletteHTTPException):
    if not _under_api(request.url.path):
        return await http_exception_handler(request, e)
    return JSONResponse(
        _versioned({"detail": e.detail}), status_code=e.status_code, headers=e.headers
    )


async def unreadable(request: Request, e: RequestValidationError):
    # Without pydantic's "input", which repeats what was sent: a value JSON can't
    # write back (NaN, half of a surrogate pair) would turn the refusal into a 500.
    errors = [{k: v for k, v in err.items() if k != "input"} for err in e.errors()]
    body = {"detail": jsonable_encoder(errors)}
    if _under_api(request.url.path):
        body = _versioned(body)
    return JSONResponse(body, status_code=422)


def crashed(request: Request, e: Exception):
    """A bug of ours. Starlette logs the traceback and re-raises after this reply;
    the reply names nothing of the error."""
    if not _under_api(request.url.path):
        return PlainTextResponse("Internal Server Error", status_code=500)
    return JSONResponse(
        _versioned({"detail": "a bug of ours stopped this request; please report it"}),
        status_code=500,
    )


ERROR_HANDLERS = {
    StarletteHTTPException: refused,
    RequestValidationError: unreadable,
    Exception: crashed,
}


# ── how much a request may send ───────────────────────────────────────────────


class BodyLimit:
    """Refuses an ``/api`` request whose body is past ``MAX_BODY_BYTES`` with a 413,
    by its Content-Length where it sends one and by counting where it streams
    without one, so no body is read whole before its size is known. nginx caps the
    same location in front of it (``client_max_body_size``); this holds without it.
    """

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not _under_api(scope["path"]):
            await self.app(scope, receive, send)
            return
        declared = dict(scope["headers"]).get(b"content-length")
        if declared is not None and (
            not declared.isdigit() or int(declared) > MAX_BODY_BYTES
        ):
            await self._refuse(scope, receive, send)
            return
        # read it here, counting, and hand the app the body read: a body is small
        # by now or refused, so holding it costs at most MAX_BODY_BYTES
        chunks, seen = [], 0
        while True:
            message = await receive()
            if message["type"] != "http.request":  # the client went away
                await self.app(scope, _replay([message]), send)
                return
            chunks.append(message.get("body", b""))
            seen += len(chunks[-1])
            if seen > MAX_BODY_BYTES:
                await self._refuse(scope, receive, send)
                return
            if not message.get("more_body"):
                break
        body = {"type": "http.request", "body": b"".join(chunks), "more_body": False}
        await self.app(scope, _replay([body], then=receive), send)

    @staticmethod
    async def _refuse(scope, receive, send):
        reply = JSONResponse(
            _versioned({"detail": f"a request body is at most {MAX_BODY_BYTES} bytes"}),
            status_code=413,
        )
        await reply(scope, receive, send)


def _replay(messages: list[dict], then=None):
    """A ``receive`` that hands out ``messages`` and then defers to ``then`` (for
    the disconnect a streaming reply waits on)."""
    queue = list(messages)

    async def receive():
        if queue:
            return queue.pop(0)
        if then is None:
            return {"type": "http.disconnect"}
        return await then()

    return receive


# ── who is asking ─────────────────────────────────────────────────────────────


class BadTokensSetting(ValueError):
    """``PIT_API_TOKENS`` has an entry that isn't ``name:token``."""


def _tokens() -> dict[str, str]:
    """``PIT_API_TOKENS`` read as ``name:token`` pairs, comma-separated.

    Read per request rather than cached: revoking a token is then an edit to the
    environment and a restart, not a deploy.
    """
    raw = os.environ.get("PIT_API_TOKENS", "").strip()
    pairs = {}
    items = [i.strip() for i in raw.split(",") if i.strip()]
    for n, item in enumerate(items, 1):
        name, sep, token = item.partition(":")
        if not sep or not token:
            # by position: the entry may be a bare token, and this goes to the log
            raise BadTokensSetting(f"PIT_API_TOKENS: entry {n} is not name:token")
        pairs[name] = token
    return pairs


def caller(request: Request) -> str:
    """The name behind the request's bearer token, or a refusal."""
    known = _tokens()
    if not known:
        raise HTTPException(503, "the JSON API is not configured on this box")
    header = request.headers.get("authorization", "")
    scheme, _, offered = header.partition(" ")
    if scheme.lower() != "bearer" or not offered:
        raise HTTPException(401, "send Authorization: Bearer <token>")
    # compare every token, so the reply time says nothing about which one matched
    # As bytes (Starlette reads a header as Latin-1): compare_digest raises on a str
    # that isn't ASCII.
    sent = offered.encode("latin-1")
    matched = [n for n, t in known.items() if secrets.compare_digest(t.encode(), sent)]
    if not matched:
        raise HTTPException(403, "that token is not one of ours")
    return matched[0]


Caller = Annotated[str, Depends(caller)]


# ── how long a request may run ────────────────────────────────────────────────


def _guard(request: Request) -> Guard:
    """The site's generation guard (``demo.guard``): on the box, work run through it
    happens in a process that is killed past the time limit, so a draw or a grading
    that never ends costs its limit and not a worker. Off (no limit) locally."""
    return request.app.state.guard


Guarded = Annotated[Guard, Depends(_guard)]


def _too_slow(what: str, guard: Guard) -> HTTPException:
    return HTTPException(
        503,
        f"{what} ran past {guard.timeout:g} s and was stopped. It will do the same "
        "again: it is our bug, so please report it",
    )


# ── what there is ─────────────────────────────────────────────────────────────


# what a draft paper's entry says of its seeds: drafts change freely (AGENTS.md)
UNSTABLE_SEEDS = (
    "a draft: its slots and what its seeds draw may change without notice, "
    "so a finding made against it may not reproduce later"
)


def _used_in(drafts: bool) -> dict[str, list[str]]:
    """Where each type sits on a paper: the served papers, and the drafts too
    when asked, each draft slot marked as one."""
    used: dict[str, list[str]] = {}
    papers = [(PAPERS, "")] + ([(DRAFT_PAPERS, " (draft)")] if drafts else [])
    for specs, mark in papers:
        for pid, spec in specs.items():
            for slot in spec.slots:
                if slot.problem_id:
                    where = f"{pid} Q{slot.number}{mark}"
                    used.setdefault(slot.problem_id, []).append(where)
    return used


@lru_cache(maxsize=1)
def _catalogue() -> list[dict]:
    """Every problem type, with what it is worth (``used_in`` is added per request).

    Built from one draw each: a type's shape — compound or flat, which parts, whether
    it carries a diagram — is a property of the type, not of the seed.
    """
    listing = []
    for problem_id in sorted(PROBLEMS):
        (v,) = variants(problem_id, [1]).variants
        listing.append(
            {
                "problem_id": problem_id,
                "marks": v.marks,
                "has_diagram": v.graph_svg is not None,
                "parts": [
                    {"suffix": p.suffix, "key": p.part, "marks": p.marks}
                    for p in v.parts
                ],
            }
        )
    return listing


@router.get("/problems")
def problems(who: Caller, drafts: bool = False) -> dict:
    """The library: every problem type that can be asked for by seed, and the
    papers each is on. ``drafts=1`` adds the draft papers (``DRAFT_PAPERS``), not
    served on the site: their slots join ``used_in`` marked ``(draft)``, and
    ``draft_papers`` lists each, labelled as unstable seeds."""
    used = _used_in(drafts)
    listing = [{**t, "used_in": used.get(t["problem_id"], [])} for t in _catalogue()]
    body = {"count": len(listing), "problems": listing}
    if drafts:
        body["draft_papers"] = [
            {
                "paper_id": pid,
                "slots": len(spec.slots),
                "seeds": "unstable",
                "why": UNSTABLE_SEEDS,
            }
            for pid, spec in sorted(DRAFT_PAPERS.items())
        ]
    return _versioned(body)


# ── one type, many seeds ──────────────────────────────────────────────────────


def _seeds(spec: str) -> list[int]:
    """``"1-200"`` or ``"3,9,40"`` as concrete seeds, refusing an unbounded ask.

    The count is checked as each piece is read, before a range is spelled out, so
    ``1-1000000000`` costs nothing; a seed's digits are capped before ``int`` sees
    them, so a five-thousand-digit seed is a 422, not a 500.
    """
    wanted: list[int] = []
    for piece in (p.strip() for p in spec.split(",") if p.strip()):
        span = _RANGE.fullmatch(piece)
        if span:
            lo, hi = _seed(span[1], piece), _seed(span[2], piece)
            if hi < lo:
                raise HTTPException(422, f"seeds {piece!r} runs backwards")
            count = hi - lo + 1
        elif _ONE.fullmatch(piece):
            lo = hi = _seed(piece, piece)
            count = 1
        else:
            raise HTTPException(422, f"seeds {piece!r}: want '1-200' or '3,9,40'")
        if len(wanted) + count > MAX_SEEDS:
            raise HTTPException(
                422,
                f"{len(wanted) + count} or more seeds asked for; "
                f"{MAX_SEEDS} at a time is the limit",
            )
        wanted.extend(range(lo, hi + 1))
    if not wanted:
        raise HTTPException(422, "say which seeds, e.g. seeds=1-50")
    if any(s < 1 for s in wanted):
        raise HTTPException(422, "seeds start at 1")
    return wanted


def _seed(digits: str, piece: str) -> int:
    if len(digits) > MAX_SEED_DIGITS:
        raise HTTPException(
            422, f"seeds {piece!r}: a seed has at most {MAX_SEED_DIGITS} digits"
        )
    return int(digits)


def _jsonable(value):
    """A drawn value as JSON, writing what has no JSON form as its own text.

    Params are whatever the generator drew, and some of that is SymPy — an
    ``Interval``, a ``Half``, a trig expression. There is no JSON for those, and
    inventing a structured encoding would be work in service of nobody: a reader
    comparing a value across seeds wants to see ``Interval(-6, -4)``. Containers
    recurse, so a nested draw is coerced the same way rather than at the top only.
    """
    if isinstance(value, bool | int | float | str) or value is None:
        return value
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_jsonable(v) for v in value]
    return str(value)


def _as_json(v: Variant, *, memo: bool, diagrams: bool) -> dict:
    body = {
        "problem_id": v.problem_id,
        "seed": v.seed,
        "instruction": v.instruction,
        "display_math": v.display_math,
        "params": _jsonable(v.params),
        "marks": v.marks,
        "parts": [
            {
                "suffix": p.suffix,
                "key": p.part,
                "instruction": p.instruction,
                "display_math": p.display_math,
                "marks": p.marks,
                "auto_marks": p.auto_marks,
                **({"memo_steps": list(p.memo_steps)} if memo else {}),
            }
            for p in v.parts
        ],
    }
    if memo:
        body["memo_steps"] = list(v.memo_steps)
    if diagrams and v.graph_svg is not None:
        body["graph_svg"] = v.graph_svg
    else:
        body["has_diagram"] = v.graph_svg is not None
    return body


@router.get("/variants/{problem_id}")
def problem_variants(
    problem_id: str,
    who: Caller,
    seeds: Annotated[str, Query(description="e.g. 1-50 or 3,9,40")],
    guard: Guarded,
    memo: bool = False,
    diagrams: bool = False,
) -> dict:
    """One problem type across many seeds — the cut that says whether it varies.

    ``memo=1`` adds our worked answer; without it this is a set of problems and
    nothing else. ``diagrams=1`` adds the SVG, which is large and only meaningful
    for the types that carry one.
    """
    if problem_id not in PROBLEMS:
        raise HTTPException(404, f"no problem type {problem_id!r}")
    wanted = _seeds(seeds)
    log.info("api: %s asked for %s x%d", who, problem_id, len(wanted))
    deadline = time.monotonic() + MAX_REQUEST_SECONDS
    drawn: dict[str, list[dict]] = {"variant": [], "out_of_scope": []}
    # one guarded call per seed: a seed that hangs is stopped at the per-draw
    # limit, and a visitor's page waiting on the same process gets a turn between
    for done, seed in enumerate(wanted):
        if time.monotonic() > deadline:
            raise HTTPException(
                503,
                f"stopped after {done} of {len(wanted)} seeds: a request runs for "
                f"at most {MAX_REQUEST_SECONDS} s; ask for fewer seeds at a time",
            )
        try:
            kind, body = guard.run(_one_seed, problem_id, seed, memo, diagrams)
        except GenerationTimedOut:
            raise _too_slow(f"{problem_id} seed {seed}", guard) from None
        drawn[kind].append(body)
    return _versioned(
        {
            "problem_id": problem_id,
            "seeds_asked": len(wanted),
            "variants": drawn["variant"],
            # empty in a healthy library: an entry here is a finding in its own right
            "out_of_scope": drawn["out_of_scope"],
        }
    )


def _one_seed(problem_id: str, seed: int, memo: bool, diagrams: bool):
    """One seed's draw as the route sends it, tagged ``variant`` or ``out_of_scope``.
    A module-level function, so the guard's process can be handed it."""
    swept = variants(problem_id, [seed])
    for r in swept.out_of_scope:
        return "out_of_scope", {"seed": r.seed, "reasons": list(r.reasons)}
    (v,) = swept.variants
    return "variant", _as_json(v, memo=memo, diagrams=diagrams)


# ── the moves ─────────────────────────────────────────────────────────────────


@router.get("/ops")
def ops(who: Caller) -> dict:
    """Every operation a problem model's moves can name, with what it does in one
    line (``content.op_catalogue``): names and meanings, not code. An op's id is
    ``table.name``, since a name alone repeats across topics."""
    entries = catalogue()
    return _versioned(
        {
            "count": len(entries),
            "ops": [
                {"op": e.id, "table": e.table, "name": e.name, "means": e.means}
                for e in entries
            ],
            "graph": GRAPH_RELATION,
        }
    )


# ── the models ────────────────────────────────────────────────────────────────


@router.get("/models")
def models(who: Caller) -> dict:
    """The problem types with a structured model, for ``/api/models/{id}``."""
    return _versioned({"count": len(MODELS), "problem_ids": sorted(MODELS)})


@router.get("/models/{problem_id}")
def problem_model(
    problem_id: str,
    who: Caller,
    guard: Guarded,
    seed: Annotated[int, Query(ge=1, lt=10**MAX_SEED_DIGITS)],
) -> dict:
    """One draw as data: the givens, then each ask's moves (an op from
    ``/api/ops``, the values it reads, the values it yields) and the names of the
    graded results. It holds every answer, like ``memo=1``: solve first."""
    if problem_id not in PROBLEMS:
        raise HTTPException(404, f"no problem type {problem_id!r}")
    try:
        family(problem_id)
    except NoModelError as e:
        raise HTTPException(404, f"{e}; GET /api/models lists them") from None
    log.info("api: %s asked for the model of %s seed %d", who, problem_id, seed)
    try:
        drawn = guard.run(drawn_model, problem_id, seed)
    except GenerationTimedOut:
        raise _too_slow(f"{problem_id} seed {seed}", guard) from None
    except SeedOutOfScopeError as e:
        raise HTTPException(422, str(e)) from e
    return _versioned(drawn)


# ── answering one ─────────────────────────────────────────────────────────────


@router.get("/answer_format/{problem_id}")
def problem_answer_format(problem_id: str, who: Caller) -> dict:
    """What ``/api/grade`` wants for this type: one entry per graded step, in order.

    A ``value_and_reason`` step lists its reason menu. The menu is the closed set
    the reason is graded against: the right reason among real theorems that are
    wrong here, and nothing on it says which is which.
    """
    try:
        steps = answer_format(problem_id)
    except ProblemNotFoundError:
        raise HTTPException(404, f"no problem type {problem_id!r}") from None
    return _versioned({"problem_id": problem_id, "steps": steps})


class GradeRequest(BaseModel):
    problem_id: str = Field(max_length=100)
    seed: int
    answers: list = Field(max_length=30)
    reveal: bool = False


@router.post("/grade")
def grade_answer(body: GradeRequest, who: Caller, guard: Guarded) -> dict:
    """One variant's answer, graded by the engine, step by step.

    ``answers`` follows ``/api/answer_format``: ``{"value": ...}`` per step, plus
    ``"reason"`` (free text, matched against the accepted wordings) or
    ``"reason_id"`` (a pick from the menu) where the step grades a reason.
    ``reveal`` adds the expected answers, for reading a transcript afterwards.
    """
    log.info("api: %s graded %s seed %d", who, body.problem_id, body.seed)
    try:
        graded = guard.run(
            grade, body.problem_id, body.seed, body.answers, reveal=body.reveal
        )
    except GenerationTimedOut:
        raise _too_slow(f"grading {body.problem_id} seed {body.seed}", guard) from None
    except ProblemNotFoundError:
        raise HTTPException(404, f"no problem type {body.problem_id!r}") from None
    except (GradeRequestError, SeedOutOfScopeError) as e:
        raise HTTPException(422, str(e)) from e
    return _versioned(graded)


class CheckRequest(BaseModel):
    values: dict = Field(max_length=100)
    reveal: bool = False


@router.post("/check/{problem_id}")
def check_values(
    problem_id: str,
    body: CheckRequest,
    who: Caller,
    guard: Guarded,
    seed: Annotated[int, Query(ge=1, lt=10**MAX_SEED_DIGITS)],
) -> dict:
    """A student's values for one draw, by the result names ``/api/models/{id}``
    gives, checked move by move: each ``correct``, ``follow_through`` (wrong, but
    what the move gives from the student's own earlier values), ``wrong``,
    ``missing`` or ``unreadable``. ``reveal`` adds the expected and followed values.
    """
    if problem_id not in PROBLEMS:
        raise HTTPException(404, f"no problem type {problem_id!r}")
    try:
        family(problem_id)
    except NoModelError as e:
        raise HTTPException(404, f"{e}; GET /api/models lists them") from None
    log.info("api: %s checked %s seed %d", who, problem_id, seed)
    try:
        verdicts = guard.run(checked, problem_id, seed, body.values, reveal=body.reveal)
    except GenerationTimedOut:
        raise _too_slow(f"checking {problem_id} seed {seed}", guard) from None
    except (CheckRequestError, SeedOutOfScopeError) as e:
        raise HTTPException(422, str(e)) from e
    return _versioned(verdicts)


# ── the brief, as a page ──────────────────────────────────────────────────────

BRIEF = Path(__file__).resolve().parents[1] / "docs" / "api-brief.md"
_GUIDE_CSS = (
    "body{font:16px/1.5 system-ui,sans-serif;max-width:46rem;margin:2rem auto;"
    "padding:0 1rem;color:#222}code,pre{font:14px/1.4 ui-monospace,monospace}"
    "pre{background:#f4f4f4;padding:.75rem;overflow-x:auto}"
    "table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:.25rem .5rem}"
    ".version{color:#666}"
)


@lru_cache(maxsize=1)
def _guide_html() -> str:
    """docs/api-brief.md as one page: the brief the token holders get, so the page
    and the deployed code come from the same commit. Raw HTML in the Markdown is
    escaped, not passed through."""
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    body = md.render(BRIEF.read_text(encoding="utf-8"))
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>API guide</title><style>{_GUIDE_CSS}</style></head><body>"
        f'<p class="version">api_version {API_VERSION}</p>{body}</body></html>'
    )


@router.get("/guide", response_class=HTMLResponse)
def guide() -> HTMLResponse:
    """The brief, rendered. The one route under /api without the token: a browser
    can't send a bearer header from a typed link, and the brief is in the public repo
    anyway; everything it describes still needs the token."""
    return HTMLResponse(_guide_html(), headers={"X-API-Version": API_VERSION})
