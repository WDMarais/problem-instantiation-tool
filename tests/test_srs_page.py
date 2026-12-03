"""The SRS teaser page: a day of a simulated student's route. Numbers only."""

import html
import re

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from srs.items import BOOKKEEPING, item_skills, programme
from srs.labels import label
from srs.page import FIRST_DAY, MAX_DAY, RouteDayError, render_route_html
from srs.schedule import fold
from srs.simulate import run


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


needs_deno = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")
client = TestClient(app_module.app)


@needs_deno
@pytest.mark.parametrize("day", [0, 3])
def test_the_page_shows_each_item_on_the_route(day):
    route = run("sim-1", day + 1)[-1].route
    page = render_route_html("sim-1", day)
    assert page.count('class="item"') == len(route.items)
    for key in route.items:
        assert f'data-item="{html.escape(key, quote=True)}"' in page
    assert "katex-error" not in page


@needs_deno
def test_steps_are_named_in_plain_words_never_by_skill_id():
    page = render_route_html("sim-1", 3)
    ever = {e.skill for d in run("sim-1", 4) for e in d.evidence}
    for skill in {s for it in programme() for s in item_skills(it.key)}:
        assert skill not in page
    for skill in ever - BOOKKEEPING:
        assert html.escape(label(skill)) in page


@needs_deno
def test_each_step_says_when_it_comes_back():
    day = 3
    page = render_route_html("sim-1", day)
    days = run("sim-1", day + 1)
    after = fold(e for d in days for e in d.evidence)
    worked = {e.skill for e in days[-1].evidence} - BOOKKEEPING
    for skill in worked:
        gap = after[skill].due_day - day
        when = "back tomorrow" if gap == 1 else f"back in {gap} days"
        row = re.search(
            re.escape(html.escape(label(skill))) + r".*?</span>"
            r'<span class="next">([^<]*)</span>',
            page,
        )
        assert row and row.group(1) == when


@needs_deno
def test_the_page_lays_out_for_a_phone():
    page = render_route_html("sim-1", 0)
    head = page.split("</head>")[0]
    assert '<meta name="viewport" content="width=device-width' in head


@needs_deno
@pytest.mark.parametrize("day", [2, 6, 13])
def test_every_figure_sits_in_the_papers_figure_box(day):
    # the box is what gives a figure its light card in dark mode; bare, its labels'
    # white glyph halos show as blotches on the dark page
    page = render_route_html("sim-1", day)
    before, *svgs = page.split("<svg")
    figures = 0
    for i, svg in enumerate(svgs):
        if 'paint-order="stroke"' not in svg.split("</svg>")[0]:
            continue  # KaTeX's inline glyphs, not a figure
        figures += 1
        preceding = before if i == 0 else svgs[i - 1]
        assert preceding.endswith('<div class="slot-graph">')
    assert figures


@pytest.mark.parametrize("name", ["sim-1", "sim-2"])
def test_what_the_page_says_about_spacing_holds_over_the_whole_preview(name):
    """The page says a wrong step is back within a day or two, and each right day
    after that pushes the next review further out."""
    ledger, gap_after_pass = [], {}
    for d in run(name, MAX_DAY + 1):
        ledger += d.evidence
        after = fold(ledger)
        passed: dict[str, bool] = {}
        for e in d.evidence:
            passed[e.skill] = passed.get(e.skill, True) and e.outcome == "pass"
        for skill, ok in passed.items():
            if skill in BOOKKEEPING:
                continue
            gap = after[skill].due_day - d.route.day
            if not ok:
                assert 1 <= gap <= 2, (d.route.day, skill, gap)
                gap_after_pass.pop(skill, None)
                continue
            assert gap >= gap_after_pass.get(skill, 1), (d.route.day, skill, gap)
            gap_after_pass[skill] = gap


@pytest.mark.parametrize("day", [-1, MAX_DAY + 1])
def test_a_day_out_of_range_is_loud(day):
    with pytest.raises(RouteDayError):
        render_route_html("sim-1", day)


@needs_deno
def test_the_route_is_served_without_the_drafts():
    assert not app_module.DRAFTS
    page = client.get("/srs/simulated?student=t&day=1")
    assert page.status_code == 200
    assert 'href="/srs/simulated?student=t&amp;day=2"' in page.text
    assert client.get(f"/srs/simulated?day={MAX_DAY + 1}").status_code == 400


@needs_deno
def test_with_no_day_the_page_opens_a_week_in():
    page = client.get("/srs/simulated")
    assert page.status_code == 200
    assert f"maths revision: day {FIRST_DAY}</h1>" in page.text


# ── light and dark ────────────────────────────────────────────────────────────

ORIGIN = "http://pit.test"

# the contrast of each kind of mark against the page, as WCAG computes it
CONTRASTS = """() => {
  const rgb = s => s.match(/[\\d.]+/g).slice(0, 3).map(Number);
  const lum = c => { const [r, g, b] = c.map(v => { v /= 255;
    return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const ratio = (a, b) => {
    const [x, y] = [lum(rgb(a)), lum(rgb(b))].sort((p, q) => q - p);
    return (x + 0.05) / (y + 0.05); };
  const page = getComputedStyle(document.querySelector('.doc')).backgroundColor;
  const first = sel => document.querySelector(sel);
  const out = {};
  for (const [name, sel, prop] of [['right', '.pass .mark', 'color'],
                                   ['wrong', '.fail .mark', 'color'],
                                   ['missed', '.strip i.f', 'boxShadow']]) {
    const el = first(sel);
    const c = getComputedStyle(el)[prop].match(/rgba?\\([^)]*\\)/)[0];
    out[name] = Math.round(ratio(c, page) * 10) / 10;
  }
  return out;
}"""


def _in_a_browser(evaluate: str, **context):
    """/srs/simulated in headless Chromium, served in-process; what ``evaluate``
    returns."""
    sync = pytest.importorskip("playwright.sync_api")
    from worksheets.generate import _chrome_slot

    def serve(route):
        got = client.get(route.request.url.removeprefix(ORIGIN))
        route.fulfill(
            status=got.status_code,
            body=got.content,
            headers={"content-type": got.headers.get("content-type", "text/plain")},
        )

    with _chrome_slot(), sync.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_context(**context).new_page()
        page.route(f"{ORIGIN}/**", serve)
        page.goto(f"{ORIGIN}/srs/simulated")
        got = page.evaluate(evaluate)
        browser.close()
    return got


@needs_deno
def test_every_fold_out_is_a_fingers_size_on_a_phone():
    phone = {"is_mobile": True, "has_touch": True}
    heights = _in_a_browser(
        "() => [...document.querySelectorAll('summary')]"
        ".map(s => Math.round(s.getBoundingClientRect().height))",
        viewport={"width": 390, "height": 844},
        **phone,
    )
    assert heights and min(heights) >= 44, sorted(set(heights))


@needs_deno
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_right_and_wrong_marks_stand_out_on_a_light_or_dark_page(scheme):
    # dark-red ✗ and dark-green ✓ drawn for a white page all but vanish on the
    # dark one; 3:1 is WCAG's floor for a mark that carries meaning
    got = _in_a_browser(CONTRASTS, color_scheme=scheme)
    assert min(got.values()) >= 3, got
