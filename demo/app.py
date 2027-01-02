"""The demo site: pick a sheet or paper and get a fresh variant, generated live.

Every page comes from the real generators on request, the same code the CLI runs;
there is no pre-generated pool. A seed pins each variant (a paper prints it as its
ID), so any variant a link names can be reproduced exactly. A class set puts
several students' variants side by side. Run locally:

    uv run uvicorn demo.app:app --reload     # then open http://127.0.0.1:8000/

``PIT_DRAFTS=1`` adds the unfinished papers to the menu, labelled as drafts, for
clicking through new work locally. The box never sets it.

``PIT_GENERATION_TIMEOUT`` (seconds) generates each page in a separate process that
is killed past that limit (``demo.guard``); the box's unit file sets it.
"""

from __future__ import annotations

import html
import importlib
import json
import logging
import os
import random
import re
import urllib.request
from collections.abc import Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import parse_qs

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.responses import (
    HTMLResponse,
    PlainTextResponse,
    RedirectResponse,
    Response,
)
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from content.generators import SHEETS
from content.renderers import katex_static
from content.renderers.a4 import build_html
from content.renderers.katex_static import inline_style, prerender_body
from content.sheet import CollapsedEx
from demo.api import ERROR_HANDLERS as API_ERROR_HANDLERS
from demo.api import BodyLimit
from demo.api import crashed as api_crashed
from demo.api import router as api_router
from demo.areas import router as areas_router
from demo.assets import STATIC
from demo.assets import static as _static
from demo.assets import with_asset_versions as _with_asset_versions
from demo.guard import ENV as GUARD_ENV
from demo.guard import GenerationTimedOut, Guard, timeout_from
from demo.headers import content_policy, script_hashes
from demo.me import purging
from demo.me import router as me_router
from demo.my_report import report_router
from demo.shell import FRAMED, HELP, TEACHERS, nav, with_nav, with_theme
from demo.shell import PAPERS as PAPERS_AREA
from demo.shell import THEME_PICKED as _THEME_PICKED
from placement.page import PATH as CHECK_PATH
from placement.page import TITLE as CHECK_TITLE
from placement.page import CheckRequestError, render_shared, render_start, render_step
from placement.sequences_page import PATH as SEQUENCES_PATH
from placement.sequences_page import TITLE as SEQUENCES_TITLE
from placement.sequences_page import render_start as render_sequences_start
from placement.sequences_page import render_step as render_sequences_step
from placement.skill_names import paper_skills
from worksheets.answer_page import NoAnswerPadError, render_answer_html
from worksheets.answer_page import slots as answer_slots
from worksheets.entry import _SET_JS as ENTRY_SCRIPT
from worksheets.entry import FORMS as ENTRY_FORMS
from worksheets.entry import EntryActionError, render_entry_html
from worksheets.grading import GradeRequestError, SeedOutOfScopeError
from worksheets.items import Explain, Quantity, Taps
from worksheets.paper import (
    _TABS_JS,
    DRAFT_PAPERS,
    PAPERS,
    PaperSpec,
    RenderedSlot,
    UnknownPart,
    _memo_step_html,
    _tex_html,
    build_paper,
    question_of,
    render_class_print_html,
    render_paper_html,
    select_parts,
)
from worksheets.part_needs import earlier_parts
from worksheets.practice_sets import LIVE as LIVE_WORKSHEETS
from worksheets.practice_sets import TITLES as WORKSHEET_TITLES
from worksheets.practice_sets import UnknownWorksheetError, worksheet

MAX_SEED = 9999  # a paper prints its seed as a four-digit ID

# Two names, one app. The tool, with everything it keeps in a reader's browser (class
# lists, self-marking), lives on TOOL_HOST alone, so that data never splits between
# addresses. The bare domain is the landing page: it saves nothing, so it can sit on
# its own address, and every other path there is sent to the tool.
TOOL_HOST = "beta.chunkingtools.com"
SITE_HOST = "chunkingtools.com"
# what the landing page fetches or links on its own host; the rest goes to the tool
_SITE_PATHS = ("/static/", "/home/paper/")
_SITE_FILES = ("/", "/robots.txt", "/healthz")
CLASS_SIZE = 4  # students side by side in a class set
_HERE = Path(__file__).parent

log = logging.getLogger(__name__)


class BadDraftsFlag(ValueError):
    """PIT_DRAFTS is set to something other than "1" or nothing."""


def _site_papers(flag: str) -> dict[str, PaperSpec]:
    """The papers the tool serves: the finished ones, plus the drafts when *flag*
    is "1". The landing page keeps to the finished ones regardless, and the API
    shows the drafts only when a request asks (``/api/problems?drafts=1``)."""
    if flag not in ("", "1"):
        raise BadDraftsFlag(f"PIT_DRAFTS={flag!r}: set it to 1 or leave it unset")
    return {**PAPERS, **DRAFT_PAPERS} if flag == "1" else dict(PAPERS)


SITE_PAPERS = _site_papers(os.environ.get("PIT_DRAFTS", "").strip())
# unfinished surfaces (step-by-step entry) are served with the drafts, and only then
DRAFTS = os.environ.get("PIT_DRAFTS", "").strip() == "1"
# every visitor's page is generated through this: under a time limit on the box
GUARD = Guard(timeout_from(os.environ.get(GUARD_ENV, "").strip()))


@asynccontextmanager
async def _lifespan(_app):
    GUARD.start()
    async with purging():  # nothing while accounts are off
        yield
    GUARD.stop()


app = FastAPI(
    title="problem-instantiation-tool demo",
    docs_url=None,
    redoc_url=None,
    # the schema would list every /api route to anyone, token or not
    openapi_url=None,
    lifespan=_lifespan,
)
# the API runs its draws and gradings through the same guard (demo/api.py _guard)
app.state.guard = GUARD
# unlisted checks and draft pages are linked from /me only when this is on
app.state.drafts = DRAFTS


@app.exception_handler(GenerationTimedOut)
def _timed_out(request: Request, e: GenerationTimedOut) -> PlainTextResponse:
    # loud in the log (it's a generator bug to find), short for the visitor
    log.error("%s: %s", request.url, e)
    return PlainTextResponse(
        "This page took too long to build, so it was stopped. Try another student "
        "number; and if you can, send us this link so we can fix it.",
        status_code=503,
    )


# ── the KaTeX fonts, linked once rather than sent with every page ─────────────

# A rendered document carries its fonts inline, so a printed or saved copy stands
# alone; that is ~260 KB of a ~290 KB page, the same on every page. The site links
# them instead, under the pinned version, so a reader's browser fetches them once
# and keeps them across every variant and every paper.
_KATEX = f"/static/katex/{katex_static.version()}"
KATEX_LINK = f'<link rel="stylesheet" href="{_KATEX}/katex.css">'
_KEEP = {"Cache-Control": "public, max-age=31536000, immutable"}


class PageHasNoKatexStyle(RuntimeError):
    """A rendered page doesn't carry the inline KaTeX style the site links instead."""


def _linked_fonts(page: str) -> str:
    style = inline_style()
    if style not in page:
        raise PageHasNoKatexStyle("the rendered page has no inline KaTeX style")
    return page.replace(style, KATEX_LINK, 1)


def _check_katex_version(version: str) -> None:
    if version != katex_static.version():
        raise HTTPException(404, f"no KaTeX {version!r} here")


# declared before the /static mount, which would otherwise answer these paths
@app.get("/static/katex/{version}/katex.css")
def katex_css(version: str) -> Response:
    _check_katex_version(version)
    return Response(katex_static.stylesheet(), media_type="text/css", headers=_KEEP)


@app.get("/static/katex/{version}/fonts/{name}")
def katex_font(version: str, name: str) -> Response:
    _check_katex_version(version)
    try:
        data = katex_static.font(name)
    except katex_static.KatexFileNotFound as e:
        raise HTTPException(404, str(e)) from None
    return Response(data, media_type="font/woff2", headers=_KEEP)


app.mount("/static", StaticFiles(directory=STATIC), name="static")
# the same generators, answered as values rather than as a page, for an auditor
app.include_router(api_router)
# accounts: every route is a 404 unless PIT_ACCOUNTS is set (demo/me.py)
app.include_router(me_router)
# the areas of the nav that are pages of text: /me, /settings
app.include_router(areas_router)
app.include_router(report_router(SITE_PAPERS))
# its errors carry api_version; the site's keep the defaults (demo/api.py)
for _error, _handler in API_ERROR_HANDLERS.items():
    app.add_exception_handler(_error, _handler)
