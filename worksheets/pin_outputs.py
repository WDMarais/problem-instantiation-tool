"""
What every served link shows, pinned: a short hash per document, seed and question.

A seed is a link someone holds. A change that moves what a link shows should be
made on purpose, so every served paper and sheet keeps, at every seed the site
serves, a hash of its generated content, committed under ``tests/pins/``. ``check``
regenerates every link and names what moved: which document, which question, how
many seeds, a few to look at. ``--accept`` rewrites the pins once the change is
the one meant, like re-pinning the compound snapshot.

What is hashed is the content a visitor reads, not the page around it: each
question's instruction, display maths, memo steps, figures, marks and item kind
(the options of a tap item) (a paper), or
the whole sheet's data (a sheet). A CSS or page-template change moves no pin; a
reworded or re-laid-out question does. Generation is deterministic across processes
and hash seeds (checked 2026-10-28), so an unchanged generator always pins the same.

A practice worksheet is hashed as a paper is, but only when asked for (``--kind
worksheet``) while it is a draft: a draft's seeds can change freely. Serving the
worksheets means pinning them and adding their kind to ``SERVED``, which the plain
check and the suite cover.

    uv run python -m worksheets.pin_outputs check
    uv run python -m worksheets.pin_outputs check --only 2025_mj_p2 --last 200
    uv run python -m worksheets.pin_outputs check --accept
    uv run python -m worksheets.pin_outputs accept   # what the last check found

What is committed is compact (``<kind>-<name>.pins``): a hash per question for
seeds 1–50, which the suite checks, and one digest per question for each bucket of
100 seeds. The full table of every seed lives in ``var/pins-full/`` as a local
cache, used only while its compact form is exactly what is committed; a full check
that moves nothing fills it. With the cache a check names each seed that moved;
without it, a moved bucket is named by its range of seeds, and a check or accept
must take whole buckets (``--first 1 --last 9999`` always does).

``check`` saves what it found under ``var/pins-found/``, with a hash of the code it
ran on; ``accept`` writes those pins without regenerating anything, and refuses
(``StaleCheckError``) if the code has changed since. So a check that names the
moves meant is accepted in seconds, not with a second run.

About two hours for everything on its own (ten papers, 4 workers, 2026-12-15);
before a deploy, run it inside the seed sweep instead (``sweep_seeds --pins``). Not
part of the test suite (which checks a few seeds against the pins). The exit status
of ``check`` is 1 if anything moved and was not accepted.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from multiprocessing import Pool
from pathlib import Path

from worksheets.progress import Progress

ROOT = Path(__file__).resolve().parent.parent
PIN_DIR = ROOT / "tests" / "pins"
FOUND_DIR = ROOT / "var" / "pins-found"  # what the last check found (accept)
CACHE_DIR = ROOT / "var" / "pins-full"  # full tables, used while they agree
KINDS = ("paper", "sheet", "worksheet")
SERVED = ("paper", "sheet")  # checked unless --kind says; worksheets are drafts
WIDTH = 7  # hex digits per hash: a changed item slips through 1 time in 268 million


class PinFileError(ValueError):
    """A pin file is not in the format this module writes."""


class StaleCheckError(RuntimeError):
    """There is no saved check to accept, or the code has changed since it ran."""


@dataclass(frozen=True)
class Doc:
    kind: str  # paper | sheet | worksheet
    name: str

    def path_in(self, folder: Path) -> Path:
        return folder / f"{self.kind}-{self.name}.txt"


def _h(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:WIDTH]


# ── what one link shows ───────────────────────────────────────────────────────


def paper_hashes(name: str, seed: int) -> dict[str, str]:
    """{question: hash} for a served paper at *seed*; a question is a top-level
    number ("4" holds 4's stem and 4.1–4.9)."""
    from worksheets.paper import PAPERS, build_paper

    return hash_paper(build_paper(PAPERS[name], seed=seed))


def hash_paper(rendered) -> dict[str, str]:
    """{question: hash} for a paper already built (a list of RenderedSlot)."""
    from worksheets.paper import question_of

    parts: dict[str, list[str]] = {}
    for rs in rendered:
        q = question_of(rs.slot.number)
        parts.setdefault(q, []).append(
            repr(
                (
                    rs.slot.number,
                    rs.slot.marks,
                    rs.auto_marks,
                    rs.is_stem,
                    rs.instruction,
                    rs.display_math,
                    rs.memo_steps,
                    rs.graph_svg,
                    rs.memo_svg,
                )
                # an item kind (the options of a tap item), only where there is
                # one, so the hash of every other slot is as it was
                + ((rs.response,) if rs.response is not None else ())
            )
        )
    return {q: _h("\n".join(v)) for q, v in parts.items()}


def sheet_hashes(name: str, seed: int) -> dict[str, str]:
    """{"sheet": hash} for an acquisition sheet at *seed*: its whole data, whose
    dataclass repr names every field."""
    from demo.app import _make_sheet

    return hash_sheet(_make_sheet(name)(seed=seed))


def hash_sheet(data) -> dict[str, str]:
    """{"sheet": hash} for a sheet's data already built."""
    return {"sheet": _h(repr(data))}


def worksheet_hashes(name: str, seed: int) -> dict[str, str]:
    """{question: hash} for a practice worksheet at *seed*."""
    from worksheets.paper import build_paper
    from worksheets.practice_sets import worksheet

    return hash_paper(build_paper(worksheet(name), seed=seed))


HASHERS = {"paper": paper_hashes, "sheet": sheet_hashes, "worksheet": worksheet_hashes}


def _job(item: tuple[Doc, int]) -> tuple[Doc, int, dict[str, str]]:
    doc, seed = item
    return doc, seed, HASHERS[doc.kind](doc.name, seed)


# ── the pin files ─────────────────────────────────────────────────────────────

# One line per seed: the seed, then a hash per question in the header's order.
#
#   # paper 2025_mj_p2: a hash per seed and question (pin_outputs)
#   seed 1 2 3 4 5 6 7 8 9 10 11
#   1 3f0c2a1 9b1e…


@dataclass
class Pins:
    questions: tuple[str, ...]
    seeds: dict[int, tuple[str, ...]]


def read_pins(doc: Doc, folder: Path) -> Pins | None:
    """The committed pins of *doc* (or those in *folder*), or None when it has
    never been pinned."""
    path = doc.path_in(folder)
    if not path.exists():
        return None
    lines = path.read_text().splitlines()
    if (
        len(lines) < 2
        or not lines[0].startswith("#")
        or not lines[1].startswith("seed")
    ):
        raise PinFileError(f"{path}: no header")
    questions = tuple(lines[1].split()[1:])
    seeds = {}
    for n, line in enumerate(lines[2:], 3):
        seed, *hashes = line.split()
        if len(hashes) != len(questions):
            raise PinFileError(
                f"{path}:{n}: {len(hashes)} hashes, not {len(questions)}"
            )
        seeds[int(seed)] = tuple(hashes)
    return Pins(questions, seeds)


def write_pins(doc: Doc, pins: Pins, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# {doc.kind} {doc.name}: a hash per seed and question (pin_outputs)",
        "seed " + " ".join(pins.questions),
        *(f"{s} " + " ".join(pins.seeds[s]) for s in sorted(pins.seeds)),
    ]
    doc.path_in(folder).write_text("\n".join(lines) + "\n")


# ── compact pins ──────────────────────────────────────────────────────────────

# What is committed: a hash per question for seeds 1–50 (what the suite checks)
# and for any seed outside a whole bucket, and one digest per question for each
# whole bucket of 100 seeds. About 15 KB a paper instead of 0.9 MB; the full table
# can stay as a local cache.
#
#   # paper 2025_mj_p2: compact pins (pin_outputs)
#   seed 1 2 3 4 5 6 7 8 9 10 11
#   1 3f0c2a1 9b1e…           (seeds 1–50, one by one)
#   1-100 8c01d2e 51aa…       (a digest per question over seeds 1–100)

KEPT = range(1, 51)  # seeds pinned one by one, whatever the buckets hold
BUCKET = 100
LAST_SEED = 9999  # demo.app.MAX_SEED (a test holds them equal; this stays light)


def bucket(seed: int) -> range:
    """The bucket of 100 seeds *seed* falls in (the last one has 99)."""
    if not 1 <= seed <= LAST_SEED:
        raise PinFileError(f"seed {seed} is outside 1..{LAST_SEED}")
    start = (seed - 1) // BUCKET * BUCKET + 1
    return range(start, min(start + BUCKET, LAST_SEED + 1))


def digest(rows: Iterable[tuple[int, str]]) -> str:
    """One question's digest over a bucket: its (seed, hash) rows in seed order."""
    return _h("\n".join(f"{s} {h}" for s, h in rows))


@dataclass
class Compact:
    questions: tuple[str, ...]
    seeds: dict[int, tuple[str, ...]]  # seeds pinned one by one
    buckets: dict[int, tuple[str, ...]]  # a whole bucket's start -> digest per q


def compact(pins: Pins) -> Compact:
    """*pins* as committed: whole buckets as digests, the rest seed by seed."""
    buckets, whole = {}, set()
    for start in sorted({bucket(s).start for s in pins.seeds}):
        b = bucket(start)
        if all(s in pins.seeds for s in b):
            buckets[start] = tuple(
                digest((s, pins.seeds[s][i]) for s in b)
                for i in range(len(pins.questions))
            )
            whole.update(b)
    seeds = {s: h for s, h in pins.seeds.items() if s in KEPT or s not in whole}
    return Compact(pins.questions, seeds, buckets)


def compact_path(doc: Doc, folder: Path | None = None) -> Path:
    return (folder or PIN_DIR) / f"{doc.kind}-{doc.name}.pins"


def read_compact(doc: Doc, folder: Path | None = None) -> Compact | None:
    """The committed compact pins of *doc*, or None when it has never been pinned."""
    path = compact_path(doc, folder)
    if not path.exists():
        return None
    lines = path.read_text().splitlines()
    if (
        len(lines) < 2
        or not lines[0].startswith("#")
        or not lines[1].startswith("seed")
    ):
        raise PinFileError(f"{path}: no header")
    questions = tuple(lines[1].split()[1:])
    seeds, buckets = {}, {}
    for n, line in enumerate(lines[2:], 3):
        key, *hashes = line.split()
        if len(hashes) != len(questions):
            raise PinFileError(
                f"{path}:{n}: {len(hashes)} hashes, not {len(questions)}"
            )
        if "-" in key:
            first, last = map(int, key.split("-"))
            b = bucket(first)
            if (first, last) != (b.start, b[-1]):
                raise PinFileError(f"{path}:{n}: {key} is not a bucket")
            buckets[first] = tuple(hashes)
        else:
            seeds[int(key)] = tuple(hashes)
    return Compact(questions, seeds, buckets)


def write_compact(doc: Doc, c: Compact, folder: Path | None = None) -> None:
    path = compact_path(doc, folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# {doc.kind} {doc.name}: compact pins (pin_outputs)",
        "seed " + " ".join(c.questions),
        *(f"{s} " + " ".join(c.seeds[s]) for s in sorted(c.seeds)),
        *(f"{b}-{bucket(b)[-1]} " + " ".join(c.buckets[b]) for b in sorted(c.buckets)),
    ]
    path.write_text("\n".join(lines) + "\n")


# ── the saved check ───────────────────────────────────────────────────────────


def tree_state(root: Path | None = None) -> str:
    """A hash of the code as it stands: every tracked or untracked (not ignored)
    file's path and bytes, the pins themselves left out (accepting changes them)."""
    root = root or ROOT
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        check=True,
        capture_output=True,
    ).stdout
    h = hashlib.sha256()
    for rel in sorted(set(filter(None, listed.decode().split("\0")))):
        if rel.startswith("tests/pins/"):
            continue
        path = root / rel
        h.update(rel.encode() + b"\0")
        h.update(path.read_bytes() if path.is_file() else b"<missing>")
        h.update(b"\0")
    return h.hexdigest()


