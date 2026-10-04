"""
The CAPS boundary check — ``corpus.boundary``.

Two jobs, checked separately:

- **the real file stays honest.** ``docs/corpus-boundary.yaml`` loads, every
  ``seen`` citation names a tagged sub-question, and every name a clause uses is
  one some tag uses: a typo there would turn a covered item into a false gap.
- **the matching means what the file header says.** On a small hand-made paper:
  fields in a clause AND, values in a field OR, clauses OR, an op matches as a
  reason too, and bookwork is told apart by its ask or its object.
"""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from corpus.boundary import (
    BoundaryError,
    Clause,
    Item,
    load_boundary,
    report_bookwork,
    report_items,
    report_weights,
)
from corpus.funnel import load, tag_files


def _write(tmp_path: Path, name: str, body: str) -> Path:
    path = tmp_path / name
    path.write_text(textwrap.dedent(body))
    return path


# One 150-mark P1: Q1 factorises a quadratic, Q2 proves the series sum (bookwork,
# 5 marks), Q3 is the rest of the paper and leans on a theorem as a reason.
_PAPER = """\
    - paper: 2099_nov_p1
      q: "1"
      marks: 3
      caps: algebra
      object: quadratic
      asks: solve
      methods:
        - ops: [factorise.trinomial, solve.zero_product]
          marks: [1, 2]
    - paper: 2099_nov_p1
      q: "2"
      marks: 5
      caps: sequences_series
      asks: proof_theorem
      methods:
        - ops: [series.sum_proof]
          marks: [5]
    - paper: 2099_nov_p1
      q: "3"
      marks: 142
      caps: calculus
      methods:
        - ops: [substitute.value]
          marks: [142]
          reasons: [euclid.tan_perp_radius]
"""

_BOUNDARY = """\
    weights:
      tolerance: 3
      p1: {algebra: 25, sequences_series: 25, calculus: 100}
      p2: {statistics: 150}
    bookwork:
      p1: 6
      p2: 12
      asks: [proof_theorem]
      objects: [sine_rule_derivation]
    items:
      - {id: a, scope: in, item: "quadratics", match: [{ops: [factorise.trinomial]}]}
      - {id: b, scope: in, item: "collinearity", match: [], note: "absent: never asked"}
      - {id: c, scope: in, item: "simple interest", match: []}
      - {id: d, scope: out, item: "tangents", match: [{ops: [euclid.tan_perp_radius]}]}
"""


@pytest.fixture
def records(tmp_path):
    return load([_write(tmp_path, "2099_nov_p1.yaml", _PAPER)])


@pytest.fixture
def boundary(tmp_path):
    return load_boundary(_write(tmp_path, "boundary.yaml", _BOUNDARY))


def _record(records, q):
    return next(r for r in records if r.q == q)


def test_the_real_boundary_names_only_real_tags():
    out = report_items(load_boundary(), load(tag_files()))
    assert "named by a tag" in out
    assert "no tag uses" not in out  # a misspelt name would hide as a gap


def test_fields_and_values_and_clauses(records):
    q1 = _record(records, "1")
    assert Clause(
        ops=frozenset({"factorise.trinomial"}), caps=frozenset({"algebra"})
    ).holds(q1)
    # fields AND: right op, wrong topic
    assert not Clause(
        ops=frozenset({"factorise.trinomial"}), caps=frozenset({"calculus"})
    ).holds(q1)
    # values OR within a field
    assert Clause(objects=frozenset({"hyperbola", "quadratic"})).holds(q1)
    # clauses OR
    item = Item(
        "x",
        "in",
        "x",
        (Clause(caps=frozenset({"calculus"})), Clause(asks=frozenset({"solve"}))),
    )
    assert [r.q for r in item.matches(records)] == ["1", "3"]


def test_an_op_clause_matches_a_reason(records):
    clause = Clause(ops=frozenset({"euclid.tan_perp_radius"}))
    assert [r.q for r in records if clause.holds(r)] == ["3"]


def test_seen_adds_a_record_and_a_bad_citation_raises(records):
    item = Item("x", "in", "x", (), seen=("2099_nov_p1 2",))
    assert [r.q for r in item.matches(records)] == ["2"]
    typo = Item("x", "in", "x", (), seen=("2099_nov_p1 9",))
    with pytest.raises(
        BoundaryError, match=r"seen names no record: \['2099_nov_p1 9'\]"
    ):
        typo.matches(records)


def test_items_report_gaps_breaches_and_verdicts(boundary, records):
    out = report_items(boundary, records)
    assert out.splitlines()[0] == (
        "3 examinable items: 1 named by some tag, 2 gaps. "
        "1 excluded items, 1 named by a tag."
    )
    assert "  absent (1)\n    b  collinearity (never asked)" in out
    assert "  unreviewed (1)\n    c  simple interest" in out
    assert "d  tangents: 2099_nov_p1 3" in out


def test_bookwork_by_ask_or_object(boundary, records):
    assert [r.q for r in records if boundary.is_bookwork(r)] == ["2"]
    row = report_bookwork(boundary, records).splitlines()[2].split()
    assert row == ["2099_nov_p1", "5", "6", "2(5)"]


def test_weights_count_papers_outside_the_band(boundary, records):
    rows = {
        line.split()[1]: line.split()
        for line in report_weights(boundary, records).splitlines()[2:]
    }
    assert rows["algebra"][2:] == ["25", "3.0", "3", "3", "1/1"]
    assert "statistics" not in rows  # no P2 papers, so no P2 rows


def test_a_topic_the_guideline_lacks_raises(tmp_path, boundary):
    stray = _PAPER.replace("caps: calculus", "caps: astrology")
    records = load([_write(tmp_path, "2099_nov_p1.yaml", stray)])
    with pytest.raises(
        BoundaryError,
        match=r"p1 papers use topics the guideline lacks: \['astrology'\]",
    ):
        report_weights(boundary, records)


def test_a_broken_boundary_lists_every_problem(tmp_path):
    broken = (
        _BOUNDARY.replace("scope: out", "scope: maybe")
        .replace("{id: c, scope: in, ", "{id: c, scope: in, colour: red, ")
        .replace("[{ops: [factorise.trinomial]}]", "[{opps: [factorise.trinomial]}]")
    )
    with pytest.raises(BoundaryError) as err:
        load_boundary(_write(tmp_path, "boundary.yaml", broken))
    message = str(err.value)
    assert "scope must be in or out, not 'maybe'" in message
    assert "unknown keys ['colour']" in message
    assert "a clause needs some of" in message
