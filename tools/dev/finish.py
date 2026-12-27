"""
Everything after the design work on a build, in one fixed order, stopping at the
first failure: lint the changed files, record a new compound's snapshot, run its
tests, then whatever failed last time, then the full suite,
show coverage, and (with --paper) check KaTeX and write a review page of question
and memo screenshots.

    uv run python tools/dev/finish.py                              # lint .. coverage
    uv run python tools/dev/finish.py --paper 2026_mj_p2 --q 7 5   # .. + review page
    uv run python tools/dev/finish.py --quick                      # no full suite
    uv run python tools/dev/finish.py --fast                       # lattice: the diff's

The changed files (what lint and the targeted tests take) are the working tree's
changes plus the branch's committed diff since --since (default: the merge-base
with main, or with forgejo/main when that is ahead), so a check after a commit
still sees the commit. --fast runs the full suite with the scope lattice (half its
time) narrowed to the problems that diff can move, by
`worksheets.change_gate BASE --problems`; all of it when that says everything.

The full suite and the browser take a lock (heavy.lock in git's common directory,
which every worktree shares; tools/dev/heavy.sh takes the same one), so sessions on
this box queue rather than run them side by side (7.8 GB of RAM). It doesn't
commit: the message is still the author's.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
from dev_settings import (  # noqa: E402
    ALWAYS_TESTS,
    MODEL_PREFIXES,
    MODEL_TESTS,
    SKIP_IGNORED_CONTAINS,
    SKIP_IGNORED_PARTS,
    SKIP_IGNORED_PREFIXES,
    SKIP_IGNORED_SUFFIXES,
)
from heavylock import held as _heavy  # noqa: E402

REVIEW = ROOT / "var" / "review"


class StepFailedError(RuntimeError):
    """A finish step exited non-zero; its output is above."""


def _run(cmd: list[str], env: dict | None = None) -> str:
    proc = subprocess.run(
        cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={**os.environ, **(env or {})},
    )
    out = proc.stdout + proc.stderr
    if proc.returncode:
        print(out[-6000:])
        raise StepFailedError(" ".join(cmd))
    return out


def default_base() -> str:
    """The merge-base of HEAD with main, or with forgejo/main when that is ahead
    of the local main (a worktree's main is often stale)."""
    ref = "main"
    probe = subprocess.run(
        ["git", "merge-base", "--is-ancestor", "main", "forgejo/main"],
        cwd=ROOT,
        capture_output=True,
    )
    if probe.returncode == 0:
        ref = "forgejo/main"
    return _run(["git", "merge-base", "HEAD", ref]).strip()


def changed(base: str) -> list[str]:
    """Paths the branch changes: committed since ``base`` (base...HEAD) plus the
    working tree's staged, unstaged and untracked ones. Without the committed
    part, a check after a commit saw an empty diff (#17)."""
    lines = _run(["git", "status", "--porcelain", "--untracked-files=all"])
    tree = [ln[3:].split(" -> ")[-1] for ln in lines.splitlines()]
    committed = _run(["git", "diff", "--name-only", f"{base}...HEAD"]).splitlines()
    return sorted(set(tree) | set(committed))


def changed_py(base: str) -> list[str]:
    """Python files among ``changed(base)`` that still exist."""
    return [p for p in changed(base) if p.endswith(".py") and (ROOT / p).exists()]


def ignored_beside(paths: list[str]) -> list[str]:
    """Ignored, untracked files in or under a directory the change touches (the
    root only for its own files): a `git add` of them adds nothing, so a check
    that reads the working tree passes on what a commit won't carry (#9's
    deploy/errors/*.html under the repo-wide *.html rule)."""
    dirs = {str(Path(p).parent) for p in paths}
    specs = [":(glob)*" if d == "." else f"{d}/" for d in sorted(dirs)]
    if not specs:
        return []
    out = _run(
        ["git", "ls-files", "--others", "--ignored", "--exclude-standard", "-z", "--"]
        + specs
    )
    return sorted(
        f
        for f in out.split("\0")
        if f
        and not f.startswith(SKIP_IGNORED_PREFIXES)
        and not SKIP_IGNORED_PARTS & set(Path(f).parts)
        and not f.endswith(SKIP_IGNORED_SUFFIXES)
        and not any(c in f for c in SKIP_IGNORED_CONTAINS)
    )


def warn_ignored(files: list[str]) -> None:
    if not files:
        return
    bar = "!" * 72
    print(f"\n{bar}\nWARNING: gitignored files sit beside the change; a commit")
    print("won't carry them, though the checks read them from disk:")
    for f in files:
        print(f"  {f}")
    print(f"`git add -f` the ones the change needs, or ignore this.\n{bar}")


def targeted_tests(files: list[str]) -> list[str]:
    tests = set(ALWAYS_TESTS)
    if any(f.startswith(MODEL_PREFIXES) for f in files):
        tests.update(MODEL_TESTS)
    for f in files:
        path = Path(f)
        if f.startswith("tests/") and path.name.startswith("test_"):
            tests.add(f)
        elif f.startswith("content/problems/"):
            mine = ROOT / "tests" / f"test_{path.stem}.py"
            if mine.exists():
                tests.add(str(mine.relative_to(ROOT)))
    return sorted(tests)


def lint(files: list[str]) -> str:
    if not files:
        return "nothing changed"
    # fix → format → check: only the last step gates, so an E501 that format
    # wraps doesn't stop the run at the fix step.
    _run(["uv", "run", "ruff", "check", "--fix", "--exit-zero", "--quiet", *files])
    _run(["uv", "run", "ruff", "format", "--quiet", *files])
    _run(["uv", "run", "ruff", "check", *files])
    return f"{len(files)} files"


def snapshot() -> str:
    out = _run(
        ["uv", "run", "python", "tests/test_compound_characterization.py", "--add"],
        env={"PYTHONPATH": "."},
    )
    return out.strip().splitlines()[-1]


def pytest(tests: list[str] | None, env: dict | None = None) -> str:
    cmd = ["uv", "run", "pytest", "-q", *(tests or [])]
    with _heavy(shlex.join(cmd)):
        out = _run(cmd, env=env)
    return out.strip().splitlines()[-1]


def lattice_env(base: str) -> tuple[dict, str]:
    """PIT_SCOPE_ONLY for the problems the diff since ``base`` can move, and
    what it chose; no narrowing when the gate says everything."""
    got = _run(
        ["uv", "run", "python", "-m", "worksheets.change_gate", base, "--problems"]
    ).strip()
    if got == "everything":
        return {}, f"whole lattice (since {base[:8]}: everything)"
    return {"PIT_SCOPE_ONLY": got}, f"lattice for {got or 'no problem'}"


def fast_suite(base: str) -> str:
    env, chose = lattice_env(base)
    return f"{chose}; {pytest(None, env)}"


def last_failures() -> str:
    """Only what failed last time (pytest's cache, per worktree): a fix is
    checked in seconds before the full suite starts. Nothing failed: no tests."""
    cache = ROOT / ".pytest_cache" / "v" / "cache" / "lastfailed"
    recorded = json.loads(cache.read_text()) if cache.exists() else {}
    # only files that still exist: when none of the recorded failures can be
    # collected (their file was deleted), --lf runs the whole suite instead
    files = sorted(
        {f for f in (i.split("::")[0] for i in recorded) if (ROOT / f).exists()}
    )
    if not files:
        return "none recorded"  # skip pytest's ~45 s of start-up for nothing
    cmd = ["uv", "run", "pytest", "-q", "--lf", "--lfnf=none", *files]
    with _heavy(shlex.join(cmd)) as lease:
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        lease.ok = proc.returncode == 0
    out = proc.stdout + proc.stderr
    if proc.returncode == 5:  # pytest: no tests collected, so nothing failed last time
        return "none recorded"
    if proc.returncode:
        print(out[-6000:])
        raise StepFailedError("pytest --lf")
    return out.strip().splitlines()[-1]


def coverage(papers: list[str]) -> str:
    out = _run(["uv", "run", "python", "-m", "corpus.coverage", "papers"])
    keys = [p.replace("_mj_", "_may_") for p in papers]
    rows = [ln for ln in out.splitlines() if ln.split()[:1] and ln.split()[0] in keys]
    return "; ".join(" ".join(r.split()) for r in rows) or "see coverage report"


def review(paper: str, qs: list[str], seeds: list[int]) -> str:
    import devport
    import shot
    from playwright.sync_api import sync_playwright

    _run(["tools/dev/server.sh"])
    base = devport.base_url()
    for s in seeds:
        _run(["tools/dev/katex_check.sh", paper, str(s)])
    out = REVIEW / paper
    out.mkdir(parents=True, exist_ok=True)
    cells = []
    with _heavy(f"finish.py review {paper}"), sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        try:
            for q in qs:
                for s in seeds:
                    url = f"/paper/{paper}?seed={s}"
                    qpng, mpng = f"q{q}-s{s}.png", f"memo{q}-s{s}.png"
                    shot.question(page, url, f"q{q}", str(out / qpng))
                    shot.memo(page, url, q, str(out / mpng))
                    cells.append(
                        f"<h2>Q{q} · seed {s} · <a href='{base}{url}'>"
                        f"page</a></h2><div class=row><img src='{qpng}'>"
                        f"<img src='{mpng}'></div>"
                    )
        finally:
            browser.close()
    index = out / "index.html"
    index.write_text(
        f"<!doctype html><meta charset=utf-8><title>Review {paper}</title>"
        "<style>body{font:15px sans-serif;margin:16px}.row{display:flex;gap:12px;"
        "align-items:flex-start}.row img{flex:1 1 0;min-width:0;max-width:100%;"
        "border:1px solid #ccc}</style>"
        f"<h1>{paper}: Q{', Q'.join(qs)}</h1>" + "".join(cells)
    )
    return str(index)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    ap.add_argument("--paper", help="a paper id, e.g. 2026_mj_p2: adds KaTeX + review")
    ap.add_argument("--q", nargs="+", default=[], help="question numbers to review")
    ap.add_argument("--seeds", type=int, nargs="+", default=[4, 77])
    ap.add_argument("--quick", action="store_true", help="skip the full suite")
    ap.add_argument(
        "--fast",
        action="store_true",
        help="the full suite with the scope lattice narrowed to the diff's problems",
    )
    ap.add_argument(
        "--since",
        help="base commit for the changed files and --fast's lattice "
        "(default: merge-base with main, or forgejo/main when ahead)",
    )
    a = ap.parse_args()
    if a.q and not a.paper:
        ap.error("--q needs --paper")
    if a.fast and a.quick:
        ap.error("--fast and --quick: pick one")

    base = a.since or default_base()
    print(f"changed files: working tree + {base[:8]}...HEAD", flush=True)
    files = changed_py(base)
    ignored = ignored_beside(changed(base))
    steps = [
        ("lint", lambda: lint(files)),
        ("snapshot", snapshot),
        ("targeted tests", lambda: pytest(targeted_tests(files))),
        ("last failures", last_failures),
    ]
    if a.fast:
        steps.append(("suite, lattice narrowed", lambda: fast_suite(base)))
    elif not a.quick:
        # no --ff/--maxfail here: xdist's worksteal hands each worker its share
        # up front and lets it finish, so a planted failure that ran first still
        # cost a whole suite (2026-12-18); the step above is the fast check
        steps.append(("full suite", lambda: pytest(None)))
    steps.append(("coverage", lambda: coverage([a.paper] if a.paper else [])))
    if a.paper and a.q:
        steps.append(("review", lambda: review(a.paper, a.q, a.seeds)))

    # warned at the end, pass or fail: beside the result, not above the steps' output
    try:
        for name, step in steps:
            t = time.monotonic()
            print(f"{name} ...", flush=True)
            try:
                result = step()
            except StepFailedError as e:
                print(f"FAILED at {name}: {e}")
                sys.exit(1)
            print(f"  ok ({time.monotonic() - t:.0f}s): {result}", flush=True)
    finally:
        warn_ignored(ignored)
    print("done; commit when happy")


if __name__ == "__main__":
    main()
