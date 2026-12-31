"""
Every page the site can serve, at every seed: does each one build, and how slowly?

The site serves seeds 1..``MAX_SEED`` and nothing else, so the set of pages a visitor
can reach is finite, and this generates all of it. That is a guarantee rather than a
sample: a seed that hangs, raises or renders without its maths is found here instead
of by whoever opens the link. The first full run (2026-10-10) found P2 seed 1414
looping forever in ``regression_line``; on the live site that URL would have held one
of the two workers until a restart, and nothing at runtime stops a SymPy loop.

Four kinds of page, each probed the cheapest way that still means something:

- **paper** — every paper the site serves (``PAPERS``), through the
  ``/paper/<id>?seed=N`` route's own function with its KaTeX pre-render (the HTTP
  layer around it doesn't vary by seed). A page fails on an exception, on anything
  but a 200, or on a 200 with no KaTeX in it. About 0.5 s of work a page;
  600 pages took 41 s on 8 workers (2026-12-16).
- **sheet** — every acquisition sheet (``SHEETS``), generation only. The sheet's
  HTML is the a4 renderer over that data, which the paper sweep already exercises;
  what varies by seed is the draw. About 10 s for all of them.
- **worksheet** — every practice worksheet (``worksheets.practice_sets.TITLES``),
  probed as a paper is, through the ``/worksheet/<name>`` page's own function. They
  are drafts until the site serves them, so ask for them by name.
- **draft** — asked for by name, the papers still being filled in (``DRAFT_PAPERS``),
  generation only, since the site doesn't serve them yet. Run it before promoting one.

Each page runs under an alarm. A page that runs past it is a **HANG**, and its
traceback names the line it was stuck on — that is the line to read. Run this before
deploying any new or changed generator, and never alongside the full test suite: the
box has 7.8 GB and each worker holds a whole app.

    uv run python -m worksheets.sweep_seeds paper sheet [--first 1 --last 9999]
    uv run python -m worksheets.sweep_seeds sheet --only linear_collect --last 200
    uv run python -m worksheets.sweep_seeds draft --only 2024_nov_p1
    uv run python -m worksheets.sweep_seeds worksheet --pins
    uv run python -m worksheets.sweep_seeds paper sheet --pins   # + the pin check
    uv run python -m worksheets.sweep_seeds paper sheet --pins --changed-since BASE

``--changed-since BASE`` sweeps only the papers a change since commit ``BASE`` can
reach (``worksheets.change_gate``: the import graph, down to the template
functions each paper's problems use); anything it can't place counts as every
paper. Sheets, worksheets and drafts are swept whole either way.

With ``--pins`` the same pass is also ``pin_outputs check``: each served page is
built once, rendered and hashed, and what it found is saved for ``pin_outputs
accept``. A deploy then needs one run, not the two (~3 h and ~2 h) back to back.

The exit status is 1 if any page failed, so a deploy script can stop on it.
"""

from __future__ import annotations

import json
import signal
import sys
import time
import traceback
from collections.abc import Callable, Iterable, Iterator
from dataclasses import asdict, dataclass, field
from multiprocessing import Pool
from pathlib import Path

from worksheets.progress import Progress

KINDS = ("paper", "sheet", "worksheet", "draft")
# the slowest seen: 1.4 s a paper, 6 ms a sheet
TIMEOUT_S = {"paper": 30, "sheet": 10, "worksheet": 30, "draft": 30}


class Hang(Exception):
    """A page ran past its alarm; its traceback is where it was stuck."""


@dataclass(frozen=True)
class Page:
    kind: str  # paper | sheet | worksheet | draft
    name: str
    seed: int


@dataclass(frozen=True)
class Result:
    page: Page
    secs: float
    err: str  # "" when the page is clean
    pins: dict[str, str] | None = None  # {question: hash} (pin_outputs), when clean


# ── probing one page ──────────────────────────────────────────────────────────


def _get_paper(name: str, seed: int) -> tuple[str, dict[str, str]]:
    # The route's own steps, called on this thread — not through a TestClient,
    # which runs the route on a thread of its own: the alarm then interrupts only
    # the wait, the stuck page spins on, and the process can't exit past it. The
    # paper is built once, for the page and for its pins (pin_outputs).
    from demo.app import _paper_spec

    return _get_page("paper", name, _paper_spec(name), seed)


def _get_worksheet(name: str, seed: int) -> tuple[str, dict[str, str]]:
    # the spec from its module, not the route: the route has none without the drafts
    from worksheets.practice_sets import worksheet

    return _get_page("worksheet", name, worksheet(name), seed)


