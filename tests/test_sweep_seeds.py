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
    monkeypatch.setitem(sweep_seeds.PROBES, "sheet", lambda name, seed: ("broken", {}))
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


# ── --pins: the pin check in the same pass ───────────────────────────────────


def test_a_swept_paper_pins_the_same_as_the_pin_check():
    """The sweep builds a paper once and hashes what it rendered; that must be the
    hash pin_outputs gets building it on its own."""
    from worksheets import pin_outputs as po

    r = probe(Page("paper", "2025_mj_p1", 5))
    assert r.err == ""
    assert r.pins == po.paper_hashes("2025_mj_p1", 5)


def test_a_swept_worksheet_pins_the_same_as_the_pin_check(monkeypatch):
    """Without the drafts too, as the sweep runs before the site serves them."""
    import demo.app as app_module
    from worksheets import pin_outputs as po

    monkeypatch.setattr(app_module, "DRAFTS", False)
    r = probe(Page("worksheet", "sequences_sigma", 5))
    assert r.err == ""
    assert r.pins == po.worksheet_hashes("sequences_sigma", 5)


def test_every_kind_can_be_listed_probed_and_timed_out():
    for kind in sweep_seeds.KINDS:
        assert sweep_seeds.names(kind) is not None
        assert kind in sweep_seeds.PROBES and kind in sweep_seeds.TIMEOUT_S


def test_the_sweep_checks_pins_and_its_check_can_be_accepted(tmp_path, monkeypatch):
    from worksheets import pin_outputs as po

    monkeypatch.setattr(po, "PIN_DIR", tmp_path / "pins")
    monkeypatch.setattr(po, "FOUND_DIR", tmp_path / "found")
    monkeypatch.setattr(po, "CACHE_DIR", tmp_path / "full")
    sheet = po.docs(["sheet"])[0]
    run = ["sheet", "--only", sheet.name, "--last", "2", "--workers", "1", "--pins"]
    assert sweep_seeds.main(run) == 1  # never pinned: moved
    assert po.read_compact(sheet) is None  # the sweep writes no pins
    assert po.main(["accept"]) == 0
    now = po.generate([sheet], range(1, 3), workers=1)[sheet]
    assert po.read_compact(sheet) == po.compact(now)
    assert sweep_seeds.main(run) == 0  # nothing moved now


def test_a_draft_worksheet_is_swept_but_not_pinned(tmp_path, monkeypatch, capsys):
    """A draft's seeds can change freely, so the sweep checks it builds and no more."""
    from worksheets import pin_outputs as po
    from worksheets import practice_sets

    draft, *live = practice_sets.LIVE  # one taken back to a draft
    monkeypatch.setattr(practice_sets, "LIVE", tuple(live))
    monkeypatch.setattr(po, "PIN_DIR", tmp_path / "pins")
    monkeypatch.setattr(po, "FOUND_DIR", tmp_path / "found")
    monkeypatch.setattr(po, "CACHE_DIR", tmp_path / "full")
    run = ["worksheet", "--only", draft, "--last", "1", "--workers", "1", "--pins"]
    assert sweep_seeds.main(run) == 0
    assert "pins: 0 documents" in capsys.readouterr().out


def test_failed_pages_leave_the_pins_unchecked(tmp_path, monkeypatch, capsys):
    from worksheets import pin_outputs as po

    monkeypatch.setattr(po, "FOUND_DIR", tmp_path / "found")
    monkeypatch.setitem(sweep_seeds.PROBES, "sheet", lambda name, seed: ("broken", {}))
    run = ["sheet", "--only", "linear_balance", "--last", "2", "--workers", "1"]
    assert sweep_seeds.main([*run, "--pins"]) == 1
    assert "pins: not checked" in capsys.readouterr().out
    assert not (tmp_path / "found").exists()  # nothing for accept to take


def _gate(monkeypatch, everything: bool, papers: set[str]):
    from worksheets import change_gate

    sel = change_gate.Selection(everything=everything, papers=papers, why={})
    monkeypatch.setattr(change_gate, "changes", lambda base: [])
    monkeypatch.setattr(change_gate, "select", lambda cs: sel)


def test_changed_since_sweeps_the_gates_papers_and_every_sheet(monkeypatch):
    _gate(monkeypatch, False, {"2025_nov_p1"})
    todo = pages(["paper", "sheet", "worksheet"], 1, 1)
    kept = sweep_seeds.changed_only(todo, "HEAD")
    assert {p.name for p in kept if p.kind == "paper"} == {"2025_nov_p1"}
    assert [p for p in kept if p.kind != "paper"] == [
        p for p in todo if p.kind != "paper"
    ]


def test_changed_since_sweeps_every_paper_when_the_gate_cannot_place_a_change(
    monkeypatch,
):
    _gate(monkeypatch, True, set())
    todo = pages(["paper", "sheet"], 1, 1)
    assert sweep_seeds.changed_only(todo, "HEAD") == todo