# innermost of the middleware, so its 413 carries the headers every reply does
app.add_middleware(BodyLimit)

Seed = Annotated[int | None, Query(ge=1, le=MAX_SEED)]


def _on_site(request: Request) -> bool:
    return request.url.hostname == SITE_HOST


@app.middleware("http")
async def _headers(request, call_next):
    path = request.url.path
    if not _on_site(request):
        response = await call_next(request)
    elif path == "/":
        # the landing page is the one page meant to be found
        response = _landing_page(tool=PUBLIC_URL, url=f"{SITE_URL}/")
    elif path in _SITE_FILES or path.startswith(_SITE_PATHS):
        response = await call_next(request)
    else:
        # 302 rather than 301, so no browser caches it: the landing host may serve
        # more pages of its own later
        query = f"?{request.url.query}" if request.url.query else ""
        response = RedirectResponse(f"{PUBLIC_URL}{path}{query}", status_code=302)
    return _with_safety_headers(request, response)


# read from the file, so an edit during development counts too
@lru_cache(maxsize=1)
def _policy(index_mtime_ns: int) -> str:
    """The Content-Security-Policy, allowing the site's inline scripts by hash."""
    index = (_HERE / "index.html").read_text(encoding="utf-8")
    sources = (_THEME_PICKED, FRAMED, _TABS_JS, ENTRY_SCRIPT, index)
    return content_policy([h for source in sources for h in script_hashes(source)])


def _with_safety_headers(request: Request, response: Response) -> Response:
    """*response* with the headers every reply carries (see demo/headers.py)."""
    # The tool is shared by link, not found by search, and on the bare domain only
    # the landing page is meant to be found: every other reply says so, for crawlers
    # that never read robots.txt.
    if not (_on_site(request) and request.url.path == "/"):
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
    mtime = (_HERE / "index.html").stat().st_mtime_ns
    response.headers["Content-Security-Policy"] = _policy(mtime)
    # frame-ancestors again, for a browser too old to read it
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-Content-Type-Options"] = "nosniff"
    # a link followed off the site carries the origin, not which paper and seed
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.exception_handler(Exception)
def _crashed(request: Request, e: Exception) -> Response:
    # Starlette answers a crash outside every middleware, _headers included
    return _with_safety_headers(request, api_crashed(request, e))


class _HeadAsGet:
    """Answer HEAD wherever GET is answered: the same status and headers, no body.

    FastAPI routes a GET route for GET alone, so HEAD got a 405, and an uptime monitor
    that sends HEAD (UptimeRobot's free plan does) saw the site as down. Some link
    checkers and previewers ask with HEAD too. A HEAD for a page still builds it: the
    status has to be the one a GET would get.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "HEAD":
            await self.app(scope, receive, send)
            return

        async def without_body(message):
            if message["type"] == "http.response.body":
                if message.get("more_body"):
                    return
                message = {"type": "http.response.body", "body": b""}
            await send(message)

        await self.app({**scope, "method": "GET"}, receive, without_body)


app.add_middleware(_HeadAsGet)


@app.get("/healthz")
def healthz() -> PlainTextResponse:
    """For the box's own checks: answers without generating, so it stays cheap."""
    return PlainTextResponse("ok")


# The fetchers that build a link's preview card when the link is posted. They obey
# robots.txt, so a blanket Disallow would leave a shared link as a bare URL. They
# don't index anything, and the noindex header still goes out on every response.
PREVIEW_AGENTS = ("facebookexternalhit", "Facebot", "WhatsApp", "Twitterbot")


@app.get("/robots.txt")
def robots(request: Request) -> PlainTextResponse:
    if _on_site(request):
        return PlainTextResponse("User-agent: *\nAllow: /\n")
    previews = "".join(f"User-agent: {a}\n" for a in PREVIEW_AGENTS)
    return PlainTextResponse(f"{previews}Allow: /\n\nUser-agent: *\nDisallow: /\n")


# What a menu section costs, shown as a tag on its heading. Price belongs to a
# section, not to the site: the masthead says "beta" and nothing about price, so a
# section added later can be paid without the front page having promised otherwise.
# Every section names its tier; there is no default.
TIERS = {"free": "Free"}


class UnknownTier(ValueError):
    """A menu section names a tier that isn't in TIERS."""


# Menu sections for the sheets, each in the registry's ladder order: heading, the
# sheet-name prefix it collects, its tier.
_SHEET_SECTIONS = (
    ("Linear equations", "linear_", "free"),
    ("Functions", "func_", "free"),
)
_PAPER_TIER = "free"
_WORKSHEET_TIER = "free"
# what a worksheet's menu button shows beside its title, as a sheet's does. Every one
# needs an entry: an empty $$ opens display maths, which swallows the next button.
_WORKSHEET_FORMS = {
    "sequences": r"a + (n-1)d",
    "sequences_mixed": r"T_1;\ T_2;\ T_3",
    "quadratic_sequences": r"an^2 + bn + c",
    "sequences_unknowns": r"x;\ 2x + 1",
    "sequences_sigma": r"\sum",
    "sequences_full": r"S_n",
    "logarithms": r"\log_b x",
    "function_kinds": r"f(x)",
    "inverses": r"f^{-1}(x)",
    "hyperbolas": r"y = \tfrac{a}{x}",
}


def _check_sheet(name: str) -> None:
    # This check is what stops `name` importing an arbitrary module, so it comes
    # before anything imports.
    if name not in SHEETS:
        raise HTTPException(404, f"no sheet {name!r}")


def _make_sheet(name: str):
    return importlib.import_module(f"content.generators.{name}").make_sheet


def _build_sheet(name: str, seed: int):
    return GUARD.run(_make_sheet(name), seed=seed)


def _paper_spec(pid: str) -> PaperSpec:
    spec = SITE_PAPERS.get(pid)
    if spec is None:
        raise HTTPException(404, f"no paper {pid!r}")
    return spec


def _worksheet_spec(name: str) -> PaperSpec:
    if not DRAFTS and name not in LIVE_WORKSHEETS:
        raise HTTPException(404, f"no worksheet {name!r}")
    try:
        return worksheet(name)
    except UnknownWorksheetError as e:
        raise HTTPException(404, str(e)) from None


def _check_doc(doc: str) -> None:
    """A page that can be reported against: one this site actually serves.

    A class set is reported against as itself — its own findings are about the set
    ("these four are too alike"), and its URL brings all four students back.
    """
    kind, _, name = doc.removeprefix("classset/").partition("/")
    if kind == "sheet":
        _check_sheet(name)
    elif kind == "paper":
        _paper_spec(name)
    elif kind == "worksheet":
        _worksheet_spec(name)
    else:
        raise HTTPException(404, f"no document {doc!r}")


def _build_paper(pid: str, spec: PaperSpec, seed: int) -> list[RenderedSlot]:
    rendered = GUARD.run(build_paper, spec, seed=seed)
    for warning in (w for rs in rendered for w in rs.warnings):
        log.warning("%s seed %d: %s", pid, seed, warning)
    return rendered


def _pin(path: str) -> RedirectResponse:
    """Send an unseeded URL to a concrete seed, as the CLI does: the address then
    names the variant, so a reload or a shared link shows the same one."""
    seed = random.SystemRandom().randrange(1, MAX_SEED + 1)
    return RedirectResponse(f"{path}?seed={seed}", status_code=307)


@app.get("/sheet/{name}")
def sheet(name: str, seed: Seed = None) -> Response:
    _check_sheet(name)
    if seed is None:
        return _pin(f"/sheet/{name}")
    page = _linked_fonts(build_html(_build_sheet(name, seed)))
    page = with_nav(page, PAPERS_AREA)
    return HTMLResponse(_with_report_form(page, f"sheet/{name}", seed))


# a paper with its memo at the end; without it, handed out before the memo is
# released; or the memo alone, sent once the papers are written
MemoSetting = Literal["1", "0", "only"]


# a redo set: the parts a student dropped marks on, as "1.1.2,4.3,6.2.2(b)", or
# Cambridge's "14(a)(ii)"
_PART = r"[\d.]+(\([a-z]+\))*"
Parts = Annotated[str | None, Query(max_length=400, pattern=rf"^{_PART}(,{_PART})*$")]
# on a redo link (self-marking's, the report's): the parts are being tried again. A
# link to a question without it may be someone's first sight of the site
Redo = Literal["1"] | None
_PARTS_NAMED = 4  # more than this many part numbers don't fit a phone's line


