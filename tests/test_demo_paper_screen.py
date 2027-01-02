"""A paper worked on screen, in a browser. The exam-pace clock, under a fake clock: it
counts down from the marks' worth of time, counts the marks of the parts ticked done
beside the exam's pace, times each question's tab (a table under the bar, with the
total), warns at 10 minutes left and at time up, runs on into overtime, pauses,
finishes (offered at the last tick) and survives a reload; Start over clears it, and
another tab has its own. And light or dark: it follows the system or the reader's
pick, figures keep their printed colours, and print stays light. Every state passes
axe-core's accessibility rules, light and dark, on a laptop and a phone. Numbers only:
the page is a generated paper. Requests go to the app in-process.
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from worksheets.generate import _chrome_slot

playwright = pytest.importorskip("playwright.sync_api")


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


pytestmark = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")

client = TestClient(app_module.app)
ORIGIN = "http://pit.test"
PAPER = "/paper/2025_mj_p1?seed=7"


def _serve(route):
    path = route.request.url.removeprefix(ORIGIN)
    got = client.get(path)
    route.fulfill(
        status=got.status_code,
        body=got.content,
        headers={"content-type": got.headers.get("content-type", "text/plain")},
    )


@pytest.fixture(scope="module")
def browser():
    with _chrome_slot(), playwright.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.clock.install()
    page.goto(ORIGIN + PAPER)
    yield page
    context.close()


def _face(page) -> str:
    return page.locator(".pt-face").inner_text()


def _left(page) -> int:
    """The clock's time left in seconds, negative in overtime."""
    face = _face(page)
    h, m, s = ([0] + [int(x) for x in re.findall(r"\d+", face)])[-3:]
    return (h * 3600 + m * 60 + s) * (-1 if face.endswith("over") else 1)


def _shows(page, left: int) -> bool:
    # the face is redrawn each second, so it may be a second behind
    return 0 <= _left(page) - left <= 1


def _go(page, span: str) -> None:
    # "h:mm:ss" ahead, without running every second between: a jump, then the last
    # second and a bit run, so the clock ticks
    h, m, s = (int(x) for x in span.split(":"))
    ms = (h * 3600 + m * 60 + s) * 1000
    page.clock.fast_forward(ms - 1100)
    page.clock.run_for(1100)


def _still(page) -> None:
    """Hold the fake clock still between steps: on a busy machine, real seconds
    passing between them would otherwise show up in times read to the second.
    A number given to pause_at is seconds, not Date.now()'s milliseconds; read as
    milliseconds the clock lands in the year 58964, and results.js rightly refuses
    that date."""
    page.clock.pause_at((page.evaluate("Date.now()") + 1000) / 1000)


def _marks_of(page, question: str) -> int:
    text = page.locator(f"#{question} .q-marks").inner_text()
    return int(re.sub(r"\D", "", text))


def test_the_clock_counts_down_three_hours(page):
    assert page.locator(".pt-start").inner_text() == "Time it: 3 h"
    page.click(".pt-start")
    assert _face(page) == "3:00:00 left"
    _go(page, "01:00:00")
    assert _shows(page, 2 * 3600)


def _ticked(page, n: int) -> int:
    """Tick the first *n* parts done; their marks."""
    ticks = page.locator(".pt-tick")
    marks = 0
    for i in range(n):
        ticks.nth(i).click()
        slot = ticks.nth(i).locator("xpath=..")
        marks += int(re.sub(r"\D", "", slot.locator(".slot-marks").inner_text()))
    return marks


def test_parts_ticked_done_count_beside_the_exam_pace(page):
    assert page.locator(".pt-tally").is_hidden()
    got = _ticked(page, 3)
    assert page.locator(".pt-tally").inner_text() == f"{got} of 150 marks done"
    page.click(".pt-start")
    # no pace until 10 marks' worth of time (12 minutes) has gone
    _go(page, "00:11:50")
    assert "pace" not in page.locator(".pt-tally").inner_text()
    _go(page, "00:48:12")
    # an hour at 72 s a mark: 50 marks (and the display may be a second behind)
    assert page.locator(".pt-tally").inner_text() == (
        f"{got} of 150 marks done · exam pace 50"
    )
    # untick one: it comes off
    page.locator(".pt-tick").nth(0).click()
    assert not page.locator(".pt-tally").inner_text().startswith(f"{got} ")
    page.locator(".pt-tick").nth(0).click()
    # kept over a reload
    page.reload()
    page.clock.run_for(1000)
    assert page.locator(".pt-tally").inner_text().startswith(f"{got} of 150")