def _get_page(kind: str, name: str, spec, seed: int) -> tuple[str, dict[str, str]]:
    from demo.app import _build_paper, paper_page
    from worksheets.pin_outputs import hash_paper

    rendered = _build_paper(name, spec, seed)
    r = paper_page(name, spec, seed, rendered, kind=kind)
    if r.status_code != 200:
        return f"HTTP {r.status_code}", {}
    if b"katex" not in r.body:
        return "no KaTeX in the page", {}
    return "", hash_paper(rendered)


def _build_sheet(name: str, seed: int) -> tuple[str, dict[str, str]]:
    from demo.app import _make_sheet
    from worksheets.pin_outputs import hash_sheet

    return "", hash_sheet(_make_sheet(name)(seed=seed))


def _build_draft(name: str, seed: int) -> tuple[str, dict[str, str]]:
    from worksheets.paper import DRAFT_PAPERS, build_paper

    build_paper(DRAFT_PAPERS[name], seed=seed)
    return "", {}  # not served, so not pinned


PROBES: dict[str, Callable[[str, int], tuple[str, dict[str, str]]]] = {
    "paper": _get_paper,
    "sheet": _build_sheet,
    "worksheet": _get_worksheet,
    "draft": _build_draft,
}


def _alarm(*_) -> None:
    raise Hang


def _find_hang(e: BaseException | None) -> Hang | None:
    seen = set()
    while e is not None and id(e) not in seen:
        if isinstance(e, Hang):
            return e
        seen.add(id(e))
        e = e.__cause__ or e.__context__
    return None


def probe(page: Page, timeout: float | None = None) -> Result:
    """Build one page under an alarm; every failure is recorded, never raised.

    Must run on a process's main thread (SIGALRM). A HANG keeps the innermost frames
    of its traceback, so the report says where the loop is.
    """
    timeout = TIMEOUT_S[page.kind] if timeout is None else timeout
    previous = signal.signal(signal.SIGALRM, _alarm)
    t = time.perf_counter()
    signal.setitimer(signal.ITIMER_REAL, timeout)
    pins = None
    try:
        err, pins = PROBES[page.kind](page.name, page.seed)
    except Exception as e:  # noqa: BLE001 — record every failure, keep sweeping
        # the engine wraps a generator's errors (InstantiationError), so the alarm's
        # Hang can arrive as the cause of something else
        if hang := _find_hang(e):
            frames = traceback.format_tb(hang.__traceback__)[-3:]
            err = f"HANG past {timeout:g}s, stuck at:\n" + "".join(frames).rstrip()
        else:
            err = f"{type(e).__name__}: {e}"
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
    return Result(
        page, round(time.perf_counter() - t, 3), err, pins if not err else None
    )


# ── which pages ───────────────────────────────────────────────────────────────


def names(kind: str) -> tuple[str, ...]:
    """Every document of a kind, from the registries the site itself reads."""
    if kind == "paper":
        from worksheets.paper import PAPERS

        return tuple(PAPERS)
    if kind == "sheet":
        from content.generators import SHEETS

        return SHEETS
    if kind == "worksheet":
        from worksheets.practice_sets import TITLES

        return tuple(TITLES)
    if kind == "draft":
        from worksheets.paper import DRAFT_PAPERS

        return tuple(DRAFT_PAPERS)
    raise ValueError(f"no page kind {kind!r}; one of {KINDS}")


def pages(
    kinds: Iterable[str], first: int, last: int, only: Iterable[str] = ()
) -> list[Page]:
    only = set(only)
    known = {n for k in kinds for n in names(k)}
    if unknown := only - known:
        raise ValueError(f"--only names no such document: {sorted(unknown)}")
    return [
        Page(kind, name, seed)
        for kind in kinds
        for name in names(kind)
        if not only or name in only
        for seed in range(first, last + 1)
    ]


# ── the sweep ─────────────────────────────────────────────────────────────────


def sweep(todo: list[Page], workers: int) -> Iterator[Result]:
    """Every page's result, in whatever order the workers finish them."""
    if workers <= 1:
        yield from map(probe, todo)
        return
    with Pool(workers) as pool:
        yield from pool.imap_unordered(probe, todo, chunksize=4)


@dataclass
class Tally:
    pages: int = 0
    failed: list[Result] = field(default_factory=list)
    slowest: Result | None = None

    def add(self, r: Result) -> None:
        self.pages += 1
        if r.err:
            self.failed.append(r)
        if self.slowest is None or r.secs > self.slowest.secs:
            self.slowest = r


def summary(tallies: dict[tuple[str, str], Tally], secs: float) -> str:
    total = sum(t.pages for t in tallies.values())
    bad = sum(len(t.failed) for t in tallies.values())
    lines = [f"{total} pages in {secs:.0f}s: {total - bad} clean, {bad} failed", ""]
    for (kind, name), t in sorted(tallies.items()):
        n_bad = len(t.failed)
        slow = t.slowest
        lines.append(
            f"  {kind:<9} {name:<24} {t.pages:>6} pages  {n_bad:>4} failed"
            f"  slowest {slow.secs:.3f}s (seed {slow.page.seed})"
        )
    for (kind, name), t in sorted(tallies.items()):
        for r in sorted(t.failed, key=lambda r: r.page.seed)[:10]:
            lines += ["", f"{kind} {name} seed {r.page.seed}:", f"  {r.err}"]
        if len(t.failed) > 10:
            lines.append(f"  … and {len(t.failed) - 10} more of {name}")
    return "\n".join(lines)


