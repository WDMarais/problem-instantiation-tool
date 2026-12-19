"""
Output pins — ``worksheets.pin_outputs``.

The comparison is tested on hand-made pins; the committed pins are checked against
what the code generates now, at a few seeds of every served document, so a change
that moves a served link fails the suite until it is accepted on purpose.
"""

from __future__ import annotations

import pytest

from worksheets import pin_outputs as po
from worksheets.pin_outputs import Doc, PinFileError, Pins, compare, merge, report

_DOC = Doc("paper", "p")


def _pins(**seeds):
    return Pins(("1", "2"), {int(k[1:]): tuple(v) for k, v in seeds.items()})


def test_nothing_moved():
    old = _pins(s1=["aaa", "bbb"], s2=["ccc", "ddd"])
    m = compare(_DOC, old, old)
    assert not m.any and report(m, 2) == []


def test_a_moved_question_names_its_seeds():
    old = _pins(s1=["aaa", "bbb"], s2=["ccc", "ddd"], s3=["eee", "fff"])
    now = _pins(s1=["aaa", "bbb"], s2=["ccc", "XXX"], s3=["eee", "YYY"])
    m = compare(_DOC, old, now)
    assert m.any and m.by_question == {"1": [], "2": [2, 3]}
    assert report(m, 3) == ["paper p Q2: 2 of 3 seeds moved (e.g. 2, 3)"]


def test_a_changed_question_list_is_reported_whole():
    old = _pins(s1=["aaa", "bbb"])
    now = Pins(("1", "2", "3"), {1: ("aaa", "bbb", "ccc")})
    m = compare(_DOC, old, now)
    assert m.any and report(m, 1) == ["paper p: the questions are now 1 2 3"]


def test_an_unpinned_document_or_seed_counts_as_moved():
    now = _pins(s1=["aaa", "bbb"], s2=["ccc", "ddd"])
    assert compare(_DOC, None, now).any
    m = compare(_DOC, _pins(s1=["aaa", "bbb"]), now)
    assert m.any and m.unpinned_seeds == 1


def test_merge_keeps_seeds_not_rechecked():
    old = _pins(s1=["aaa", "bbb"], s2=["ccc", "ddd"])
    assert merge(old, _pins(s2=["ccc", "XXX"])).seeds == {
        1: ("aaa", "bbb"),
        2: ("ccc", "XXX"),
    }


def test_pins_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(po, "PIN_DIR", tmp_path)
    pins = _pins(s2=["ccc", "ddd"], s1=["aaa", "bbb"])
    po.write_pins(_DOC, pins)
    assert po.read_pins(_DOC) == pins
    assert po.read_pins(Doc("paper", "never")) is None


def test_a_short_line_is_a_loud_error(tmp_path, monkeypatch):
    monkeypatch.setattr(po, "PIN_DIR", tmp_path)
    (tmp_path / "paper-p.txt").write_text("# p\nseed 1 2\n1 aaa\n")
    with pytest.raises(PinFileError, match="1 hashes, not 2"):
        po.read_pins(_DOC)


# ── a saved check, accepted without a second run ────────────────────────────


def test_a_saved_check_loads_back_while_the_code_is_unchanged(tmp_path, monkeypatch):
    monkeypatch.setattr(po, "tree_state", lambda root=None: "same")
    found = {_DOC: _pins(s1=["aaa", "bbb"], s2=["ccc", "ddd"])}
    po.save_check(found, range(1, 3), "same", tmp_path)
    assert po.load_check(tmp_path) == (found, range(1, 3))


def test_a_saved_check_is_refused_once_the_code_changes(tmp_path, monkeypatch):
    monkeypatch.setattr(po, "tree_state", lambda root=None: "before")
    po.save_check({_DOC: _pins(s1=["aaa", "bbb"])}, range(1, 2), "before", tmp_path)
    monkeypatch.setattr(po, "tree_state", lambda root=None: "after")
    with pytest.raises(po.StaleCheckError, match="changed since"):
        po.load_check(tmp_path)


def test_no_saved_check_is_a_loud_error(tmp_path):
    with pytest.raises(po.StaleCheckError, match="run `check` first"):
        po.load_check(tmp_path)