def save_check(
    found: dict[Doc, Pins], seeds: range, tree: str, folder: Path | None = None
) -> None:
    """Keep what a check found, and *tree*, the code it ran on (``tree_state``
    taken before generating), for ``accept``."""
    folder = folder or FOUND_DIR
    record = folder / "check.json"
    record.unlink(missing_ok=True)  # never a record over half-written pins
    for doc, pins in found.items():
        write_pins(doc, pins, folder)
    record.write_text(
        json.dumps(
            {
                "tree": tree,
                "seeds": [seeds.start, seeds.stop - 1],
                "docs": [[d.kind, d.name] for d in found],
            }
        )
    )


def load_check(folder: Path | None = None) -> tuple[dict[Doc, Pins], range]:
    """What the last check found, if the code is still what it ran on."""
    folder = folder or FOUND_DIR
    record = folder / "check.json"
    if not record.exists():
        raise StaleCheckError(f"no saved check in {folder}: run `check` first")
    saved = json.loads(record.read_text())
    if saved["tree"] != tree_state():
        raise StaleCheckError(
            "the code has changed since the last check: run `check` again"
        )
    found = {}
    for kind, name in saved["docs"]:
        doc = Doc(kind, name)
        pins = read_pins(doc, folder)
        if pins is None:
            raise StaleCheckError(f"the saved check lost {doc.path_in(folder)}")
        found[doc] = pins
    first, last = saved["seeds"]
    return found, range(first, last + 1)