def test_start_over_clears_the_clock_the_ticks_and_the_marks(page):
    over = page.locator(".pt-btn:text('Start over')")
    # there before anything is started: a paper come back to can be worked fresh
    assert over.is_visible()
    page.click(".pt-start")
    _ticked(page, 2)
    page.click('.qnav a[data-target="memo"]')
    page.locator(".sm-pick button").last.click()
    assert page.locator(".sm-tally").inner_text().startswith("Your marks: ")
    # asked first; a no keeps everything
    page.once("dialog", lambda d: d.dismiss())
    over.click()
    assert page.locator(".pt-face").is_visible()
    page.once("dialog", lambda d: d.accept())
    over.click()
    assert page.locator(".pt-start").is_visible()
    assert page.locator(".pt-tally").is_hidden()
    assert page.locator('.pt-tick[aria-pressed="true"]').count() == 0
    assert page.locator('.sm-pick button[aria-pressed="true"]').count() == 0
    # and they stay cleared over a reload
    page.reload()
    page.click('.qnav a[data-target="memo"]')
    assert page.locator('.sm-pick button[aria-pressed="true"]').count() == 0
    assert page.locator(".pt-start").is_visible()


def test_once_the_clock_starts_each_question_says_what_the_ticks_are_for(page):
    hint = page.locator("#q1 .pt-hint")
    assert hint.is_hidden()
    page.click(".pt-start")
    assert hint.inner_text().startswith("Tick the box in a part's corner")
    # gone at the first tick: it's been found
    _ticked(page, 1)
    assert hint.is_hidden()


TABLE = """() => [...document.querySelectorAll('.pt-times tr')]
  .map(tr => [...tr.cells].map(c => c.textContent))"""


def _times(page) -> list[list[str]]:
    """The table of times, opened from the bar if it isn't open: its rows' cells."""
    if page.locator(".pt-times").is_hidden():
        page.click(".pt-btn:text('Times')")
    return page.evaluate(TABLE)


def _exam(page, question: str) -> str:
    # 1.2 minutes a mark, as m:ss
    secs = round(_marks_of(page, question) * 72)
    return f"{secs // 60}:{secs % 60:02d}"


def test_the_bar_s_table_has_each_question_s_time_and_the_total(page):
    _still(page)
    page.click(".pt-start")
    page.click('.qnav a[data-target="q3"]')
    _go(page, "00:10:00")
    page.click('.qnav a[data-target="q1"]')
    _go(page, "00:04:00")
    # back to Q3: hopping adds to it
    page.click('.qnav a[data-target="q3"]')
    _go(page, "00:06:00")
    # a few seconds still count: a question looked at is listed
    page.click('.qnav a[data-target="q5"]')
    _go(page, "00:00:05")
    # paused time is no question's
    page.click(".pt-btn:text('Pause')")
    _go(page, "00:30:00")
    q1, q3, q5 = (_exam(page, q) for q in ("q1", "q3", "q5"))
    exam = sum(_marks_of(page, q) * 72 for q in ("q1", "q3", "q5"))
    rows = _times(page)
    assert rows[:4] == [
        ["Question", "Time spent", "Exam time"],
        ["Q1", "4:00", q1],
        ["Q3", "16:00", q3],
        ["Q5", "0:05", q5],
    ]
    total = 20 * 60 + 5
    assert rows[4][:2] == ["Total", "20:05"]
    diff = abs(total - exam)
    word = "over" if total > exam else "under"
    assert page.locator(".pt-verdict").inner_text() == (
        f"{diff // 60}:{diff % 60:02d} {word} the exam's time for these questions."
    )
    # shut, and open again from any tab
    page.click(".pt-times .pt-btn:text('Close')")
    assert page.locator(".pt-times").is_hidden()
    page.click('.qnav a[data-target="memo"]')
    assert _times(page)[1] == ["Q1", "4:00", q1]