def test_the_tree_state_leaves_out_the_pins_and_sees_any_other_change(tmp_path):
    import subprocess

    def git(*a):
        subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    (tmp_path / "tests" / "pins").mkdir(parents=True)
    (tmp_path / "code.py").write_text("x = 1\n")
    (tmp_path / "tests" / "pins" / "paper-p.txt").write_text("old\n")
    git("add", ".")
    before = po.tree_state(tmp_path)
    (tmp_path / "tests" / "pins" / "paper-p.txt").write_text("accepted\n")
    assert po.tree_state(tmp_path) == before
    (tmp_path / "new.py").write_text("")  # untracked code counts too
    assert po.tree_state(tmp_path) != before


def test_check_then_accept_writes_what_the_check_found(tmp_path, monkeypatch):
    monkeypatch.setattr(po, "PIN_DIR", tmp_path / "pins")
    monkeypatch.setattr(po, "FOUND_DIR", tmp_path / "found")
    sheet = po.docs(["sheet"])[0]
    run = ["--kind", "sheet", "--only", sheet.name, "--last", "2", "--workers", "1"]
    assert po.main(["check", *run]) == 1  # never pinned: moved
    assert po.read_pins(sheet) is None  # a check writes nothing
    assert po.main(["accept"]) == 0
    assert po.read_pins(sheet) == po.read_pins(sheet, tmp_path / "found")
    assert po.main(["check", *run]) == 0  # nothing moved now


# ── the committed pins, at a few seeds ───────────────────────────────────────


@pytest.mark.parametrize("doc", po.docs(po.KINDS), ids=lambda d: d.name)
def test_served_links_match_their_pins(doc):
    pins = po.read_pins(doc)
    assert pins is not None, f"{doc.name} is served but not pinned: run pin_outputs"
    now = po.generate([doc], range(1, 4), workers=1)[doc]
    m = compare(doc, pins, now)
    assert not m.any, (
        "served links moved; if that is meant, run "
        "`pin_outputs check` (heavy.sh) and then `pin_outputs accept`: "
        + "; ".join(report(m, 3))
    )


# ── compact pins ──────────────────────────────────────────────────────────────


def test_the_last_seed_is_the_sites():
    from demo.app import MAX_SEED

    assert po.LAST_SEED == MAX_SEED


def test_buckets_are_100_seeds_and_the_last_is_99():
    assert po.bucket(1) == range(1, 101) and po.bucket(100) == range(1, 101)
    assert po.bucket(101) == range(101, 201)
    assert po.bucket(9999) == range(9901, 10000)
    with pytest.raises(PinFileError):
        po.bucket(10000)


def _full(seeds, moved=()):
    return Pins(
        ("1", "2"),
        {s: (f"a{s}", "XXX" if s in moved else f"b{s}") for s in seeds},
    )


def test_compact_keeps_seeds_1_to_50_and_digests_whole_buckets():
    c = po.compact(_full(range(1, 251)))
    assert sorted(c.seeds) == list(range(1, 51)) + list(range(201, 251))
    assert sorted(c.buckets) == [1, 101]  # 201–300 isn't whole: kept seed by seed


def test_a_moved_seed_moves_its_buckets_digest_for_its_question_only():
    before = po.compact(_full(range(1, 201)))
    after = po.compact(_full(range(1, 201), moved={150}))
    assert before.buckets[1] == after.buckets[1]
    assert before.buckets[101][0] == after.buckets[101][0]
    assert before.buckets[101][1] != after.buckets[101][1]


def test_compact_pins_round_trip(tmp_path):
    c = po.compact(_full(range(1, 251)))
    po.write_compact(_DOC, c, tmp_path)
    assert po.read_compact(_DOC, tmp_path) == c
    assert po.read_compact(Doc("paper", "never"), tmp_path) is None


def test_a_row_that_is_not_a_bucket_is_a_loud_error(tmp_path):
    (tmp_path / "paper-p.pins").write_text("# p\nseed 1 2\n1-50 aaa bbb\n")
    with pytest.raises(PinFileError, match="not a bucket"):
        po.read_compact(_DOC, tmp_path)


@pytest.mark.parametrize("doc", po.docs(po.KINDS), ids=lambda d: d.name)
def test_the_compact_pins_say_what_the_full_pins_say(doc):
    """Moving to compact pins changes nothing: each committed compact file is the
    compact form of the full table beside it."""
    assert po.read_compact(doc) == po.compact(po.read_pins(doc))