# ── comparing ─────────────────────────────────────────────────────────────────


@dataclass
class Moved:
    """What moved in one document over the seeds that were checked."""

    doc: Doc
    new_doc: bool = False  # never pinned
    questions_now: tuple[str, ...] | None = None  # set when the question list changed
    by_question: dict[str, list[int]] = field(default_factory=dict)  # q -> seeds moved
    unpinned_seeds: int = 0  # seeds checked that the pins don't have
    # with compact pins and no full table: q -> starts of buckets whose digest
    # moved, and seeds checked inside a bucket checked only in part
    by_bucket: dict[str, list[int]] = field(default_factory=dict)
    unchecked_seeds: int = 0

    @property
    def any(self) -> bool:
        return bool(
            self.new_doc
            or self.questions_now is not None
            or self.unpinned_seeds
            or self.unchecked_seeds
            or any(self.by_question.values())
            or any(self.by_bucket.values())
        )


def compare(doc: Doc, old: Pins | None, now: Pins) -> Moved:
    if old is None:
        return Moved(doc, new_doc=True, by_question={})
    if old.questions != now.questions:
        return Moved(doc, questions_now=now.questions, by_question={})
    moved: dict[str, list[int]] = {q: [] for q in now.questions}
    unpinned = 0
    for seed, hashes in now.seeds.items():
        before = old.seeds.get(seed)
        if before is None:
            unpinned += 1
            continue
        for q, a, b in zip(now.questions, before, hashes):
            if a != b:
                moved[q].append(seed)
    return Moved(doc, by_question=moved, unpinned_seeds=unpinned)


