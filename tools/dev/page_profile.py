"""
Where a paper page's time goes, as the seed sweep spends it: generation
(`_build_paper`), the KaTeX render (the Deno server's calls), the rest of the
route's HTML (`paper_page` less KaTeX) and the pin hash. One process, no pool,
so the phases add up to the page.

Also counts the TeX strings sent to KaTeX: how many are repeats of a string
already rendered in this run, i.e. what a render cache by TeX string would save.

    tools/dev/heavy.sh uv run python tools/dev/page_profile.py --seeds 1 30
    tools/dev/heavy.sh uv run python tools/dev/page_profile.py --only 2025_nov_p1
    tools/dev/heavy.sh uv run python tools/dev/page_profile.py --only 2025_nov_p1 \\
        --cprofile var/profile/nov_p1.prof

With ``--cprofile FILE`` it also runs cProfile over generation alone and writes its
stats to FILE (read it with ``python -m pstats``); it prints the functions with the
most time of their own and the most time beneath them. cProfile slows SymPy-heavy
code down, so the phase timings of such a run are inflated.

It counts as a heavy run when it takes more than a minute (every paper at 30
seeds is ~3–5 min).
"""

from __future__ import annotations

import argparse
import cProfile
import pstats
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

PHASES = ("generate", "katex", "route", "hash")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    ap.add_argument("--only", nargs="+", help="paper ids (default: every served one)")
    ap.add_argument("--seeds", type=int, nargs=2, default=[1, 30], metavar=("A", "B"))
    ap.add_argument("--cprofile", type=Path, metavar="FILE", help="profile generation")
    ap.add_argument("--top", type=int, default=30, help="rows of each cProfile list")
    a = ap.parse_args()

    from content.renderers import katex_static
    from demo.app import _build_paper, _paper_spec, paper_page
    from worksheets.paper import PAPERS
    from worksheets.pin_outputs import hash_paper

    katex_secs = [0.0]
    seen: Counter[str] = Counter()
    per_paper_tex: dict[str, Counter[str]] = defaultdict(Counter)
    current = [""]
    real_render = katex_static._SERVER.render

    def timed_render(jobs):
        t = time.perf_counter()
        try:
            return real_render(jobs)
        finally:
            katex_secs[0] += time.perf_counter() - t
            for j in jobs:
                key = f"{j['display']}:{j['tex']}"
                seen[key] += 1
                per_paper_tex[current[0]][key] += 1

    katex_static._SERVER.render = timed_render
    katex_static.prerender_body("$x$")  # start Deno outside the timings

    papers = a.only or list(PAPERS)
    seeds = range(a.seeds[0], a.seeds[1] + 1)
    totals = {p: dict.fromkeys(PHASES, 0.0) for p in papers}
    worst = dict.fromkeys(papers, 0.0)
    prof = cProfile.Profile() if a.cprofile else None
    for pid in papers:
        current[0] = pid
        spec = _paper_spec(pid)
        for seed in seeds:
            t0 = time.perf_counter()
            if prof:
                prof.enable()
            rendered = _build_paper(pid, spec, seed)
            if prof:
                prof.disable()
            t1 = time.perf_counter()
            k0 = katex_secs[0]
            paper_page(pid, spec, seed, rendered)
            t2 = time.perf_counter()
            hash_paper(rendered)
            t3 = time.perf_counter()
            k = katex_secs[0] - k0
            row = totals[pid]
            row["generate"] += t1 - t0
            row["katex"] += k
            row["route"] += t2 - t1 - k
            row["hash"] += t3 - t2
            worst[pid] = max(worst[pid], t3 - t0)
        print(_line(pid, totals[pid], len(seeds), worst[pid]), flush=True)

    grand = {ph: sum(t[ph] for t in totals.values()) for ph in PHASES}
    n = len(seeds) * len(papers)
    print(_line("ALL", grand, n, max(worst.values())))
    whole = sum(grand.values())
    print("share: " + "  ".join(f"{ph} {grand[ph] / whole:.0%}" for ph in PHASES))
    sent = sum(seen.values())
    print(
        f"TeX strings sent: {sent}, distinct {len(seen)}; repeats across the run "
        f"{1 - len(seen) / sent:.0%} (a per-process cache's best case)"
    )
    for pid, c in per_paper_tex.items():
        s = sum(c.values())
        print(f"  {pid:16} sent {s:6} distinct {len(c):6} repeats {1 - len(c) / s:.0%}")
    if prof:
        a.cprofile.parent.mkdir(parents=True, exist_ok=True)
        prof.dump_stats(a.cprofile)
        stats = pstats.Stats(str(a.cprofile)).strip_dirs()
        for order in ("tottime", "cumulative"):
            print(f"\n── generation, by {order} ──")
            stats.sort_stats(order).print_stats(a.top)


def _line(name: str, row: dict[str, float], n: int, worst: float) -> str:
    per = sum(row.values()) / n
    cells = "  ".join(f"{ph} {row[ph] / n:.3f}" for ph in PHASES)
    return f"{name:16} {per:.3f} s/page  ({cells})  worst {worst:.2f}"


if __name__ == "__main__":
    main()