def test_a_question_s_time_has_its_self_marked_score_beside_it(page):
    _still(page)
    page.click(".pt-start")
    _go(page, "00:04:00")
    q1 = _exam(page, "q1")
    # nothing marked: no marks column
    assert _times(page)[1] == ["Q1", "4:00", q1]
    page.click('.qnav a[data-target="memo"]')
    rows = page.locator("#memo .memo-row").filter(has=page.locator(".sm-pick"))
    q1_rows = [
        rows.nth(i)
        for i in range(rows.count())
        if rows.nth(i).locator(".memo-num").inner_text().strip().startswith("1.")
    ]
    # one line marked: its score, and how many lines are left
    first_out = q1_rows[0].locator(".sm-pick button").count() - 1
    q1_rows[0].locator(".sm-pick button").last.click()
    left = len(q1_rows) - 1
    assert _times(page)[1] == [
        "Q1",
        "4:00",
        q1,
        f"{first_out}/{first_out}, {left} line{'' if left == 1 else 's'} to mark",
    ]
    # every line: the question's score, one mark dropped
    for row in q1_rows[1:]:
        row.locator(".sm-pick button").last.click()
    q1_rows[-1].locator(".sm-pick button").nth(-2).click()
    out = _marks_of(page, "q1")
    assert _times(page)[1] == ["Q1", "4:00", q1, f"{out - 1}/{out}"]


def test_a_lettered_paper_s_marks_are_tallied_by_question(browser):
    # 5(a) and 5(b) are one question's lines: one score each question, not each line
    from worksheets.paper import PAPERS, question_of

    spec = PAPERS["0580_2025_specimen_p4"]
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.goto(f"{ORIGIN}/paper/0580_2025_specimen_p4?seed=7")
    page.click('.qnav a[data-target="memo"]')
    # 24 questions: the chips start folded under one line, which says what's left
    fold = page.locator(".sm-fold")
    assert not page.locator(".sm-q").first.is_visible()
    assert "lines still to mark" in fold.locator("summary").inner_text()
    fold.locator("summary").click()
    chips = page.locator(".sm-q").all_inner_texts()
    questions = list(dict.fromkeys(question_of(s.number) for s in spec.slots))
    assert [c.split()[0] for c in chips] == [f"Q{q}" for q in questions]
    assert page.locator(".sm-q").first.is_visible()
    context.close()


def test_a_paper_that_fits_a_row_shows_its_question_marks_open(page):
    page.click('.qnav a[data-target="memo"]')
    assert page.locator(".sm-fold").count() == 0
    assert page.locator(".sm-q").first.is_visible()
    assert page.locator(".sm-questions .sm-left").is_visible()


def test_a_tick_is_named_for_its_part(page):
    tick = page.get_by_role("button", name="1.1.1 done")
    assert tick.get_attribute("aria-pressed") == "false"
    tick.click()
    assert tick.get_attribute("aria-pressed") == "true"


def test_a_page_in_the_background_counts_for_no_question(page):
    _still(page)
    page.click(".pt-start")
    page.click('.qnav a[data-target="q2"]')
    _go(page, "00:05:00")
    page.evaluate(
        """() => {
          Object.defineProperty(document, 'visibilityState', {value: 'hidden',
            configurable: true});
          document.dispatchEvent(new Event('visibilitychange'));
        }"""
    )
    _go(page, "00:20:00")
    page.evaluate(
        """() => {
          Object.defineProperty(document, 'visibilityState', {value: 'visible',
            configurable: true});
          document.dispatchEvent(new Event('visibilitychange'));
        }"""
    )
    assert ["Q2", "5:00", _exam(page, "q2")] in _times(page)


@pytest.mark.parametrize("width", [1280, 390])
def test_the_formulas_link_is_in_the_bar_at_any_width(browser, width):
    # on a phone the question tabs become a dropdown and the bar's links are hidden:
    # this one isn't a tab
    context = browser.new_context(viewport={"width": width, "height": 800})
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.goto(ORIGIN + PAPER)
    link = page.locator(".pt-clock a:text-is('Formulas')")
    assert link.is_visible() and link.get_attribute("href") == "/formulas"
    context.close()