def report(m: Moved, checked: int) -> list[str]:
    head = f"{m.doc.kind} {m.doc.name}"
    if m.new_doc:
        return [f"{head}: not pinned yet"]
    if m.questions_now is not None:
        return [f"{head}: the questions are now {' '.join(m.questions_now)}"]
    lines = []
    for q, seeds in m.by_question.items():
        if seeds:
            label = "" if q == "sheet" else f" Q{q}"
            some = ", ".join(map(str, sorted(seeds)[:5]))
            lines.append(
                f"{head}{label}: {len(seeds)} of {checked} seeds moved (e.g. {some})"
            )
    for q, starts in m.by_bucket.items():
        if starts:
            label = "" if q == "sheet" else f" Q{q}"
            some = ", ".join(f"{b}-{bucket(b)[-1]}" for b in starts[:3])
            lines.append(
                f"{head}{label}: moved in {len(starts)} buckets of 100 seeds "
                f"(e.g. {some}); no full table in var/pins-full to name the seeds"
            )
    if m.unpinned_seeds:
        lines.append(f"{head}: {m.unpinned_seeds} seeds checked have no pin")
    if m.unchecked_seeds:
        lines.append(
            f"{head}: {m.unchecked_seeds} seeds checked fall in buckets checked "
            "only in part, with no full table cached: check whole buckets of 100"
        )
    return lines