def _parts_heading(rendered: list[RenderedSlot], source: str, redo: bool) -> str:
    """The line under the title of a page with some of a paper's parts: which they
    are, or, for a *redo* set, how many of the paper's."""
    numbers = [rs.slot.number for rs in rendered if not rs.is_stem]
    marks = sum(rs.slot.marks for rs in rendered)
    worth = f"{marks} mark{'s' * (marks != 1)}"
    count = len(numbers)
    if redo:
        what = f"Redo: {count} part{'s' * (count != 1)} of {source}, new numbers"
    elif count == 1:
        what = f"Question {numbers[0]}"
    elif count <= _PARTS_NAMED:
        what = f"Questions {', '.join(numbers[:-1])} and {numbers[-1]}"
    else:
        what = f"{count} questions from this paper"
    return f"{what} · {worth}"


@app.get("/paper/{pid}")
def paper(
    pid: str,
    seed: Seed = None,
    memo: MemoSetting = "1",
    parts: Parts = None,
    redo: Redo = None,
) -> Response:
    spec = _paper_spec(pid)
    if seed is None:
        if parts:
            raise HTTPException(422, "a redo set names its seed")
        return _pin(f"/paper/{pid}")
    rendered = _build_paper(pid, spec, seed)
    return paper_page(pid, spec, seed, rendered, memo, parts, redo=redo is not None)


def paper_page(
    pid: str,
    spec: PaperSpec,
    seed: int,
    rendered: list[RenderedSlot],
    memo: str = "1",
    parts: str | None = None,
    kind: str = "paper",
    redo: bool = False,
) -> Response:
    """The /paper page for a paper already built at *seed* (the seed sweep builds it
    once, to pin and to render), or the /worksheet page: *kind* starts its address."""
    doc = f"{kind}/{pid}"
    sub = None
    if parts:
        # The same document at this seed, only fewer of its parts: a report or a
        # mark given here is about exactly what the whole paper shows at this seed.
        try:
            rendered = select_parts(rendered, parts.split(","))
        except UnknownPart as e:
            raise HTTPException(404, f"{pid}: {e}") from None
        sub = _parts_heading(rendered, spec.source, redo)
    page = render_paper_html(
        spec,
        rendered,
        seed=seed,
        memo=memo != "0",
        questions=memo != "only",
        sub=sub,
    )
    page = _linked_fonts(page)
    page = _with_attempts(page, doc)
    if memo != "only":
        marks = sum(rs.slot.marks for rs in rendered)
        formulas = spec.curriculum == "nsc"
        page = _with_timer(page, doc, seed, marks, parts, formulas=formulas)
        needs = {} if parts else earlier_parts(rendered)
        page = _with_question_links(page, doc, seed, memo, parts, needs)
    if memo != "0":
        skills = paper_skills(rendered)
        page = _with_self_marking(page, doc, seed, skills, parts)
    page = _with_taps(page, doc, seed)
    page = _with_explain(page, doc, seed)
    page = _with_quantity(page, doc, seed)
    page = _with_theme_switch(page, doc)
    page = _with_phone_viewport(page, doc)
    if memo == "only":
        page = _with_paper_link(page, doc, seed, parts)
    page = with_nav(page, PAPERS_AREA)
    return HTMLResponse(_with_report_form(page, doc, seed))


@app.get("/worksheet/{name}")
def practice_worksheet(
    name: str,
    seed: Seed = None,
    memo: MemoSetting = "1",
    parts: Parts = None,
    redo: Redo = None,
) -> Response:
    """A practice worksheet on one topic (worksheets/practice_sets.py; a draft unless
    it is in LIVE)."""
    spec = _worksheet_spec(name)
    if seed is None:
        if parts:
            raise HTTPException(422, "a redo set names its seed")
        return _pin(f"/worksheet/{name}")
    rendered = _build_paper(name, spec, seed)
    return paper_page(
        name,
        spec,
        seed,
        rendered,
        memo,
        parts,
        kind="worksheet",
        redo=redo is not None,
    )


# the maths editor of the expression pad, loaded by pad.js where a page has one
MATHLIVE = "mathlive/mathlive.min.mjs"
_ENTRY_BODY_LIMIT = 4096  # a dozen short answers; anything bigger is not a student


@app.api_route("/entry/{problem_id}", methods=["GET", "POST"])
async def entry(problem_id: str, request: Request, seed: Seed = None) -> Response:
    """Step-by-step answer entry for one problem (a draft: the hyperbola pilot).
    GET shows the empty boxes; POST checks what was typed, move by move."""
    if not DRAFTS or problem_id not in ENTRY_FORMS:
        raise HTTPException(404, f"no step-by-step entry for {problem_id!r}")
    if seed is None:
        return _pin(f"/entry/{problem_id}")
    typed = None
    if request.method == "POST":
        raw = await request.body()
        if len(raw) > _ENTRY_BODY_LIMIT:
            raise HTTPException(413, "too much typed for one page")
        typed = {k: v[0] for k, v in parse_qs(raw.decode("utf-8")).items()}
    try:
        page = await run_in_threadpool(
            GUARD.run, render_entry_html, problem_id, seed, typed
        )
    except EntryActionError as e:
        raise HTTPException(400, str(e)) from e
    return HTMLResponse(with_nav(_linked_fonts(page)))


@app.api_route("/answer/{problem_id}", methods=["GET", "POST"])
async def answer(problem_id: str, request: Request, seed: Seed = None) -> Response:
    """One question answered on screen with the answer pads (a draft). GET asks it;
    POST marks what was entered, so no answer reaches the server's log."""
    if not DRAFTS:
        raise HTTPException(404, f"no question {problem_id!r} to answer")
    try:
        answer_slots(problem_id)
    except NoAnswerPadError as e:
        raise HTTPException(404, str(e)) from e
    if seed is None:
        return _pin(f"/answer/{problem_id}")
    typed = None
    if request.method == "POST":
        raw = await request.body()
        if len(raw) > _ENTRY_BODY_LIMIT:
            raise HTTPException(413, "too much typed for one page")
        try:
            typed = {k: v[0] for k, v in parse_qs(raw.decode("utf-8")).items()}
        except UnicodeDecodeError:
            raise HTTPException(400, "the form is not UTF-8 text") from None
    try:
        page = await run_in_threadpool(
            GUARD.run,
            render_answer_html,
            problem_id,
            seed,
            typed,
            head=f'<link rel="stylesheet" href="{_static("pad.css")}">',
            script=f'<script type="module" src="{_static("pad.js")}" '
            f'data-mathlive="{_static(MATHLIVE)}"></script>',
        )
    except SeedOutOfScopeError as e:
        raise HTTPException(404, str(e)) from e
    except GradeRequestError as e:
        raise HTTPException(422, str(e)) from e
    return HTMLResponse(with_nav(_linked_fonts(page)))


@app.get("/srs/simulated")
async def srs_simulated(
    student: Annotated[str, Query(max_length=40)] = "sim-1",
    day: Annotated[int | None, Query()] = None,
) -> Response:
    """One day of a simulated student's route (the SRS teaser: served, but not
    linked from the front page until the user has seen it). With no day, the
    page's own first day (a week in, when reviews have started)."""
    # imported here, so the prototype can't stop the live site from starting
    from srs.page import FIRST_DAY, RouteDayError, render_route_html

    if day is None:
        day = FIRST_DAY

    try:
        page = await run_in_threadpool(GUARD.run, render_route_html, student, day)
    except RouteDayError as e:
        raise HTTPException(400, str(e)) from e
    return HTMLResponse(with_nav(_linked_fonts(page)))


# ── the adults' algebra check (placement/page.py) ─────────────────────────────

# linked from /me (demo/checks.py), not from the front page
_CHECK_BODY_LIMIT = 4096  # a handful of short answers


def _check_page(page: str, path: str, title: str = CHECK_TITLE) -> HTMLResponse:
    if "</head>" not in page:
        raise PageIsNotReportable(f"{path}: the rendered page has no </head>")
    tags = _preview_tags(title, path)
    page = _linked_fonts(page).replace("</head>", f"{tags}</head>", 1)
    return HTMLResponse(with_nav(page))


@app.get(CHECK_PATH)
def check_start() -> Response:
    seed = random.SystemRandom().randrange(1, MAX_SEED + 1)
    return _check_page(render_start(seed), CHECK_PATH)


