"""The front page of each area in the nav that isn't the papers themselves: teachers
and tutors, the reader's own page, settings. What an area grows (a report, a login)
gets its own module and paths under the area's, made with ``demo.shell.page``."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from demo.shell import ME, SETTINGS, TEACHERS, page

router = APIRouter()

_TEACHERS = """
<section>
  <h2>Hand a paper out to a class</h2>
  <p>Every student gets the same questions with their own numbers, and a memo to
     match.</p>
  <ol>
    <li>Choose the paper on <a href="/">the papers page</a>.</li>
    <li>Press <b>Hand out a class</b> for a link per student, or a few versions to
        print.</li>
    <li>Press <b>Class set</b> to see four students side by side, with their
        answers.</li>
  </ol>
  <p class="go"><a href="/help#teachers">The guide for teachers →</a></p>
</section>
"""

_ME = """
<section>
  <h2>Your report</h2>
  <p>What you've got right, what you've missed and what to work on next, from the
     papers you've marked against their memos. One page, to print or to show a
     tutor.</p>
  <p><a href="/me/report">See your report →</a></p>
  <p>It's made from what is kept in this browser. Nothing is sent to us.</p>
</section>
"""

_SETTINGS = """
<section>
  <h2>Light or dark</h2>
  <p>The switch is at the top of each paper for now. It is kept in this browser, for
     every paper.</p>
</section>
"""


@router.get(TEACHERS)
def teachers() -> HTMLResponse:
    return HTMLResponse(page("Teachers and tutors", _TEACHERS, area=TEACHERS))


@router.get(ME)
def me() -> HTMLResponse:
    return HTMLResponse(page("My page", _ME, area=ME))


@router.get(SETTINGS)
def settings() -> HTMLResponse:
    return HTMLResponse(page("Settings", _SETTINGS, area=SETTINGS))
