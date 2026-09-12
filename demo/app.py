"""The demo site: pick a sheet or paper and get a fresh variant, generated live.

Every page comes from the real generators on request, the same code the CLI runs;
there is no pre-generated pool. A seed pins each variant (a paper prints it as its
ID), so any variant a link names can be reproduced exactly. Run locally:

    uv run uvicorn demo.app:app --reload     # then open http://127.0.0.1:8000/
"""

from __future__ import annotations

import importlib
import logging
import random
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from content.generators import SHEETS
from content.renderers.a4 import build_html
from content.renderers.katex_static import inline_style, prerender_body
from worksheets.paper import PAPERS, build_paper, render_paper_html

MAX_SEED = 9999  # a paper prints its seed as a four-digit ID
_HERE = Path(__file__).parent

log = logging.getLogger(__name__)
app = FastAPI(title="problem-instantiation-tool demo", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=_HERE / "static"), name="static")

Seed = Annotated[int | None, Query(ge=1, le=MAX_SEED)]

# Menu sections for the sheets, each in the registry's ladder order.
_SHEET_SECTIONS = (("Linear equations", "linear_"), ("Functions", "func_"))


def _make_sheet(name: str):
    return importlib.import_module(f"content.generators.{name}").make_sheet


def _pin(path: str) -> RedirectResponse:
    """Send an unseeded URL to a concrete seed, as the CLI does: the address then
    names the variant, so a reload or a shared link shows the same one."""
    seed = random.SystemRandom().randrange(1, MAX_SEED + 1)
    return RedirectResponse(f"{path}?seed={seed}", status_code=307)


@app.get("/sheet/{name}")
def sheet(name: str, seed: Seed = None) -> Response:
    # The registry check comes first: it is what stops `name` importing an
    # arbitrary module.
    if name not in SHEETS:
        raise HTTPException(404, f"no sheet {name!r}")
    if seed is None:
        return _pin(f"/sheet/{name}")
    return HTMLResponse(build_html(_make_sheet(name)(seed=seed)))


@app.get("/paper/{pid}")
def paper(pid: str, seed: Seed = None) -> Response:
    spec = PAPERS.get(pid)
    if spec is None:
        raise HTTPException(404, f"no paper {pid!r}")
    if seed is None:
        return _pin(f"/paper/{pid}")
    rendered = build_paper(spec, seed=seed)
    for warning in (w for rs in rendered for w in rs.warnings):
        log.warning("%s seed %d: %s", pid, seed, warning)
    return HTMLResponse(render_paper_html(spec, rendered, seed=seed))


@app.get("/")
def index() -> HTMLResponse:
    # Read per request so `--reload` shows template edits; the menu only changes
    # with the code, which a reload restarts anyway.
    page = (_HERE / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(
        page.replace("<!--katex-style-->", inline_style()).replace(
            "<!--menu-->", _menu_html()
        )
    )


def _button(doc: str, form: str, title: str) -> str:
    return (
        f'<li><button class="doc" type="button" data-doc="{doc}">'
        f'<span class="doc-form">{form}</span>'
        f'<span class="doc-title">{title}</span></button></li>'
    )


def _section(heading: str, buttons: list[str]) -> str:
    return f"<h2>{heading}</h2><ul>{''.join(buttons)}</ul>"


@lru_cache(maxsize=1)
def _menu_html() -> str:
    parts = []
    for heading, prefix in _SHEET_SECTIONS:
        buttons = []
        for name in (n for n in SHEETS if n.startswith(prefix)):
            data = _make_sheet(name)(seed=1)  # only its labels are used
            buttons.append(_button(f"sheet/{name}", f"${data.form}$", data.title))
        parts.append(_section(heading, buttons))
    papers = [
        _button(
            f"paper/{pid}",
            spec.title,
            f"Variable instantiation of {spec.source} · {spec.total_marks} marks",
        )
        for pid, spec in PAPERS.items()
    ]
    parts.append(_section("Exam papers", papers))
    return prerender_body("".join(parts))