def test_a_phone_gets_the_short_count(browser):
    context = browser.new_context(viewport={"width": 390, "height": 800})
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.clock.install()
    page.goto(ORIGIN + PAPER)
    got = _ticked(page, 2)
    page.click(".pt-start")
    _go(page, "01:00:02")
    assert page.locator(".pt-tally").inner_text() == f"{got}/150 · pace 50"
    context.close()


def test_it_warns_at_ten_minutes_left_and_at_time_up_then_counts_overtime(page):
    page.click(".pt-start")
    _go(page, "02:49:58")
    assert page.locator(".pt-alert").is_hidden()
    page.clock.run_for(3000)
    assert page.locator(".pt-alert").inner_text().startswith("10 minutes left.")
    page.click(".pt-alert button")
    _go(page, "00:10:00")
    assert page.locator(".pt-alert").inner_text().startswith("Time's up.")
    _go(page, "00:12:04")
    assert _shows(page, -(12 * 60 + 5))


def test_a_paused_clock_stands_still_and_a_reload_keeps_it(page):
    page.click(".pt-start")
    _go(page, "00:20:00")
    page.click(".pt-btn:text('Pause')")
    _go(page, "01:00:00")
    assert _face(page) == "2:40:00 left"
    page.reload()
    page.clock.run_for(1000)
    assert _face(page) == "2:40:00 left"
    page.click(".pt-btn:text('Resume')")
    _go(page, "00:05:00")
    assert _shows(page, 2 * 3600 + 35 * 60)
    # an alert already given is not given again on a reload
    _go(page, "02:30:00")
    page.reload()
    page.clock.run_for(1000)
    assert page.locator(".pt-alert").is_hidden()


def _tick_all(page) -> None:
    # every part, on whichever tab it sits: a hidden tab's ticks can't be clicked
    page.evaluate("document.querySelectorAll('.pt-tick').forEach(t => t.click())")


def test_the_last_tick_offers_finish_and_finish_stops_the_clock(page):
    page.click(".pt-start")
    _go(page, "01:30:00")
    # Finish is there all along, for a sitting stopped short
    assert page.locator(".pt-btn:text-is('Finish')").is_visible()
    _tick_all(page)
    offer = page.locator(".pt-alert").inner_text()
    assert offer.startswith("Every part is ticked done."), offer
    page.click(".pt-alert .pt-btn:text('Finish now')")
    done_in = _face(page)
    assert re.fullmatch(r"Done in 1:30:0\d", done_in), done_in
    bar = page.locator(".pt-alert").inner_text()
    assert bar.startswith(f"Paper done in {done_in[8:]}: "), bar
    assert re.search(r": 1:(29:5\d|30:00) under the exam's 3 h\.", bar), bar
    assert "150 of 150 marks ticked done." in bar
    assert page.locator(".pt-alert a").get_attribute("href") == "/me/report"
    # (axe waits on timers, so before the fake clock is held still below)
    assert _violations(page) == []
    # nothing left to pause or finish, and the clock stands still, over a reload too
    assert page.locator(".pt-btn:text('Pause')").is_hidden()
    assert page.locator(".pt-btn:text-is('Finish')").is_hidden()
    page.clock.pause_at((page.evaluate("Date.now()") + 3_600_000) / 1000)
    page.reload()
    page.clock.run_for(1000)
    assert _face(page) == done_in


def test_a_sitting_finished_short_counts_what_was_ticked(page):
    page.click(".pt-start")
    got = _ticked(page, 1)
    _go(page, "03:10:00")
    page.click(".pt-alert button")
    page.click(".pt-btn:text-is('Finish')")
    bar = page.locator(".pt-alert").inner_text()
    assert bar.startswith("Paper done in 3:10:0")
    assert "over the exam's 3 h." in bar
    assert f"{got} of 150 marks ticked done." in bar


def test_ticking_every_part_without_the_clock_just_says_so(page):
    _tick_all(page)
    assert (
        page.locator(".pt-alert").inner_text().startswith("All 150 marks ticked done.")
    )
    assert page.locator(".pt-start").is_visible()


