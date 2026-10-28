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


# ── the committed pins, at a few seeds ───────────────────────────────────────


@pytest.mark.parametrize("doc", po.docs(po.KINDS), ids=lambda d: d.name)
def test_served_links_match_their_pins(doc):
    pins = po.read_pins(doc)
    assert pins is not None, f"{doc.name} is served but not pinned: run pin_outputs"
    now = po.generate([doc], range(1, 4), workers=1)[doc]
    m = compare(doc, pins, now)
    assert not m.any, (
        "served links moved; if that is meant, run "
        "`uv run python -m worksheets.pin_outputs check --accept`: "
        + "; ".join(report(m, 3))
    )
