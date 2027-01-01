"""The front page of each area in the nav that isn't the viewer (/ and /teachers, in
demo/app.py): the reader's own page, and settings. What an area grows (a report, a
login) gets its own module and paths under the area's, made with
``demo.shell.page``."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from demo.checks import checks_html
from demo.shell import ME, SETTINGS, page

router = APIRouter()

_ME = """
<section>
  <h2>Your report</h2>
  <p>What you've got right, what you've missed and what to work on next, from the
     papers you've marked against their memos. One page, to print or to show a
     tutor.</p>
  <p class="go"><a href="/me/report">See your report →</a></p>
  <p>It's made from what is kept in this browser. Nothing is sent to us.</p>
</section>
"""

# a list of who to tell, kept in our mail and not on the site: no price, date or
# promise that it will open
_REVIEW = """
<section id="review-list">
  <h2>A plan from a person</h2>
  <p>Being planned, and not open yet: a person who reads the papers you've marked and
     writes you a plan, with what to work on and in what order. It's separate from the
     practice papers and from the report above.</p>
  <p class="go"><a
     href="mailto:hello@chunkingtools.com?subject=Personal%20review%20list">Ask
     us to tell you if it opens →</a></p>
  <p>The link opens your own mail app. Nothing is kept on this site.</p>
</section>
"""

_SETTINGS = """
<section>
  <h2>Light or dark</h2>
  <fieldset>
    <legend>Show pages</legend>
    <label class="choice"><input type="radio" name="theme" value="" checked>
      The same as this device</label>
    <label class="choice"><input type="radio" name="theme" value="light">
      Light</label>
    <label class="choice"><input type="radio" name="theme" value="dark"> Dark</label>
  </fieldset>
  <p id="theme-said" role="status"></p>
  <p>Kept in this browser. Practice sheets stay light, and so does anything you
     print.</p>
</section>
"""


@router.get(ME)
def me(request: Request) -> HTMLResponse:
    body = _ME + checks_html(drafts=request.app.state.drafts) + _REVIEW
    return HTMLResponse(page("My page", body, area=ME))


@router.get(SETTINGS)
def settings() -> HTMLResponse:
    script = '<script src="/static/settings.js" defer></script>\n'
    return HTMLResponse(page("Settings", _SETTINGS, area=SETTINGS, script=script))
