"""The short checks and the unfinished pages, as listed on /me.

A check is served at its own address whether or not it is listed here for visitors:
``listed`` is the user's decision, made per check. Until then its link shows only
where drafts are on (PIT_DRAFTS=1), so the way in can be tried before it is opened.
"""

from __future__ import annotations

import html
from dataclasses import dataclass

from placement.page import PATH as ALGEBRA_PATH
from placement.page import TITLE as ALGEBRA_TITLE
from placement.sequences_check import QUESTIONS as SEQUENCES_QUESTIONS
from placement.sequences_page import PATH as SEQUENCES_PATH
from placement.sequences_page import TITLE as SEQUENCES_TITLE


@dataclass(frozen=True)
class Entry:
    path: str
    title: str
    about: str
    listed: bool = False


CHECKS = (
    Entry(
        ALGEBRA_PATH,
        ALGEBRA_TITLE,
        "Three to seven questions, up to 30 minutes, on paper.",
        listed=True,
    ),
    Entry(
        SEQUENCES_PATH,
        SEQUENCES_TITLE,
        f"Up to {len(SEQUENCES_QUESTIONS)} short questions, about 15 minutes, "
        "on paper.",
        listed=True,
    ),
)

# served only where drafts are on; never listed for visitors
DRAFT_PAGES = (
    Entry("/entry/hyperbola_properties", "Step by step", "A hyperbola, line by line."),
)


def _section(heading: str, entries: list[Entry]) -> str:
    if not entries:
        return ""
    rows = "".join(
        f'<p class="go"><a href="{e.path}">{html.escape(e.title)}</a></p>'
        f"<p>{html.escape(e.about)}</p>"
        for e in entries
    )
    return f"<section><h2>{heading}</h2>{rows}</section>\n"


def checks_html(*, drafts: bool, checks: tuple[Entry, ...] = CHECKS) -> str:
    """The sections of links for /me; "" when there is nothing to list."""
    listed = _section("See where you stand", [c for c in checks if c.listed])
    if not drafts:
        return listed
    return (
        listed
        + _section("Checks, not listed yet", [c for c in checks if not c.listed])
        + _section("Drafts", list(DRAFT_PAGES))
    )