def test_another_tab_on_the_same_paper_has_its_own_clock(page):
    _still(page)
    page.click(".pt-start")
    _ticked(page, 1)
    _go(page, "00:20:00")
    other = page.context.new_page()
    other.goto(ORIGIN + PAPER)
    assert other.locator(".pt-start").is_visible()
    assert other.locator('.pt-tick[aria-pressed="true"]').count() == 0
    # and this tab's sitting goes on
    assert _shows(page, 2 * 3600 + 40 * 60)


def test_a_redo_set_has_its_own_clock(page):
    page.click(".pt-start")
    page.goto(ORIGIN + PAPER + "&parts=1.1.2,4.3")
    marks = sum(
        int(m)
        for m in re.findall(
            r"\((\d+)\)", " ".join(page.locator(".slot-marks").all_inner_texts())
        )
    )
    assert (
        page.locator(".pt-start").inner_text() == f"Time it: {round(marks * 1.2)} min"
    )


# ── a link to one question ────────────────────────────────────────────────────

COPIED = """() => {
  window.copied = [];
  Object.defineProperty(navigator, 'clipboard', {
    value: { writeText: async t => { window.copied.push(t); } },
  });
}"""


def _part_numbers(page) -> list[str]:
    nums = page.locator(".qsection .slot:not(.stem) .slot-num").all_inner_texts()
    return [n.strip() for n in nums]


@pytest.mark.parametrize("held_back", ["", "&memo=0"])
def test_each_part_of_a_paper_copies_a_link_to_itself_alone(page, held_back):
    page.add_init_script(f"({COPIED})()")
    page.goto(f"{ORIGIN}/paper/2026_mj_p1?seed=7{held_back}#q6")
    numbers = page.locator("#q6 .slot:not(.stem) .slot-num").all_text_contents()
    links = page.locator("#q6 .pit-copy-link")
    assert links.count() == len(numbers) > 1
    at = numbers.index("6.2.2(b)")
    shown = page.locator("#q6 .slot:not(.stem)").nth(at).locator(".slot-instruction")
    asked = shown.inner_text()
    links.nth(at).click()
    page.locator(".pit-copied:text('Copied')").wait_for()
    (link,) = page.evaluate("window.copied")
    # the paper, the part, its number, and whether the memo is held back: no more
    assert link == f"{ORIGIN}/paper/2026_mj_p1?parts=6.2.2(b){held_back}&seed=7"
    page.goto(link)
    assert _part_numbers(page) == ["6.2.2(b)"]
    assert page.locator(".slot:not(.stem) .slot-instruction").inner_text() == asked
    assert page.locator(".pit-copy-link").count() == 0
    assert page.locator("#memo").count() == (0 if held_back else 1)


def test_a_part_that_uses_an_earlier_one_brings_it_along(page):
    # 8.3 alone never gives p, q and r, which 8.1 works out
    page.add_init_script(f"({COPIED})()")
    page.goto(f"{ORIGIN}/paper/2026_mj_p1?seed=7#q8")
    numbers = page.locator("#q8 .slot:not(.stem) .slot-num").all_text_contents()
    page.locator("#q8 .pit-copy-link").nth(numbers.index("8.3")).click()
    page.locator(".pit-copied:text('Copied, with 8.1, which it needs')").wait_for()
    (link,) = page.evaluate("window.copied")
    assert link == f"{ORIGIN}/paper/2026_mj_p1?parts=8.1,8.3&seed=7"
    page.goto(link)
    assert _part_numbers(page) == ["8.1", "8.3"]


def test_without_a_clipboard_the_link_is_shown_to_copy(page):
    page.add_init_script(
        "Object.defineProperty(navigator, 'clipboard', { value: undefined })"
    )
    page.goto(ORIGIN + PAPER)
    page.locator(".pit-copy-link").first.click()
    link = f"{ORIGIN}/paper/2025_mj_p1?parts=1.1.1&seed=7"
    page.locator(f".pit-copied:text('{link}')").wait_for()
    assert page.evaluate("getSelection().toString()") == link


