"""
The corpus funnel — ``corpus.funnel``.

Two jobs, checked separately:

- **the tags stay well-formed.** Every file in ``docs/corpus-tags/`` loads, and a
  broken record fails loudly with every problem listed, so a rename or a split over
  many papers can't quietly leave a method whose ticks no longer sum.
- **the measures mean what the docstring says.** On a small hand-made paper whose
  numbers can be worked out by eye: occurrences, pay and reach are three different
  counts, and a move that earns nothing still counts as needed.
"""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from corpus.funnel import (
    TagError,
    alternative_only,
    load,
    op_stats,
    report_reach,
    tag_files,
)


def _paper(tmp_path: Path, name: str, body: str) -> Path:
    path = tmp_path / f"{name}.yaml"
    path.write_text(textwrap.dedent(body))
    return path


# One 150-mark paper: Q1 needs the factorising (unpaid) and the zero-product step
# (paid twice, a root each); Q2 is the rest of the paper, one op.
_GOOD = """\
    - paper: 2099_nov_p1
      q: "1.1"
      marks: 3
      caps: algebra
      methods:
        - ops: [rearrange.expand, factorise.trinomial, solve.zero_product]
          marks: [1, 0, 2]
        - ops: [solve.quadratic_formula, select.reject]
          marks: [2, 1]
    - paper: 2099_nov_p1
      q: "2"
      marks: 147
      caps: algebra
      uses: ["1.1"]
      methods:
        - ops: [substitute.value, substitute.value]
          marks: [100, 47]
          reasons: [euclid.tan_perp_radius]
"""


def test_the_real_tags_load():
    records = load(tag_files())
    papers = {r.paper for r in records}
    assert papers >= {"2022_nov_p1", "2022_nov_p2", "2023_nov_p1", "2023_nov_p2"}
    for paper in papers:
        assert sum(r.marks for r in records if r.paper == paper) == 150


def test_occurrences_pay_and_reach_are_different_counts(tmp_path):
    records = load([_paper(tmp_path, "2099_nov_p1", _GOOD)])
    stats = op_stats(records)
    factorise = stats["factorise.trinomial"]
    assert (factorise.paid, factorise.reach) == (0, 3)  # needed, never paid
    zero = stats["solve.zero_product"]
    assert (zero.occurrences, zero.paid) == (1, 2)  # one move, two ticks
    sub = stats["substitute.value"]
    assert (sub.occurrences, sub.subquestions, sub.reach) == (2, 1, 147)


def test_alternative_methods_are_counted_apart(tmp_path):
    records = load([_paper(tmp_path, "2099_nov_p1", _GOOD)])
    assert alternative_only(records) == ["select.reject", "solve.quadratic_formula"]
    assert "solve.quadratic_formula" not in op_stats(records)


def test_reach_by_prefix(tmp_path):
    records = load([_paper(tmp_path, "2099_nov_p1", _GOOD)])
    out = report_reach(records, ["factorise.", "solve.zero"])
    # "solve.zero" is an op name, not a family prefix: it matches nothing here.
    p1 = next(line for line in out.splitlines() if line.startswith("P1"))
    assert p1.split() == ["P1", "150", "3", "2%", "0", "0%"]


def test_a_broken_file_lists_every_problem(tmp_path):
    broken = (
        _GOOD.replace("marks: [1, 0, 2]", "marks: [1, 0]")
        .replace("solve.quadratic_formula", "quadratic_formula")
        .replace('uses: ["1.1"]', 'uses: ["1.2"]')
    )
    with pytest.raises(TagError) as err:
        load([_paper(tmp_path, "2099_nov_p1", broken)])
    message = str(err.value)
    assert "3 ops but 2 marks" in message
    assert "marks sum to 1, not 3" in message
    assert "'quadratic_formula' is not a dotted op name" in message
    assert "uses '1.2', which is not tagged" in message


def test_broken_yaml_is_a_tag_error(tmp_path):
    with pytest.raises(TagError, match="2099_nov_p1.yaml: not valid YAML"):
        load([_paper(tmp_path, "2099_nov_p1", "- q: 1\n  notes: a: b\n")])


def test_a_paper_must_total_150(tmp_path):
    short = _GOOD.replace("marks: 147", "marks: 146").replace("[100, 47]", "[100, 46]")
    with pytest.raises(TagError, match="marks total 149, not 150"):
        load([_paper(tmp_path, "2099_nov_p1", short)])


def test_a_record_names_its_own_paper(tmp_path):
    with pytest.raises(TagError, match="paper '2099_nov_p1' in file 2099_nov_p2.yaml"):
        load([_paper(tmp_path, "2099_nov_p2", _GOOD)])