async def _check_form(request: Request) -> dict[str, str]:
    """A check's posted form: a handful of short answers, or a refusal."""
    raw = await request.body()
    if len(raw) > _CHECK_BODY_LIMIT:
        raise HTTPException(413, "too much typed for one page")
    try:
        return {k: v[0] for k, v in parse_qs(raw.decode("utf-8")).items()}
    except UnicodeDecodeError:
        raise HTTPException(400, "the form is not UTF-8 text") from None


@app.post(CHECK_PATH)
async def check_step(request: Request) -> Response:
    """Mark one answer and show the next question, or the result. A POST throughout,
    so nothing typed and no result reaches the server's log."""
    form = await _check_form(request)
    script = f'<script src="{_static("check.js")}" defer></script>'
    base = str(request.base_url).rstrip("/")
    try:
        page = await run_in_threadpool(
            GUARD.run, render_step, form, base=base, script=script
        )
    except CheckRequestError as e:
        raise HTTPException(400, str(e)) from None
    return _check_page(page, CHECK_PATH)


@app.get(f"{CHECK_PATH}/result")
def check_result(r: Annotated[str, Query(max_length=20)]) -> Response:
    """A shared result: which kinds were right, and nothing about whose it is."""
    try:
        page = render_shared(r)
    except CheckRequestError as e:
        raise HTTPException(404, str(e)) from None
    return _check_page(page, f"{CHECK_PATH}/result?r={r}")


# ── the sequences check (placement/sequences_page.py) ─────────────────────────


@app.get(SEQUENCES_PATH)
def sequences_start() -> Response:
    """The start of the check; /me links to it (demo/checks.py)."""
    seed = random.SystemRandom().randrange(1, MAX_SEED + 1)
    return _check_page(render_sequences_start(seed), SEQUENCES_PATH, SEQUENCES_TITLE)


@app.post(SEQUENCES_PATH)
async def sequences_step(request: Request) -> Response:
    """Mark one question's lines and show the next, or the result. A POST
    throughout, so nothing typed and no result reaches the server's log."""
    form = await _check_form(request)
    script = (
        f'<script src="{_static("results.js")}" defer></script>'
        f'<script src="{_static("sequences-check.js")}" defer></script>'
    )
    try:
        page = await run_in_threadpool(
            GUARD.run, render_sequences_step, form, script=script
        )
    except CheckRequestError as e:
        raise HTTPException(400, str(e)) from None
    return _check_page(page, SEQUENCES_PATH, SEQUENCES_TITLE)


# exam pace: 3 hours for a 150-mark paper
SECONDS_PER_MARK = 72


def _with_attempts(page: str, doc: str) -> str:
    """What keeps a sitting in the reader's browser, for the clock and self-marking,
    which both write to it: ahead of them in the page."""
    if "</body>" not in page:
        raise PageIsNotReportable(f"{doc}: the rendered page has no </body>")
    attempts = f'<script src="{_static("attempts.js")}" defer></script>'
    return page.replace("</body>", f"{attempts}</body>", 1)


def _with_timer(
    page: str,
    doc: str,
    seed: int,
    marks: int,
    parts: str | None,
    *,
    formulas: bool = False,
) -> str:
    """An exam-pace clock for working the paper on screen: *marks* at
    SECONDS_PER_MARK each, so a redo set gets the time its parts are worth.

    Like self-marking, a property of the site rather than of the document: it never
    prints, and the time is kept in the reader's browser. Ahead of self-marking in
    the page, so the clock sits before the marks tally in the tab bar.
    """
    if "</body>" not in page:
        raise PageIsNotReportable(f"{doc}: the rendered page has no </body>")
    # parts tell a redo set's clock from the whole paper's: the two run separately
    clock = (
        f'<link rel="stylesheet" href="{_static("timer.css")}">'
        f'<div class="pit-timer" data-doc="{doc}" data-seed="{seed}" '
        f'data-parts="{parts or ""}" data-seconds="{marks * SECONDS_PER_MARK}" '
        f'data-formulas="{"/formulas" if formulas else ""}" '
        "hidden></div>"
        f'<script src="{_static("timer.js")}" defer></script>'
    )
    return page.replace("</body>", f"{clock}</body>", 1)


def _with_theme_switch(page: str, doc: str) -> str:
    """A light/dark switch on a paper read on screen; the page's own stylesheet
    holds both themes and follows the reader's system until they pick one. After
    self-marking and the clock, so it ends the tab bar."""
    if "</head>" not in page or "</body>" not in page:
        raise PageIsNotReportable(f"{doc}: the rendered page has no </head> or </body>")
    switch = (
        f'<link rel="stylesheet" href="{_static("theme.css")}">'
        f'<script src="{_static("theme.js")}" defer></script>'
    )
    page = page.replace("</head>", f"{_THEME_PICKED}</head>", 1)
    return page.replace("</body>", f"{switch}</body>", 1)


_PHONE_VIEWPORT = '<meta name="viewport" content="width=device-width, initial-scale=1">'


def _with_phone_viewport(page: str, doc: str) -> str:
    """Lay a paper opened on its own (Open, a shared link) out at a phone's width,
    as it already is in the tool's frame, rather than as a zoomed-out desktop page.
    A sheet keeps the zoomed-out view: it is a fixed A4 page, not a column."""
    if "</head>" not in page:
        raise PageIsNotReportable(f"{doc}: the rendered page has no </head>")
    return page.replace("</head>", f"{_PHONE_VIEWPORT}</head>", 1)


def _with_question_links(
    page: str,
    doc: str,
    seed: int,
    memo: str,
    parts: str | None,
    needs: dict[str, list[str]],
) -> str:
    """Links to one question of a paper. The whole paper gets a "copy link" under each
    part (question.js), which brings along the earlier parts it *needs*; a page of some
    *parts* gets, at its foot and so after the question and its memo, the same parts
    with new numbers and the way to the whole paper, at this seed and opened at the
    same question."""
    if "</main>" not in page or "</body>" not in page:
        raise PageIsNotReportable(f"{doc}: the rendered page has no </main> or </body>")
    if parts:
        kind = "worksheet" if doc.startswith("worksheet/") else "paper"
        first = question_of(parts.split(",")[0])
        href = f"/{doc}?seed={seed}" + ("&memo=0" if memo == "0" else "") + f"#q{first}"
        foot = (
            '<p class="pit-again"><button type="button" hidden>New numbers</button>'
            f'<a href="{html.escape(href)}" target="_top">'
            f"Open the full {kind} →</a></p>"
        )
        before, _, after = page.rpartition("</main>")
        page = f"{before}{foot}</main>{after}"
    links = (
        f'<link rel="stylesheet" href="{_static("question.css")}">'
        f'<div class="pit-question" data-parts="{parts or ""}"'
        f' data-needs="{html.escape(json.dumps(needs))}" hidden></div>'
        f'<script src="{_static("question.js")}" defer></script>'
    )
    return page.replace("</body>", f"{links}</body>", 1)


_MEMO_SECTION = '<section class="qsection" id="memo">'


def _with_paper_link(page: str, doc: str, seed: int, parts: str | None) -> str:
    """Lead from a memo sent on its own back to the paper it marks: the same seed and
    parts, without the memo, as it was handed out. It leaves the tool's frame, whose
    menus would still say memo only."""
    if _MEMO_SECTION not in page:
        raise PageIsNotReportable(f"{doc}: the rendered page has no memo")
    kind = "worksheet" if doc.startswith("worksheet/") else "paper"
    href = f"/{doc}?seed={seed}&memo=0" + (f"&parts={parts}" if parts else "")
    link = (
        f'<p class="memo-paper"><a href="{html.escape(href)}" target="_top">'
        f"See the {kind} for this memo →</a></p>"
    )
    return page.replace(_MEMO_SECTION, f"{link}{_MEMO_SECTION}", 1)


def _with_self_marking(
    page: str, doc: str, seed: int, skills: Mapping[str, str], parts: str | None
) -> str:
    """Let a student mark their own paper against the memo on the page. *skills* says
    what each memo line tests, by number, for the marks kept for the report.

    Like the report form, it is added here and not by the renderer: the marks are
    the reader's, kept in their browser, and a printed memo stays the memo.
    """
    if "</body>" not in page:
        raise PageIsNotReportable(f"{doc}: the rendered page has no </body>")
    marking = (
        f'<link rel="stylesheet" href="{_static("selfmark.css")}">'
        f'<div class="pit-selfmark" data-doc="{doc}" data-seed="{seed}" '
        f'data-parts="{parts or ""}" '
        f'data-skills="{html.escape(json.dumps(skills))}" hidden></div>'
        f'<script src="{_static("results.js")}" defer></script>'
        f'<script type="module" src="{_static("selfmark.js")}"></script>'
    )
    return page.replace("</body>", f"{marking}</body>", 1)