def cached(doc: Doc, pinned: Compact | None) -> Pins | None:
    """The full table cached for *doc*, if it is the committed pins in full (its
    compact form is what is committed); otherwise None."""
    if pinned is None:
        return None
    full = read_pins(doc, CACHE_DIR)
    return full if full is not None and compact(full) == pinned else None


def compare_compact(doc: Doc, old: Compact, now: Pins) -> Moved:
    """*now* against committed pins with no full table: seed by seed where the
    pins have seeds, digest by digest for each bucket *now* holds whole."""
    if old.questions != now.questions:
        return Moved(doc, questions_now=now.questions, by_question={})
    m = Moved(
        doc,
        by_question={q: [] for q in now.questions},
        by_bucket={q: [] for q in now.questions},
    )
    for start in sorted({bucket(s).start for s in now.seeds}):
        b = bucket(start)
        whole = all(s in now.seeds for s in b)
        if whole and start in old.buckets:
            for i, q in enumerate(now.questions):
                if digest((s, now.seeds[s][i]) for s in b) != old.buckets[start][i]:
                    m.by_bucket[q].append(start)
        for s in (s for s in b if s in now.seeds):
            if s in old.seeds:
                for q, a, h in zip(now.questions, old.seeds[s], now.seeds[s]):
                    if a != h:
                        m.by_question[q].append(s)
            elif start in old.buckets:
                if not whole:
                    m.unchecked_seeds += 1
            else:
                m.unpinned_seeds += 1
    return m


def against(doc: Doc, now: Pins, cache: bool = True) -> Moved:
    """*now* against *doc*'s committed pins: seed by seed through the full table
    when one is cached (and *cache*), else through the compact pins alone."""
    pinned = read_compact(doc)
    if pinned is None:
        return compare(doc, None, now)
    full = cached(doc, pinned) if cache else None
    if full is not None:
        return compare(doc, full, now)
    return compare_compact(doc, pinned, now)


def accepted(doc: Doc, now: Pins) -> tuple[Compact, Pins | None]:
    """The compact pins *doc* gets once *now* is accepted, and the full table
    behind them if there is one to cache."""
    pinned = read_compact(doc)
    full = cached(doc, pinned)
    if pinned is None or pinned.questions != now.questions:
        return compact(now), now
    if full is not None:
        merged = merge(full, now)
        return compact(merged), merged
    fresh = compact(now)
    for s in now.seeds:
        b = bucket(s)
        if b.start in pinned.buckets and b.start not in fresh.buckets:
            raise PinFileError(
                f"{doc.name}: seed {s} is part of bucket {b.start}-{b[-1]}, and "
                f"with no full table in {CACHE_DIR} only whole buckets can be "
                "accepted: check whole buckets of 100 seeds"
            )
    buckets = {**pinned.buckets, **fresh.buckets}
    whole = {s for b in buckets for s in bucket(b)}
    seeds = {
        s: h
        for s, h in {**pinned.seeds, **now.seeds}.items()
        if s in KEPT or s not in whole
    }
    out = Compact(now.questions, seeds, buckets)
    return out, (now if out == fresh else None)


# ── the run ───────────────────────────────────────────────────────────────────


def docs(kinds: Iterable[str], only: Iterable[str] = ()) -> list[Doc]:
    from content.generators import SHEETS
    from worksheets.paper import PAPERS
    from worksheets.practice_sets import TITLES

    known = {
        "paper": tuple(PAPERS),
        "sheet": tuple(SHEETS),
        "worksheet": tuple(TITLES),
    }
    only = set(only)
    if unknown := only - {n for k in kinds for n in known[k]}:
        raise ValueError(f"--only names no such document: {sorted(unknown)}")
    return [Doc(k, n) for k in kinds for n in known[k] if not only or n in only]


def generate(todo: list[Doc], seeds: range, workers: int) -> dict[Doc, Pins]:
    """Every (document, seed)'s hashes, gathered into one Pins per document."""
    items = [(d, s) for d in todo for s in seeds]
    found: dict[Doc, dict[int, dict[str, str]]] = {d: {} for d in todo}
    if workers <= 1:
        results = map(_job, items)
    else:
        pool = Pool(workers)
        results = pool.imap_unordered(_job, items, chunksize=8)
    progress = Progress(d.kind for d, _ in items)
    for i, (doc, seed, hashes) in enumerate(results, 1):
        found[doc][seed] = hashes
        progress.done(doc.kind)
        if i % 2000 == 0:
            print(progress.line(), file=sys.stderr, flush=True)
    if workers > 1:
        pool.close()
        pool.join()
    return gather(found)