@pytest.mark.parametrize("rest", ["", "&memo=0", "&redo=1"])
def test_new_numbers_draws_the_same_parts_again(page, rest):
    page.goto(f"{ORIGIN}/paper/2025_mj_p1?parts=1.1.2,4.3&seed=7{rest}")
    page.click(".pit-again button")
    page.wait_for_url(lambda u: "seed=7&" not in u and not u.endswith("seed=7"))
    m = re.fullmatch(
        re.escape(f"{ORIGIN}/paper/2025_mj_p1?parts=1.1.2,4.3&seed=")
        + r"(\d+)"
        + re.escape(rest),
        page.url,
    )
    assert m and 1 <= int(m[1]) <= 9999
    assert page.locator(".slot-num", has_text="1.1.2").count() == 1
    assert page.locator(".paper-id").inner_text() == f"Paper #{int(m[1]):04d}"


def test_the_links_never_print(page):
    page.emulate_media(media="print")
    assert page.locator(".pit-copy-link").first.is_hidden()
    page.goto(ORIGIN + PAPER + "&parts=1.1.2")
    assert page.locator(".pit-again").is_hidden()


# ── light and dark ────────────────────────────────────────────────────────────

COLOURS = """() => {
  const css = el => getComputedStyle(el);
  const fig = document.querySelector('.slot-graph svg');
  return {
    page: css(document.querySelector('.doc')).backgroundColor,
    ink: css(document.body).color,
    figure: fig && css(fig).backgroundColor,
  };
}"""
WHITE, INK = "rgb(255, 255, 255)", "rgb(26, 26, 26)"


@pytest.fixture
def dark_system(browser):
    context = browser.new_context(color_scheme="dark")
    context.route(f"{ORIGIN}/**", _serve)
    yield context
    context.close()


def test_a_paper_follows_a_dark_system_and_keeps_its_figures_light(dark_system):
    page = dark_system.new_page()
    # 2025 P1 question 4: a graph
    page.goto(ORIGIN + PAPER + "#q4")
    got = page.evaluate(COLOURS)
    assert got["page"] != WHITE and got["ink"] != INK
    # the figure keeps the colours it prints in, on a light card
    assert got["figure"] == WHITE
    assert page.locator(".pit-theme").inner_text() == "Light"


def test_a_picked_theme_is_kept_across_papers_and_never_printed(dark_system):
    page = dark_system.new_page()
    page.goto(ORIGIN + PAPER)
    page.click(".pit-theme")
    assert page.evaluate(COLOURS)["page"] == WHITE
    # the next paper opens light too, from its first paint
    page.goto(ORIGIN + "/paper/2025_mj_p2?seed=3")
    assert page.evaluate("document.documentElement.dataset.theme") == "light"
    assert page.evaluate(COLOURS)["page"] == WHITE
    page.click(".pit-theme")
    assert page.evaluate(COLOURS)["page"] != WHITE
    # picked dark, printed: the paper is printed as it always was
    page.emulate_media(media="print")
    got = page.evaluate(COLOURS)
    assert got["page"] == WHITE and got["ink"] == INK


# axe-core's automated accessibility rules (WCAG A/AA and best practice) over each
# state of a worked paper. It catches what it can see: names, roles, contrast,
# landmarks. How a screen reader actually reads the page still wants a person.
axe = pytest.importorskip("axe_playwright_python.sync_playwright").Axe()


def _violations(page) -> list[str]:
    found = axe.run(page).response["violations"]
    return [f"{v['id']}: {[n['target'] for n in v['nodes'][:3]]}" for v in found]


@pytest.mark.parametrize("width", [1280, 390])
def test_a_phone_is_told_to_have_the_formulas_on_paper_until_the_clock_starts(
    browser, width
):
    context = browser.new_context(viewport={"width": width, "height": 800})
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.goto(ORIGIN + PAPER)
    line = page.locator(".pt-on-paper")
    assert line.count() == 1 and line.is_visible() == (width == 390)
    assert line.locator("a").get_attribute("href") == "/formulas"
    if width == 390:
        page.emulate_media(media="print")
        assert line.is_hidden()
        page.emulate_media(media="screen")
        page.select_option(".qnav select", "memo")
        assert line.is_hidden()
        page.select_option(".qnav select", "q1")
        assert line.is_visible()
        page.click(".pt-start")
        assert line.is_hidden()
        # a paper with no formulas page of ours has no such line
        page.goto(ORIGIN + "/paper/0580_2025_specimen_p4?seed=7")
        assert page.locator(".pt-start").is_visible() and line.count() == 0
    context.close()


