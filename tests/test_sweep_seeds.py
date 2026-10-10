"""
The seed sweep — ``worksheets.sweep_seeds``.

The sweep's promise is that no page a visitor can reach hangs or breaks, and it can
only keep that promise if a hang is *caught and named* rather than waited on: the
first full run sat on P2 seed 1414 for hours because nothing timed the page out.
So the tests here are about the probe's honesty, plus the one sweep cheap enough to
run every time — every sheet at every seed, about 10 s of CPU. The papers' sweep is
an hour, and stays a pre-deploy step (``deploy/next-deploy.md``).
"""

from __future__ import annotations

import pytest

from content.generators import SHEETS
from demo.app import MAX_SEED
from worksheets import sweep_seeds
from worksheets.sweep_seeds import Page, pages, probe


def _spins_forever(name: str, seed: int) -> str:
    while True:
        pass


def test_a_page_that_never_returns_is_stopped_and_says_where(monkeypatch):
    monkeypatch.setitem(sweep_seeds.PROBES, "sheet", _spins_forever)
    r = probe(Page("sheet", "linear_balance", 1), timeout=0.2)
    assert r.err.startswith("HANG past 0.2s")
    assert "_spins_forever" in r.err  # the traceback names the stuck function
    assert r.secs < 2


def test_a_hang_is_named_even_when_the_engine_wraps_it(monkeypatch):
    # the engine turns a generator's exception into an InstantiationError, so the
    # alarm arrives as the cause of something else (P2 seed 1414 did exactly this)
    def wrapped(name, seed):
        try:
            _spins_forever(name, seed)
        except Exception as e:
            raise RuntimeError("regression_line") from e

    monkeypatch.setitem(sweep_seeds.PROBES, "sheet", wrapped)
    r = probe(Page("sheet", "linear_balance", 1), timeout=0.2)
    assert r.err.startswith("HANG past 0.2s")
    assert "_spins_forever" in r.err


def test_a_page_that_raises_is_recorded_not_raised(monkeypatch):
    def breaks(name, seed):
        raise ZeroDivisionError("no room to predict")

    monkeypatch.setitem(sweep_seeds.PROBES, "sheet", breaks)
    r = probe(Page("sheet", "linear_balance", 7))
    assert r.err == "ZeroDivisionError: no room to predict"


def test_a_failed_page_fails_the_run(monkeypatch, capsys):
    monkeypatch.setitem(sweep_seeds.PROBES, "sheet", lambda name, seed: "broken")
    argv = ["sheet", "--only", "linear_balance", "--last", "2", "--workers", "1"]
    assert sweep_seeds.main(argv) == 1
    out = capsys.readouterr().out
    assert "2 pages" in out and "0 clean, 2 failed" in out


def test_the_pages_come_from_the_sites_own_registries():
    from worksheets.paper import PAPERS

    todo = pages(["paper", "sheet"], 1, 2)
    assert {p.name for p in todo if p.kind == "paper"} == set(PAPERS)
    assert {p.name for p in todo if p.kind == "sheet"} == set(SHEETS)
    with pytest.raises(ValueError, match="no such document"):
        pages(["sheet"], 1, 2, only=["no_such_sheet"])


@pytest.mark.parametrize("name", SHEETS)
def test_every_seed_of_every_sheet_builds(name):
    failed = [
        (r.page.seed, r.err)
        for seed in range(1, MAX_SEED + 1)
        if (r := probe(Page("sheet", name, seed))).err
    ]
    assert failed == []