def gather(found: dict[Doc, dict[int, dict[str, str]]]) -> dict[Doc, Pins]:
    """{document: {seed: {question: hash}}} as one Pins per document."""
    out = {}
    for doc, by_seed in found.items():
        questions = tuple(next(iter(by_seed.values())))
        for seed, h in by_seed.items():
            if tuple(h) != questions:
                # a paper's questions don't depend on the seed; if they do, the
                # one-column-per-question format can't hold it
                raise PinFileError(f"{doc.name} seed {seed}: questions {tuple(h)}")
        out[doc] = Pins(questions, {s: tuple(h.values()) for s, h in by_seed.items()})
    return out


def merge(old: Pins | None, now: Pins) -> Pins:
    """*now*'s seeds over *old*'s; *now* alone when the question list changed."""
    if old is None or old.questions != now.questions:
        return now
    return Pins(now.questions, {**old.seeds, **now.seeds})


def review(
    todo: Iterable[Doc], found: dict[Doc, Pins], checked: int, accept: bool = False
) -> tuple[list[str], bool]:
    """Each document's report against its pins, and whether anything moved; with
    *accept*, a document that moved has its pins rewritten."""
    lines, moved = [], False
    for doc in todo:
        m = against(doc, found[doc])
        lines += report(m, checked)
        moved |= m.any
        if accept and m.any:
            pins, full = accepted(doc, found[doc])
            write_compact(doc, pins)
            if full is not None:
                write_pins(doc, full, CACHE_DIR)
        elif not m.any and cached(doc, read_compact(doc)) is None:
            if compact(found[doc]) == read_compact(doc):  # a full run: cache it
                write_pins(doc, found[doc], CACHE_DIR)
    return lines, moved


def main(argv: list[str] | None = None) -> int:
    import argparse

    from demo.app import GUARD, MAX_SEED
    from demo.guard import ENV

    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("command", choices=["check", "accept"])
    parser.add_argument("--kind", nargs="*", choices=KINDS, default=list(SERVED))
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, default=MAX_SEED)
    parser.add_argument("--only", nargs="*", default=(), help="these documents only")
    # 8: the fastest on this 12-core machine (4: 53 s, 8: 41 s, 12: 50 s for 600
    # paper pages, 2026-12-16)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument(
        "--accept", action="store_true", help="rewrite the pins with what was found"
    )
    args = parser.parse_args(argv)
    if GUARD.timeout is not None:
        parser.error(f"unset {ENV}: pages must generate in-process")
    if not 1 <= args.first <= args.last <= MAX_SEED:
        parser.error(f"seeds run 1..{MAX_SEED}: got {args.first}..{args.last}")
    try:
        todo = docs(args.kind, args.only)
    except ValueError as e:
        parser.error(str(e))
    seeds = range(args.first, args.last + 1)

    t = time.perf_counter()
    if args.command == "accept":  # what the last check found: no regenerating
        args.accept = True
        found, seeds = load_check()  # StaleCheckError if the code has moved on
        if args.only:
            if missing := sorted(d.name for d in set(todo) - set(found)):
                parser.error(f"the last check did not cover {missing}")
        else:
            todo = list(found)
    else:
        tree = tree_state()  # before: a file edited mid-run must not be trusted
        found = generate(todo, seeds, args.workers)
        save_check(found, seeds, tree)
    lines, moved = review(todo, found, len(seeds), accept=args.accept)
    secs = time.perf_counter() - t
    print(
        f"{len(todo)} documents × {len(seeds)} seeds in {secs:.0f}s: "
        + ("nothing moved" if not moved else "accepted" if args.accept else "MOVED")
    )
    print("\n".join(f"  {line}" for line in lines))
    return 1 if moved and not args.accept else 0


if __name__ == "__main__":  # pragma: no cover — the module's own CLI
    sys.exit(main())