def test_the_formulas_page_fits_a_phone(browser):
    context = browser.new_context(
        viewport={"width": 360, "height": 800}, has_touch=True, is_mobile=True
    )
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.goto(ORIGIN + "/formulas")
    assert page.locator(".katex").count() >= 30
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
    context.close()


def _bar_height(page) -> int:
    return page.evaluate("document.querySelector('.qnav').offsetHeight")


@pytest.mark.parametrize("width", [360, 390])
def test_on_a_phone_the_running_clock_keeps_the_bar_small(browser, width):
    context = browser.new_context(
        viewport={"width": width, "height": 800}, has_touch=True, is_mobile=True
    )
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.clock.install()
    page.goto(ORIGIN + PAPER)
    idle = _bar_height(page)
    more = page.locator(".pt-more")
    assert more.is_hidden()
    page.click(".pt-start")
    _ticked(page, 1)
    _go(page, "01:00:00")
    assert "pace 50" in page.locator(".pt-tally").inner_text()
    # the time and Pause stay in reach, and starting the clock doesn't grow the bar
    assert page.locator(".pt-face").is_visible()
    assert page.locator(".pt-btn:text('Pause')").is_visible()
    assert _bar_height(page) <= idle
    # the rest is behind More, which closes once one of them is picked
    extras = page.locator(".pt-extra")
    assert extras.all_inner_texts() == ["Finish", "Formulas", "Times", "Start over"]
    assert not any(e.is_visible() for e in extras.all())
    more.click()
    assert more.get_attribute("aria-expanded") == "true"
    assert all(e.is_visible() for e in extras.all())
    assert page.locator(".pit-theme").is_visible()
    page.click(".pt-extra:text('Times')")
    assert page.locator(".pt-times").is_visible() and extras.first.is_hidden()
    assert more.get_attribute("aria-expanded") == "false"
    top = page.evaluate("parseFloat(document.querySelector('.pt-times').style.top)")
    assert top == _bar_height(page)
    page.click(".pt-times .pt-btn:text('Close')")
    assert page.evaluate("document.activeElement.className").endswith("pt-more")
    context.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_a_page_of_one_question_passes_axe_on_a_phone(browser, scheme):
    context = browser.new_context(
        viewport={"width": 390, "height": 800}, color_scheme=scheme
    )
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.goto(ORIGIN + "/paper/2026_mj_p1?parts=1.1.4&seed=710")
    assert page.locator(".pit-again button").is_visible()
    assert _violations(page) == []
    assert page.evaluate("document.documentElement.scrollWidth") <= 390
    context.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width", [1280, 390])
def test_every_state_of_a_worked_paper_passes_axe(browser, scheme, width):
    context = browser.new_context(
        viewport={"width": width, "height": 800}, color_scheme=scheme
    )
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.clock.install()
    page.goto(ORIGIN + PAPER)
    assert _violations(page) == [], "fresh"
    # the clock going, a part ticked, a question's memo open
    page.click(".pt-start")
    _ticked(page, 1)
    page.click("#q1 .q-memo-toggle")
    assert _violations(page) == [], "working Q1"
    # time up: the alert bar
    _go(page, "03:00:01")
    assert page.locator(".pt-alert").is_visible()
    assert _violations(page) == [], "time up"
    # the memo, self-marked, with the table of times open
    page.click(".pt-alert .pt-btn")
    # (a phone keeps Times behind More, and picks its tab from a list)
    if width < 600:
        page.click(".pt-more")
        assert _violations(page) == [], "More open"
    page.click(".pt-btn:text('Times')")
    if width < 600:
        page.select_option(".qnav select", "memo")
    else:
        page.click('.qnav a[data-target="memo"]')
    page.locator(".sm-pick button").first.click()
    assert _violations(page) == [], "memo"
    context.close()


def test_the_memo_leads_to_the_report_once_a_line_is_marked(page):
    page.click('.qnav a[data-target="memo"]')
    link = page.locator(".sm-intro a:text('See your report')")
    assert link.is_hidden()
    mark = page.locator(".sm-pick button").first
    mark.click()
    assert link.is_visible() and link.get_attribute("href") == "/me/report"
    mark.click()  # taken back
    assert link.is_hidden()
