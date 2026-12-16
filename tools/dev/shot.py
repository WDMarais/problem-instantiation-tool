"""
Screenshots for checking a page by eye, through Playwright's headless Chromium
(the project dependency; `uv run playwright install --only-shell chromium` once
per Playwright upgrade).

    uv run python tools/dev/shot.py question /paper/2026_mj_p2?seed=4 q3 out.png
    uv run python tools/dev/shot.py label /paper/2026_mj_p2?seed=4 3.4 out.png \
        --tab memo --height 900
    uv run python tools/dev/shot.py memo /paper/2026_mj_p2?seed=4 7 out.png
    uv run python tools/dev/shot.py memo /paper/2026_mj_p2?seed=4 7 out.png \
        --width 390 --dark
    uv run python tools/dev/shot.py svg parallel_lines_circle out.png --seeds 0 1 2
    uv run python tools/dev/shot.py menu / out.png --width 390 --height 844
    uv run python tools/dev/shot.py page /srs/simulated?day=3 out.png --width 390
    uv run python tools/dev/shot.py sweep var/sweep/before /home /help \
        /paper/2025_nov_p2?seed=1 --widths 390 1280

- **question**: the question tab ``QID`` of a paper page (clicked in its nav), at
  the sheet's full width;
- **label**: the full page clipped from just above the first element whose whole
  text is ``LABEL`` (a part number such as 3.4), on the paper or a nav tab;
- **memo**: the memo rows of question ``QNUM`` (7 → 7, 7.1, 7.2, …), clipped
  together from the memo tab (``--width 390`` as a phone, ``--dark``);
- **svg**: the template diagrams (``card.graph_svg``) of a problem for a few
  seeds, side by side; no server needed.
- **menu**: the page with its chooser clicked open, the viewport as it is (a phone
  at ``--width 390``).
- **page**: the whole page, top to bottom, as a phone browser shows it at
  ``--width`` (mobile emulation, so a page with no viewport meta tag is laid out
  at 980 px and shrunk, as on a real phone), with horizontal scroll reported.
  ``--dark`` emulates a system set to dark.
- **sweep**: ``page`` for every URL at every ``--widths``, light and dark, into
  ``OUTDIR`` with an ``index.html`` grid to look through (a row per URL); the
  same warnings as ``page``, per shot. Widths up to 600 are a phone.

A URL starting with "/" goes to the local dev server (tools/dev/server.sh).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
import devport  # noqa: E402


class LabelNotFoundError(LookupError):
    """No visible element on the page has exactly the asked text."""


def _url(u: str) -> str:
    return devport.base_url() + u if u.startswith("/") else u


def _open_tab(page, tab: str) -> None:
    # a long paper's questions are switched by the dropdown, its tabs hidden
    if tab != "memo" and page.locator(".qnav.long").count():
        page.select_option(".qnav select", tab)
    elif page.locator(f'.qnav a[data-target="{tab}"]').is_visible():
        page.click(f'.qnav a[data-target="{tab}"]')
    else:  # a phone: the tabs are one dropdown
        page.select_option(".qnav select", tab)
    page.wait_for_timeout(300)


def question(page, url: str, qid: str, out: str) -> None:
    page.set_viewport_size({"width": 900, "height": 1300})
    page.goto(_url(url))
    page.wait_for_timeout(600)
    _open_tab(page, qid)
    # the tab's own box clips what hangs left of it (the nav, the part numbers),
    # so clip the page to the sheet's width and the tab's height instead
    page.add_style_tag(content=".pit-open { display: none !important; }")
    clip = page.evaluate(_SPAN, qid)
    page.screenshot(path=out, full_page=True, clip=clip)


_SPAN = """(qid) => {
  const doc = document.querySelector('.doc').getBoundingClientRect();
  const q = document.getElementById(qid).getBoundingClientRect();
  return {x: doc.left + window.scrollX, y: q.top + window.scrollY - 10,
          width: doc.width, height: q.height + 20};
}"""


_FIND = """(lab) => {
  const els = [...document.querySelectorAll('*')].filter(
    e => e.offsetParent && e.children.length === 0 && e.textContent.trim() === lab);
  return els.length ? els[0].getBoundingClientRect().top + window.scrollY : -1;
}"""


def label(page, url: str, lab: str, out: str, tab: str, height: int) -> None:
    page.set_viewport_size({"width": 1200, "height": 1400})
    page.goto(_url(url))
    page.wait_for_timeout(600)
    if tab != "paper":
        _open_tab(page, tab)
    y = page.evaluate(_FIND, lab)
    if y < 0:
        raise LabelNotFoundError(f"no visible element reads exactly {lab!r}")
    clip = {"x": 0, "y": max(0, y - 120), "width": 1200, "height": height}
    page.screenshot(path=out, full_page=True, clip=clip)


_ROWS = """(q) => {
  const rows = [...document.querySelectorAll('#memo .memo-row')].filter(r => {
    const n = r.querySelector('.memo-num')?.textContent.trim() || '';
    return n === q || n.startsWith(q + '.') || n.startsWith(q + '(');
  });
  if (!rows.length) return null;
  const top = rows[0].getBoundingClientRect().top + window.scrollY;
  const last = rows[rows.length - 1].getBoundingClientRect();
  return [top, last.bottom + window.scrollY - top];
}"""


def memo(page, url: str, qnum: str, out: str, width: int = 1200) -> None:
    page.set_viewport_size({"width": width, "height": 1400})
    page.goto(_url(url))
    page.wait_for_timeout(600)
    _open_tab(page, "memo")
    span = page.evaluate(_ROWS, qnum)
    if span is None:
        raise LabelNotFoundError(f"no memo row is {qnum}, {qnum}.* or {qnum}(*)")
    top, height = span
    clip = {"x": 0, "y": max(0, top - 10), "width": width, "height": height + 20}
    page.screenshot(path=out, full_page=True, clip=clip)


def menu(page, url: str, out: str, width: int, height: int) -> None:
    page.set_viewport_size({"width": width, "height": height})
    page.goto(_url(url))
    page.wait_for_timeout(600)
    page.click("#choose")
    page.wait_for_timeout(300)
    page.screenshot(path=out)


def whole(page, url: str, out: str, width: int) -> None:
    page.set_viewport_size({"width": width, "height": 844})
    page.goto(_url(url))
    page.wait_for_timeout(600)
    wide = page.evaluate("document.documentElement.scrollWidth")
    seen = page.evaluate("window.innerWidth")
    if seen != width:
        print(f"no phone layout: {url} laid out {seen} px wide, shrunk to {width}")
    elif wide > width:
        print(f"horizontal scroll: {url} is {wide} px wide at {width}")
    page.screenshot(path=out, full_page=True)


def _slug(url: str) -> str:
    keep = "".join(c if c.isalnum() else "-" for c in url.split("//")[-1])
    return "-".join(filter(None, keep.split("-")))[-80:] or "root"


def sweep(browser, urls: list[str], outdir: str, widths: list[int]) -> None:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for url in urls:
        cells = []
        for width in widths:
            for scheme in ("light", "dark"):
                on_phone = width <= 600
                page = browser.new_page(
                    color_scheme=scheme,
                    **({"is_mobile": True, "has_touch": True} if on_phone else {}),
                )
                name = f"{_slug(url)}-{width}-{scheme}.png"
                print(name, flush=True)
                try:
                    whole(page, url, str(out / name), width)
                finally:
                    page.close()
                cells.append(
                    f"<figure><figcaption>{width} {scheme}</figcaption>"
                    f'<a href="{name}"><img src="{name}" loading="lazy"></a></figure>'
                )
        rows.append(f"<h2>{url}</h2><div class=row>{''.join(cells)}</div>")
    (out / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>sweep</title><style>"
        "body{font:14px system-ui;margin:16px;background:#888}"
        ".row{display:flex;gap:12px;align-items:flex-start;overflow-x:auto}"
        "figure{margin:0}img{width:300px;border:1px solid #444}</style>"
        + "".join(rows),
        encoding="utf-8",
    )
    print(out / "index.html")


def svg(page, problem_id: str, out: str, seeds: list[int]) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry
    from worksheets.generate import PROBLEMS

    entry = PROBLEMS[problem_id]
    eng = Engine(registry=InMemoryRegistry({problem_id: entry.problem}))
    cells = "".join(
        "<div style='display:inline-block;margin:4px;border:1px solid #ccc'>"
        f"<b>seed {s}</b>"
        f"{entry.template(eng.instantiate(problem_id, seed=s).params).graph_svg}"
        "</div>"
        for s in seeds
    )
    page.set_viewport_size({"width": 1440, "height": 800})
    page.set_content(f"<body style='background:#fff;margin:0'>{cells}</body>")
    page.screenshot(path=out, full_page=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("question")
    q.add_argument("url")
    q.add_argument("qid")
    q.add_argument("out")
    lb = sub.add_parser("label")
    lb.add_argument("url")
    lb.add_argument("label")
    lb.add_argument("out")
    lb.add_argument("--tab", default="paper", help="'paper' or a nav tab (memo, q3)")
    lb.add_argument("--height", type=int, default=900)
    mm = sub.add_parser("memo")
    mm.add_argument("url")
    mm.add_argument("qnum")
    mm.add_argument("out")
    mm.add_argument("--width", type=int, default=1200, help="390: as a phone")
    mm.add_argument("--dark", action="store_true", help="as a system set to dark")
    sv = sub.add_parser("svg")
    sv.add_argument("problem_id")
    sv.add_argument("out")
    sv.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 5, 8])
    mn = sub.add_parser("menu")
    mn.add_argument("url")
    mn.add_argument("out")
    mn.add_argument("--width", type=int, default=1280)
    mn.add_argument("--height", type=int, default=800)
    pg = sub.add_parser("page")
    pg.add_argument("url")
    pg.add_argument("out")
    pg.add_argument("--width", type=int, default=390)
    pg.add_argument("--dark", action="store_true", help="as a system set to dark")
    sw = sub.add_parser("sweep")
    sw.add_argument("outdir")
    sw.add_argument("urls", nargs="+")
    sw.add_argument("--widths", type=int, nargs="+", default=[390, 1280])
    a = ap.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        if a.cmd == "sweep":
            try:
                sweep(browser, a.urls, a.outdir, a.widths)
            finally:
                browser.close()
            return
        # a phone honours (or lacks) the viewport meta tag; a desktop page ignores it
        on_phone = a.cmd in ("page", "memo") and a.width <= 600
        phone = {"is_mobile": True, "has_touch": True} if on_phone else {}
        if getattr(a, "dark", False):
            phone["color_scheme"] = "dark"
        page = browser.new_page(**phone)
        try:
            if a.cmd == "question":
                question(page, a.url, a.qid, a.out)
            elif a.cmd == "memo":
                memo(page, a.url, a.qnum, a.out, a.width)
            elif a.cmd == "label":
                label(page, a.url, a.label, a.out, a.tab, a.height)
            elif a.cmd == "page":
                whole(page, a.url, a.out, a.width)
            elif a.cmd == "menu":
                menu(page, a.url, a.out, a.width, a.height)
            else:
                svg(page, a.problem_id, a.out, a.seeds)
        finally:
            browser.close()
    print(a.out)


if __name__ == "__main__":
    main()