def _with_taps(page: str, doc: str, seed: int) -> str:
    """Make a paper's tap items tappable (worksheets.items.Taps), the picks kept
    in the reader's browser. Only on a page that has one; after self-marking,
    which marks a tap item's line from its picks once the memo is open."""
    if 'class="taps"' not in page:
        return page
    if "</body>" not in page:
        raise PageIsNotReportable(f"{doc}: the rendered page has no </body>")
    taps = (
        f'<div class="pit-taps" data-doc="{doc}" data-seed="{seed}" hidden></div>'
        f'<script type="module" src="{_static("taps.js")}"></script>'
    )
    return page.replace("</body>", f"{taps}</body>", 1)


def _with_quantity(page: str, doc: str, seed: int) -> str:
    """Make a paper's quantity items answerable (worksheets.items.Quantity): the
    number and the unit picked stay in the reader's browser. Only on a page that
    has one; after self-marking, which takes the line's mark from the answer."""
    if 'class="quantity"' not in page:
        return page
    if "</body>" not in page:
        raise PageIsNotReportable(f"{doc}: the rendered page has no </body>")
    quantity = (
        f'<div class="pit-quantity" data-doc="{doc}" data-seed="{seed}" hidden></div>'
        f'<script type="module" src="{_static("quantity.js")}"></script>'
    )
    return page.replace("</body>", f"{quantity}</body>", 1)


def _with_explain(page: str, doc: str, seed: int) -> str:
    """Make a paper's explain and drawn items markable by ticking
    (worksheets.items): a text box to write an explanation in, and a box per memo
    point. The writing and the ticks
    stay in the reader's browser. Only on a page that has one; after
    self-marking, which takes the line's mark from the ticks."""
    if ' data-explain="' not in page:
        return page
    if "</body>" not in page:
        raise PageIsNotReportable(f"{doc}: the rendered page has no </body>")
    explain = (
        f'<div class="pit-explain" data-doc="{doc}" data-seed="{seed}" hidden></div>'
        f'<script type="module" src="{_static("explain.js")}"></script>'
    )
    return page.replace("</body>", f"{explain}</body>", 1)


# ── reporting a problem with the page in front of you ─────────────────────────

REPORT_TEXT_MAX = 500  # a line about what is wrong, not an essay


class PageIsNotReportable(RuntimeError):
    """A rendered page has nowhere to attach the report form."""


def _with_report_form(page: str, doc: str, seed: int) -> str:
    """Add the report control to a generated page.

    It goes on here rather than in the renderers, so that printed and PDF output
    is exactly what it was: this is a property of the site, not of the document.
    """
    if "</body>" not in page:
        raise PageIsNotReportable(f"{doc}: the rendered page has no </body>")
    form = (
        f'<link rel="stylesheet" href="{_static("report.css")}">'
        f'<div class="pit-report" data-doc="{doc}" data-seed="{seed}"></div>'
        f'<script src="{_static("report.js")}" defer></script>'
    )
    return page.replace("</body>", f"{form}</body>", 1)


def reports_path() -> Path:
    """The file reports are appended to.

    systemd fills STATE_DIRECTORY from the unit's ``StateDirectory=``, so on the box
    this is /var/lib/pit-demo, already created and owned by the service. Off the box
    it falls back to ``var/`` in the checkout, which is not tracked.
    """
    return (
        Path(os.environ.get("STATE_DIRECTORY") or _HERE.parent / "var")
        / "reports.jsonl"
    )


class Report(BaseModel):
    """What a reader says about the variant they are looking at."""

    doc: str
    seed: int = Field(ge=1, le=MAX_SEED)
    question: str = Field("", max_length=20)
    text: str = Field(min_length=1, max_length=REPORT_TEXT_MAX)


def _post(req: urllib.request.Request) -> None:
    with urllib.request.urlopen(req, timeout=10):
        pass


def _push(report: Report) -> None:
    """Tell the phone subscribed to ``PIT_NTFY_TOPIC`` that a report came in.

    A nudge, not the record: the report is already in the file, so a push that
    fails is logged at ERROR rather than raised at a reader whose report is safe.
    The topic name is the only secret, so it lives in box.env with the tokens.
    """
    topic = os.environ.get("PIT_NTFY_TOPIC", "").strip()
    if not topic:
        return
    question = f" Q{report.question}" if report.question else ""
    req = urllib.request.Request(
        f"https://ntfy.sh/{topic}",
        data=report.text.encode("utf-8"),
        headers={
            # http.client sends headers as Latin-1: keep the title plain ASCII
            "Title": f"Report: {report.doc} #{report.seed:04d}{question}",
            "Click": f"{PUBLIC_URL}/{report.doc}?seed={report.seed}",
            "Tags": "memo",
        },
        method="POST",
    )
    try:
        _post(req)
    except OSError as e:
        log.error("report push to ntfy failed (the report is recorded): %s", e)


@app.post("/report")
def report(report: Report, background: BackgroundTasks) -> Response:
    """Record a report against the exact variant it is about.

    The seed is the point: doc and seed regenerate that page down to the numbers,
    so the report is replayable rather than a description of something now gone.
    """
    _check_doc(report.doc)
    path = reports_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(
        {"at": datetime.now(UTC).isoformat(timespec="seconds"), **report.model_dump()},
        ensure_ascii=False,
    )
    # One short line, appended: well under the size at which two workers writing at
    # once could interleave.
    with path.open("a", encoding="utf-8") as file:
        file.write(line + "\n")
    # after the response: the reader isn't kept waiting on ntfy
    background.add_task(_push, report)
    return Response(status_code=204)


# ── class sets ────────────────────────────────────────────────────────────────


def _class_seeds(seed: int, size: int = CLASS_SIZE) -> list[int]:
    """The students from `seed` on: consecutive IDs, as down a class list, wrapping
    past the last ID back to 1."""
    return [(seed - 1 + i) % MAX_SEED + 1 for i in range(size)]


@app.get("/classset/sheet/{name}")
def sheet_class_set(name: str, seed: Seed = None) -> Response:
    _check_sheet(name)
    if seed is None:
        return _pin(f"/classset/sheet/{name}")
    seeds = _class_seeds(seed)
    sheets = [_build_sheet(name, s) for s in seeds]
    # the shorthand examples: each is a whole problem with its answer, in one line
    rows = [
        (f"{i}.", [_shorthand_cell(ex) for ex in exs])
        for i, exs in enumerate(zip(*(d.collapsed for d in sheets), strict=True), 1)
    ]
    first = sheets[0]
    return HTMLResponse(
        _class_set_page(
            f"sheet/{name}",
            f"${first.form}$ — {first.title}",
            "The worked shorthand examples",
            seeds,
            rows,
        )
    )


# copies in one print, which the viewer's browser lays out whole: a memo is about
# 10,000 elements of typeset maths, and 30 of them took Chrome 2.4 GB. A class gets
# a link each instead, and prints its own (demo.js).
PRINT_MAX = 5


# a student copy or a marker copy, as the CLI's class set prints them
PrintCopy = Literal["paper", "memo"]


@app.get("/print/paper/{pid}")
def paper_class_print(
    pid: str,
    seed: Seed = None,
    count: Annotated[int, Query(ge=1, le=PRINT_MAX)] = PRINT_MAX,
    copy: PrintCopy = "paper",
) -> Response:
    """A few students' copies in one page, for the browser to print in one go.

    Each copy is padded to whole sheets, so a double-sided print starts each
    student on a fresh sheet; the browser does the printing, not the box.
    """
    spec = _paper_spec(pid)
    if seed is None:
        return _pin_print(pid, count, copy)
    seeds = _class_seeds(seed, count)
    built = [(s, _build_paper(pid, spec, s)) for s in seeds]
    page = render_class_print_html(pid, spec, built, copy)
    what = "papers" if copy == "paper" else "memos"
    bar = (
        f'<link rel="stylesheet" href="{_static("classprint.css")}">'
        '<div class="print-bar">'
        f"<p><b>{len(seeds)} {what}</b>, students #{seeds[0]:04d} to "
        f"#{seeds[-1]:04d}. Print double-sided: every student starts on a fresh "
        "sheet. Printing from Chrome or Edge keeps the sheets lined up.</p>"
        '<button type="button">Print</button></div>'
        f'<script src="{_static("classprint.js")}" defer></script>'
    )
    page = page.replace("<body>\n", f"<body>\n{bar}", 1)
    return HTMLResponse(with_nav(page, TEACHERS))