def changed_only(todo: list[Page], base: str) -> list[Page]:
    """The paper pages a change since ``base`` (worktree included) can reach;
    every other kind's pages as they were. The gate fails safe: anything it
    can't place selects every paper."""
    from worksheets import change_gate

    sel = change_gate.select(change_gate.changes(base))
    if sel.everything:
        print(f"changed since {base}: every paper", file=sys.stderr)
        return todo
    print(
        f"changed since {base}: papers {' '.join(sorted(sel.papers)) or '(none)'}",
        file=sys.stderr,
    )
    return [p for p in todo if p.kind != "paper" or p.name in sel.papers]


def main(argv: list[str] | None = None) -> int:
    import argparse

    from demo.app import GUARD, MAX_SEED
    from demo.guard import ENV

    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("kind", nargs="+", choices=KINDS)
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, default=MAX_SEED)
    parser.add_argument("--only", nargs="*", default=(), help="these documents only")
    parser.add_argument(
        "--changed-since",
        metavar="BASE",
        help="only the papers a change since commit BASE can reach "
        "(worksheets.change_gate); every other kind is swept whole",
    )
    # 8: the fastest on this 12-core machine (4: 53 s, 8: 41 s, 12: 50 s for 600
    # paper pages, 2026-12-16)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--out", type=Path, help="also write every page as JSONL")
    parser.add_argument(
        "--pins",
        action="store_true",
        help="also check served pages against tests/pins/ in the same pass "
        "(what pin_outputs check does, saved for pin_outputs accept)",
    )
    args = parser.parse_args(argv)
    if GUARD.timeout is not None:
        # the guard's process would hold the stuck frame, out of the alarm's reach
        parser.error(f"unset {ENV} to sweep: pages must generate in-process")
    if not 1 <= args.first <= args.last <= MAX_SEED:
        parser.error(f"seeds run 1..{MAX_SEED}: got {args.first}..{args.last}")
    try:
        todo = pages(args.kind, args.first, args.last, args.only)
    except ValueError as e:
        parser.error(str(e))
    if args.changed_since:
        if args.only:
            parser.error("--changed-since picks the papers itself: drop --only")
        todo = changed_only(todo, args.changed_since)

    served: set = set()
    if args.pins:
        from worksheets import pin_outputs

        tree = pin_outputs.tree_state()  # before: a file edited mid-run isn't trusted
        # only served documents are pinned: a draft worksheet is swept, not pinned
        served = set(pin_outputs.docs(pin_outputs.KINDS))
    found: dict = {}  # {pin_outputs.Doc: {seed: {question: hash}}}
    out = args.out.open("w") if args.out else None
    tallies: dict[tuple[str, str], Tally] = {}
    t = time.perf_counter()
    progress = Progress(p.kind for p in todo)
    for i, r in enumerate(sweep(todo, args.workers), 1):
        progress.done(r.page.kind)
        tallies.setdefault((r.page.kind, r.page.name), Tally()).add(r)
        doc = pin_outputs.Doc(r.page.kind, r.page.name) if args.pins else None
        if doc in served and r.pins is not None:
            found.setdefault(doc, {})[r.page.seed] = r.pins
        if out:
            out.write(json.dumps({**asdict(r.page), "s": r.secs, "err": r.err}) + "\n")
        if r.err:
            print(f"FAILED {r.page.kind} {r.page.name} seed {r.page.seed}", flush=True)
        if i % 1000 == 0:
            print(progress.line(), file=sys.stderr, flush=True)
    if out:
        out.close()
    print(summary(tallies, time.perf_counter() - t))
    failed = any(t.failed for t in tallies.values())
    if not args.pins:
        return 1 if failed else 0
    if failed:  # a failed page has no hashes: its document's pins can't be checked
        print("\npins: not checked, since pages failed")
        return 1
    seeds = range(args.first, args.last + 1)
    pins = pin_outputs.gather(found)
    pin_outputs.save_check(pins, seeds, tree)
    lines, moved = pin_outputs.review(pins, pins, len(seeds))
    print(
        f"\npins: {len(pins)} documents × {len(seeds)} seeds: "
        + ("MOVED (pin_outputs accept takes these)" if moved else "nothing moved")
    )
    print("\n".join(f"  {line}" for line in lines))
    return 1 if moved else 0


if __name__ == "__main__":  # pragma: no cover — the module's own CLI
    sys.exit(main())
