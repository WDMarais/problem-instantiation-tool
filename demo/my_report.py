"""The report on a student's own results, /me/report: the page around it and the names
it needs. The results are in the reader's browser and never come here: the script
(demo/static/myreport.js) works the report out there, from results.js.

The names (``placement.skill_names``) go in the page as data, not script, so the site's
policy lets them be without a hash.
"""

from __future__ import annotations

import json
from collections.abc import Mapping

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from demo.assets import static
from demo.shell import ME, page
from placement.sequences_page import PATH as SEQUENCES_PATH
from placement.skill_names import TOPICS, names, topic_of
from worksheets.paper import PaperSpec

PATH = "/me/report"
TITLE = "Your maths so far"

BODY = '<section id="my-report"><p>This report needs JavaScript.</p></section>'


def report_names(papers: Mapping[str, PaperSpec]) -> dict:
    """What the script needs to name a result: every skill's name and topic, each
    paper's title, each check's, the topics in order, and the ones an NSC student should
    expect."""
    nsc = {
        topic_of(slot.problem_id)
        for spec in papers.values()
        if spec.curriculum == "nsc"
        for slot in spec.slots
        if slot.problem_id is not None
    }
    topics = list(dict.fromkeys(TOPICS.values()))
    return {
        "skills": names(papers),
        "papers": {pid: spec.source for pid, spec in papers.items()},
        "checks": {"sequences": {"title": "Sequences check", "path": SEQUENCES_PATH}},
        "topics": topics,
        "expected": [t for t in topics if t in nsc],
    }


def names_block(papers: Mapping[str, PaperSpec]) -> str:
    """``report_names`` as the page's data block. "<" is escaped, so no name can end
    the element."""
    data = json.dumps(report_names(papers), ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/json" id="report-names">{data}</script>'


def report_page(papers: Mapping[str, PaperSpec]) -> str:
    """The whole page, the same for every reader."""
    return page(
        TITLE,
        f"{BODY}{names_block(papers)}",
        area=ME,
        head=f'<link rel="stylesheet" href="{static("myreport.css")}">\n',
        script=f'<script src="{static("results.js")}" defer></script>\n'
        f'<script src="{static("attempts.js")}" defer></script>\n'
        f'<script src="{static("myreport.js")}" defer></script>\n',
    )


def report_router(papers: Mapping[str, PaperSpec]) -> APIRouter:
    """The report's route, for a site that serves these ``papers``."""
    router = APIRouter()

    @router.get(PATH)
    def my_report() -> HTMLResponse:
        return HTMLResponse(report_page(papers))

    return router