def _pin_print(pid: str, count: int, copy: str) -> RedirectResponse:
    seed = random.SystemRandom().randrange(1, MAX_SEED + 1)
    return RedirectResponse(
        f"/print/paper/{pid}?seed={seed}&count={count}&copy={copy}", status_code=307
    )


def _shorthand_cell(ex: CollapsedEx) -> str:
    return (
        f'<span class="nowrap">${ex.equation}$</span> '
        f'<span class="nowrap">$\\Rightarrow\\; {ex.answer}$</span>'
    )


@app.get("/classset/paper/{pid}")
def paper_class_set(pid: str, seed: Seed = None) -> Response:
    spec = _paper_spec(pid)
    if seed is None:
        return _pin(f"/classset/paper/{pid}")
    return _class_set_of(f"paper/{pid}", pid, spec, seed)


@app.get("/classset/worksheet/{name}")
def worksheet_class_set(name: str, seed: Seed = None) -> Response:
    spec = _worksheet_spec(name)
    if seed is None:
        return _pin(f"/classset/worksheet/{name}")
    return _class_set_of(f"worksheet/{name}", name, spec, seed)


def _class_set_of(doc: str, pid: str, spec: PaperSpec, seed: int) -> Response:
    """Four students' copies of a paper or worksheet, question by question."""
    seeds = _class_seeds(seed)
    # generated questions only: a static one is the same text for everyone
    papers = [
        [rs for rs in _build_paper(pid, spec, s) if rs.generated and not rs.is_stem]
        for s in seeds
    ]
    rows = []
    for slots in zip(*papers, strict=True):
        number = slots[0].slot.number
        if any(rs.slot.number != number for rs in slots):
            raise ValueError(f"{pid}: the class set's papers disagree at Q{number}")
        # a question worded the same for everyone is worded once, by its number
        shared = len({rs.instruction for rs in slots}) == 1
        label = number
        if shared:
            label += f'<span class="ask">{slots[0].instruction}</span>'
        rows.append((label, [_question_cell(rs, ask=not shared) for rs in slots]))
    return HTMLResponse(
        _class_set_page(
            doc,
            spec.title,
            "Every generated question and its memo answer",
            seeds,
            rows,
        )
    )


def _question_cell(rs: RenderedSlot, *, ask: bool) -> str:
    ask_html = f'<div class="ask">{rs.instruction}</div>' if ask else ""
    givens = f"<div>${_tex_html(rs.display_math)}$</div>" if rs.display_math else ""
    answer = (
        f'<div class="ans">{_memo_step_html(rs.memo_steps[-1])}</div>'
        if rs.memo_steps
        else ""
    )
    return ask_html + givens + answer


def _class_set_page(
    doc: str,
    heading: str,
    what: str,
    seeds: list[int],
    rows: list[tuple[str, list[str]]],
) -> str:
    kind = doc.split("/")[0]
    heads = "".join(
        f'<th scope="col"><a href="/teachers?doc={doc}&amp;seed={s}" target="_top">'
        f"Student #{s:04d}</a></th>"
        for s in seeds
    )
    # each cell names its student, for a phone, where the columns stack
    body = "".join(
        f'<tr><th scope="row">{label}</th>'
        + "".join(
            f'<td data-student="#{s:04d}">{cell}</td>'
            for s, cell in zip(seeds, cells, strict=True)
        )
        + "</tr>"
        for label, cells in rows
    )
    content = (
        f"<h1>{heading}</h1>"
        f'<p class="lede">{what}, for {len(seeds)} students in one class set: the '
        "same questions and the same method, with each student's numbers drawn "
        f"separately. Open a student for their whole {kind}.</p>"
        f'<div class="scroll"><table><thead><tr><th></th>{heads}</tr></thead>'
        f"<tbody>{body}</tbody></table></div>"
    )
    page = (
        '<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">'
        f"{_PHONE_VIEWPORT}<title>Class set</title>"
        + _preview_tags(
            f"A class set: {len(seeds)} students, their own numbers",
            f"/classset/{doc}?seed={seeds[0]}",
        )
        + KATEX_LINK
        + f'<link rel="stylesheet" href="{_static("classset.css")}">'
        f"</head><body>{prerender_body(content)}</body></html>"
    )
    page = with_nav(page, TEACHERS)
    # reported against as a set, from the student it starts at
    return _with_report_form(page, f"classset/{doc}", seeds[0])


# ── the link preview ──────────────────────────────────────────────────────────

# Where the tool is shared from. A preview's URLs must be absolute (Facebook and
# WhatsApp fetch the image themselves), so they name the public site even when the
# page is served locally. The tool moved from demo. to beta. on 2026-10-11; nginx
# sends the old name here.
PUBLIC_URL = f"https://{TOOL_HOST}"
SITE_URL = f"https://{SITE_HOST}"

# A chat app shows about a line of title and two of description before its "…", so
# the card says what the site is in those, and the details wait for the page.
PREVIEW_DESCRIPTION = "Practise the method, not the answers."


def _preview_tags(title: str, path: str, *, base: str = PUBLIC_URL) -> str:
    """The Open Graph and Twitter card tags for a page shared by link.

    The image is a real class set (static/preview.png, 1200×630): four students'
    first questions side by side, which says what the site does before anyone taps.
    """
    tags = {
        "og:type": "website",
        "og:site_name": "Chunking Tools · Exam Papers",
        "og:title": title,
        "og:description": PREVIEW_DESCRIPTION,
        "og:url": f"{base}{path}",
        "og:image": f"{PUBLIC_URL}/static/preview.png",
        "og:image:width": "1200",
        "og:image:height": "630",
        "og:image:alt": "Four students' versions of the same maths questions, side "
        "by side, each with its own numbers and memo answer",
    }
    return (
        "".join(
            f'<meta property="{k}" content="{html.escape(v)}">' for k, v in tags.items()
        )
        + '<meta name="twitter:card" content="summary_large_image">'
        + f'<meta name="description" content="{html.escape(PREVIEW_DESCRIPTION)}">'
    )


# ── the front page ────────────────────────────────────────────────────────────

# The splash a visitor meets before the tool: one question at a time, one student's
# numbers and memo, and a button that draws the next student's. The tool's own page
# stays as dense as the job needs; this one only has to show why you'd open it.


@lru_cache(maxsize=None)
def _home_questions(pid: str) -> tuple[str, ...]:
    """The paper's questions that change with the seed, in paper order.

    Which slots are generated is a property of the paper, not of the seed.
    """
    spec = _paper_spec(pid)
    seen: dict[str, None] = {}
    for rs in build_paper(spec, seed=1):
        if rs.generated:
            seen.setdefault(question_of(rs.slot.number))
    return tuple(seen)


def _home_part(rs: RenderedSlot) -> str:
    eq = (
        # focusable: a wide equation scrolls in its box, and a keyboard must reach it
        f'<div class="eq" tabindex="0">$${_tex_html(rs.display_math)}$$</div>'
        if rs.display_math
        else ""
    )
    graph = f'<div class="graph">{rs.graph_svg}</div>' if rs.graph_svg else ""
    if rs.is_stem:
        return f'<div class="stem"><div>{rs.instruction}</div>{eq}{graph}</div>'
    # the options of a tap or quantity part, with nothing to press: the memo is
    # beside it
    options = (
        rs.response.question_html(rs.slot.number, buttons=False)
        if isinstance(rs.response, Taps | Quantity)
        else ""
    )
    memo = ""
    if rs.memo_steps and isinstance(rs.response, Taps | Explain):
        # a memo that is a list (a line per gap or point), not a working that ends
        # in its answer: all of it shows
        first, *rest = map(_memo_step_html, rs.memo_steps)
        lines = first + "".join(f"<div>{line}</div>" for line in rest)
        memo = f'<div class="memo"><span class="memo-tag">Memo</span>{lines}</div>'
    elif rs.memo_steps:
        answer = _memo_step_html(rs.memo_steps[-1])
        working = "".join(f"<div>{_memo_step_html(s)}</div>" for s in rs.memo_steps)
        figure = f'<div class="graph">{rs.memo_svg}</div>' if rs.memo_svg else ""
        memo = (
            f'<div class="memo"><span class="memo-tag">Memo</span>{answer}{figure}'
            + (
                f"<details><summary>Full working</summary>{working}</details>"
                if len(rs.memo_steps) > 1
                else ""
            )
            + "</div>"
        )
    return (
        f'<div class="part"><span class="num">{rs.slot.number}</span>'
        f'<div class="body"><div>{rs.instruction}</div>{eq}{graph}{options}{memo}</div>'
        f'<span class="marks">({rs.slot.marks})</span></div>'
    )


@app.get("/home/paper/{pid}")
def home_question(
    pid: str,
    seed: Annotated[int, Query(ge=1, le=MAX_SEED)],
    q: str,
    beside: Annotated[int | None, Query(ge=1, le=MAX_SEED)] = None,
) -> HTMLResponse:
    """One question of one paper, with its memo, as a fragment for /home; with
    *beside*, each part in a pair with the same part of that paper."""
    spec = _paper_spec(pid)
    if q not in _home_questions(pid):
        raise HTTPException(404, f"{pid}: no generated question {q!r}")

    def parts(seed: int) -> list[str]:
        return [
            _home_part(rs)
            for rs in _build_paper(pid, spec, seed)
            if question_of(rs.slot.number) == q and (rs.generated or rs.is_stem)
        ]

    if beside is None:
        return HTMLResponse(prerender_body("".join(parts(seed))))
    # one row per part, so the two line up however long either one runs; which slots
    # a paper has doesn't depend on the seed
    pairs = zip(parts(seed), parts(beside), strict=True)
    return HTMLResponse(
        prerender_body(
            "".join(
                '<div class="pair">'
                f'<div><span class="whose">Paper #{seed:04d}</span>{a}</div>'
                f'<div><span class="whose">Paper #{beside:04d}</span>{b}</div></div>'
                for a, b in pairs
            )
        )
    )


@app.get("/home")
def home() -> HTMLResponse:
    # on the tool's own host, where it can be looked at before the landing page is up
    return _landing_page(tool="", url=f"{PUBLIC_URL}/home")


NEWS_DAYS = 3  # the tool's header and the landing page show the newest; /news has all


class NewsFileError(ValueError):
    """demo/news.html is not a list of <li> entries, each with its bold words."""


def _news_items() -> list[str]:
    """The days in demo/news.html, newest first, each one <li> with its
    indentation as written; a day with several entries has a <ul> in it."""
    text = (_HERE / "news.html").read_text(encoding="utf-8")
    body = text[text.index("-->") + 4 :] if text.startswith("<!--") else text
    day = "      <li><time"
    items = [day + i for i in body.split(day)[1:]]
    if not items or not all(i.rstrip().endswith("</li>") for i in items):
        raise NewsFileError(f"{_HERE / 'news.html'}: no <li> entries, or one unclosed")
    return items


def _news_in_brief(day: str) -> str:
    """*day*, one of _news_items, with only the bold words of each entry."""
    when = re.search(r"<time .*?</time>", day)
    heads = re.findall(r"<b>(.*?)</b>", day, flags=re.DOTALL)
    # the day is itself an <li>, and its only one when it has a single entry
    if when is None or len(heads) != max(day.count("<li>") - 1, 1):
        raise NewsFileError(f"{day[:60]!r}: each entry needs one <b>")
    lines = "".join(f"<li><b>{h.rstrip('.')}</b></li>" for h in heads)
    return f"      <li>{when.group()}<ul>{lines}</ul></li>\n"


def _landing_page(*, tool: str, url: str) -> HTMLResponse:
    """The front page, its links into the tool prefixed with *tool*: nothing on the
    tool's own host, the tool's address on the landing host."""
    page = with_theme(
        _with_asset_versions((_HERE / "home.html").read_text(encoding="utf-8"))
    ).replace("__TOOL__", tool)
    # one <select> rather than a tab per paper: a row of tabs ran off a phone's
    # screen (and off the card on a desktop) once there were ten papers
    # grouped by board, as in the tool's menu
    papers = "".join(
        f'<optgroup label="{html.escape(_PAPER_GROUPS[group][0])}">'
        + "".join(
            f'<option value="{pid}" data-pid="{pid}" '
            f'data-qs="{",".join(_home_questions(pid))}">'
            f"{html.escape(name.sitting)} · {name.paper}</option>"
            for papers in sittings.values()
            for pid, _spec, name in papers
        )
        + "</optgroup>"
        for group, sittings in _grouped_papers(PAPERS).items()
    )
    return HTMLResponse(
        page.replace("<!--katex-style-->", KATEX_LINK)
        # on the tool's host the brand leads here, to /home; on its own, to /
        .replace("<!--nav-->", nav(tool=tool, home="/" if tool else "/home"))
        .replace("<!--papers-->", papers)
        .replace(
            "<!--news-->\n",
            "".join(_news_in_brief(day) for day in _news_items()[:NEWS_DAYS]),
        )
        .replace(
            "<!--preview-->",
            _preview_tags(
                "Exam papers with new numbers + memo every time", "", base=url
            ),
        )
    )


@app.get("/news")
def news_page() -> HTMLResponse:
    page = with_theme(
        _with_asset_versions((_HERE / "whatsnew.html").read_text(encoding="utf-8"))
    )
    return HTMLResponse(
        page.replace("<!--nav-->", nav())
        .replace("<!--news-->\n", "".join(_news_items()))
        .replace("<!--preview-->", _preview_tags("What's new", "/news"))
    )


@app.get("/help")
def help_page() -> HTMLResponse:
    page = with_theme(
        _with_asset_versions((_HERE / "help.html").read_text(encoding="utf-8"))
    )
    return HTMLResponse(
        page.replace("<!--nav-->", nav(HELP)).replace(
            "<!--preview-->", _preview_tags("How to use the exam papers", "/help")
        )
    )


@app.get("/formulas")
def formulas_page() -> HTMLResponse:
    """The maths papers' formulas, ours: the exam's own sheet is linked from it."""
    return HTMLResponse(_formulas_html())


@lru_cache(maxsize=1)
def _formulas_html() -> str:
    # the formulas only change with the file, so they're rendered once a process
    page = (_HERE / "formulas.html").read_text(encoding="utf-8")
    head, body = page.split("<body>", 1)
    page = with_theme(_with_asset_versions(f"{head}<body>{prerender_body(body)}"))
    return (
        page.replace("<!--katex-style-->", KATEX_LINK)
        .replace("<!--nav-->", nav(HELP))
        .replace(
            "<!--preview-->",
            _preview_tags("Formulas for the maths papers", "/formulas"),
        )
    )


# ── the picker page ───────────────────────────────────────────────────────────


# demo/index.html is two pages: the reader's, and the teachers' with the class
# controls. What only one of them shows is between <!--students--> or <!--teachers-->
# and its closing mark.
_ONLY = {PAPERS_AREA: "students", TEACHERS: "teachers"}


def _tool_page(area: str) -> str:
    # Read per request so `--reload` shows template edits; the menu only changes
    # with the code, which a reload restarts anyway.
    page = (_HERE / "index.html").read_text(encoding="utf-8")
    for other, mark in _ONLY.items():
        if other == area:
            page = page.replace(f"<!--{mark}-->", "").replace(f"<!--/{mark}-->", "")
        else:
            page = re.sub(f"<!--{mark}-->.*?<!--/{mark}-->", "", page, flags=re.DOTALL)
    return (
        _with_asset_versions(page)
        .replace("<!--katex-style-->", KATEX_LINK)
        .replace("<!--nav-->", nav(area))
        .replace("<!--menu-->", _menu_html())
        .replace("<!--news-->\n", "".join(_news_items()[:NEWS_DAYS]))
        .replace(
            "<!--preview-->",
            _preview_tags(
                "Gr 12 NSC Maths Papers - new numbers + memo every time", area
            ),
        )
    )


@app.get("/")
def index(request: Request) -> Response:
    # a class set opened here until /teachers took the class controls
    if request.query_params.get("view") == "class":
        return RedirectResponse(f"{TEACHERS}?{request.url.query}", status_code=307)
    return HTMLResponse(_tool_page(PAPERS_AREA))


@app.get(TEACHERS)
def teachers() -> HTMLResponse:
    return HTMLResponse(_tool_page(TEACHERS))


class UnlabelledPaper(ValueError):
    """A paper's source doesn't read as "<year> <May/June|November> P<n>" (NSC) or
    "Cambridge <syllabus> <year> <sitting> P<n>" (P4, or a variant's P42)."""


class UnknownPaperGroup(ValueError):
    """A paper belongs in a menu group that _PAPER_GROUPS doesn't list, or its
    PaperSpec.curriculum isn't the board its source names."""


_SOURCE = re.compile(r"^(\d{4}) (May/June|November) P([12])$")
_CAMBRIDGE_SOURCE = re.compile(
    r"^Cambridge (\d{4}) (\d{4}) (Specimen|Feb/March|May/June|Oct/Nov) P([1-6]\d?)$"
)


@dataclass(frozen=True)
class PaperName:
    """How the site names a paper, read off its source."""

    group: str  # its menu group, a key of _PAPER_GROUPS: "nsc", "cambridge 0580"
    board: str  # "" for the NSC, else "Cambridge 0580": leads the name on its own
    sitting: str  # "May/June 2026", "Specimen 2025"
    paper: str  # "Paper 1"

    @property
    def label(self) -> str:
        return " · ".join(p for p in (self.board, self.sitting, self.paper) if p)


def _paper_name(source: str) -> PaperName:
    m = _SOURCE.match(source.removesuffix(" (partial)"))
    if m is not None:
        return PaperName("nsc", "", f"{m[2]} {m[1]}", f"Paper {m[3]}")
    m = _CAMBRIDGE_SOURCE.match(source)
    if m is not None:
        return PaperName(
            f"cambridge {m[1]}", f"Cambridge {m[1]}", f"{m[3]} {m[2]}", f"Paper {m[4]}"
        )
    raise UnlabelledPaper(f"can't name the paper from its source {source!r}")


def _paper_label(source: str) -> str:
    """A paper's name where it stands alone: "May/June 2026 · Paper 1"; a paper of
    another board than the NSC leads with it, "Cambridge 0580 · Specimen 2025 ·
    Paper 4"."""
    return _paper_name(source).label


# The menu's paper groups, in order: each one's heading, and who it is not
# affiliated with (its disclaimer). A key's first word is its board, which is the
# PaperSpec.curriculum of every paper in it.
# The board switch's name for each board (the first word of a group's key), in
# the switch's order.
_BOARDS = {"nsc": "NSC", "cambridge": "Cambridge"}
_PAPER_GROUPS = {
    "nsc": ("NSC Grade 12 Maths", "the Department of Basic Education"),
    "cambridge 0580": (
        "Cambridge IGCSE Maths 0580",
        "Cambridge University Press & Assessment",
    ),
    "cambridge 0625": (
        "Cambridge IGCSE Physics 0625",
        "Cambridge University Press & Assessment",
    ),
}


def _paper_group(pid: str, spec: PaperSpec) -> PaperName:
    """*spec*'s name, checked against the menu's groups."""
    name = _paper_name(spec.source)
    if name.group not in _PAPER_GROUPS:
        raise UnknownPaperGroup(
            f"{pid}: menu group {name.group!r} is not one of {list(_PAPER_GROUPS)}"
        )
    if name.group.split()[0] not in _BOARDS:
        raise UnknownPaperGroup(
            f"{pid}: board {name.group.split()[0]!r} is not one of {list(_BOARDS)}"
        )
    if name.group.split()[0] != spec.curriculum:
        raise UnknownPaperGroup(
            f"{pid}: its source names the board {name.group.split()[0]!r}, "
            f"its curriculum is {spec.curriculum!r}"
        )
    return name


def _grouped_papers(
    papers: dict[str, PaperSpec],
) -> dict[str, dict[str, list[tuple[str, PaperSpec, PaperName]]]]:
    """*papers* by menu group (in _PAPER_GROUPS's order), then by sitting (in the
    papers' own order: newest first)."""
    groups: dict[str, dict[str, list]] = {g: {} for g in _PAPER_GROUPS}
    for pid, spec in papers.items():
        name = _paper_group(pid, spec)
        groups[name.group].setdefault(name.sitting, []).append((pid, spec, name))
    return {g: sittings for g, sittings in groups.items() if sittings}


def _button(doc: str, form: str, title: str, short: str = "") -> str:
    # *short* names the document in a few words, where a list of hand-outs needs it
    data = f' data-short="{html.escape(short)}"' if short else ""
    return (
        f'<li><button class="doc" type="button" data-doc="{doc}"{data}>'
        f'<span class="doc-form">{form}</span>'
        f'<span class="doc-title">{title}</span></button></li>'
    )


def _tier_tag(heading: str, tier: str) -> str:
    if tier not in TIERS:
        raise UnknownTier(
            f"menu section {heading!r}: tier {tier!r} is not one of {sorted(TIERS)}"
        )
    return f'<span class="tier tier-{tier}">{TIERS[tier]}</span>'


def _section(heading: str, tier: str, buttons: list[str]) -> str:
    return (
        f'<section class="menu-section"><h2>{heading} {_tier_tag(heading, tier)}</h2>'
        f"<ul>{''.join(buttons)}</ul></section>"
    )


def _paper_button(pid: str, spec: PaperSpec, name: PaperName) -> str:
    # In the menu a row names the sitting and the group the board, so the button
    # shows only "Paper 1"; the chooser copies the whole button, lead and all, and
    # so names the paper in full.
    lead = " · ".join(p for p in (name.board, name.sitting) if p)
    draft = pid not in PAPERS
    return _button(
        f"paper/{pid}",
        f'<span class="doc-lead">{html.escape(lead)} · </span>{name.paper}',
        f"{'Draft · ' if draft else ''}{spec.total_marks} marks",
        short=f"{'Draft ' if draft else ''}{spec.source}",
    )


def _paper_section(group: str, sittings: dict[str, list]) -> str:
    heading, body = _PAPER_GROUPS[group]
    rows = "".join(
        f'<li class="sitting"><span class="sitting-name">{html.escape(sitting)}</span>'
        f'<ul class="sitting-papers">'
        + "".join(_paper_button(pid, spec, name) for pid, spec, name in papers)
        + "</ul></li>"
        for sitting, papers in sittings.items()
    )
    return (
        f'<section class="menu-section papers" data-board="{group.split()[0]}">'
        f"<h2>{heading} {_tier_tag(heading, _PAPER_TIER)}</h2>"
        f"<ul>{rows}</ul>"
        f'<p class="disclaimer">Independent practice material, not affiliated with'
        f" or endorsed by {html.escape(body)}.</p></section>"
    )


@lru_cache(maxsize=1)
def _menu_html() -> str:
    # the papers lead, on the left: they are what most visitors came for, and the
    # first document in the menu is the one a bare / opens; the sheets stack on the
    # right (one column on a phone), so the menu only ever scrolls down. Served
    # papers come before drafts, each group under its board's heading.
    drafts = {pid: s for pid, s in SITE_PAPERS.items() if pid not in PAPERS}
    groups = _grouped_papers({**PAPERS, **drafts})
    papers = "".join(
        _paper_section(group, sittings) for group, sittings in groups.items()
    )
    # A teacher works to one board, so with more than one the menu shows one at a
    # time (demo.js): the open paper's, else the one last picked. Without the
    # script every board shows, one under the other.
    boards = [b for b in _BOARDS if any(g.split()[0] == b for g in groups)]
    if len(boards) > 1:
        papers = (
            '<div class="boards" role="group" aria-label="Exam board">'
            + "".join(
                f'<button type="button" data-board="{b}" aria-pressed="false">'
                f"{_BOARDS[b]}</button>"
                for b in boards
            )
            + "</div>"
            + papers
        )
    sheets = []
    for heading, prefix, tier in _SHEET_SECTIONS:
        buttons = []
        for name in (n for n in SHEETS if n.startswith(prefix)):
            data = _make_sheet(name)(seed=1)  # only its labels are used
            buttons.append(_button(f"sheet/{name}", f"${data.form}$", data.title))
        sheets.append(_section(heading, tier, buttons))
    worksheets = [n for n in WORKSHEET_TITLES if DRAFTS or n in LIVE_WORKSHEETS]
    if worksheets:
        buttons = [
            _button(f"worksheet/{n}", f"${_WORKSHEET_FORMS[n]}$", title)
            for n in worksheets
            if (title := WORKSHEET_TITLES[n])
        ]
        sheets.append(_section("Practice worksheets", _WORKSHEET_TIER, buttons))
    return prerender_body(
        '<div class="menu-col">'
        + papers
        + '</div><div class="menu-col">'
        + "".join(sheets)
        + "</div>"
    )
