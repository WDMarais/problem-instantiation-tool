"""
The parts that print as "show that" on some seeds and "determine" on the rest.

The printed result is read off the card and recomputed from what the stem prints,
never from the generator's answers. Both forms of a seed are built, so the tests can
say that only the part itself differs.
"""

import re
from dataclasses import replace

import pytest
import sympy
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from worksheets import paper as paper_module
from worksheets.paper import PAPERS, PartPick, build_paper, shows_result
from worksheets.ticks import check_slot

SEEDS = range(1, 21)
X, N = sympy.symbols("x n")
# (paper, part, its key): every part with a show-that form
PARTS = [
    ("2026_mj_p1", "2.1.2", "sum_formula"),
    ("2026_mj_p1", "2.2.2", "general"),
    ("2026_mj_p1", "8.1", "coefficients"),
    ("2026_mj_p2", "4.2", "T"),
    ("2024_nov_p1", "6.2", "g"),
    ("2024_nov_p2", "3.3", "k"),
]


def _only(pid: str, number: str):
    """The paper cut down to the one slot that holds part ``number``: quick to
    build. (Its draws are its own, not the whole paper's at that seed.)"""
    spec = PAPERS[pid]
    slots = tuple(s for s in spec.slots if number.startswith(s.number + "."))
    assert len(slots) == 1
    return replace(spec, slots=slots, paper_page_breaks=(), memo_page_breaks=())


def _build(spec, seed: int, shown: bool) -> dict:
    """A paper's slots by number, with every choosing part forced one way."""
    with pytest.MonkeyPatch.context() as m:
        m.setattr(paper_module, "shows_result", lambda *_: shown)
        return {rs.slot.number: rs for rs in build_paper(spec, seed=seed)}


def _expr(tex: str) -> sympy.Expr:
    return parse_expr(
        re.sub(r"[{}$]|\\[;, ]", "", tex).strip(),
        transformations=(
            *standard_transformations,
            convert_xor,
            implicit_multiplication_application,
        ),
    )


def _ints(text: str) -> list[int]:
    return [int(v) for v in re.findall(r"-?\d+", text)]


def _rhs(instruction: str, name: str) -> sympy.Expr:
    """The expression an instruction prints after ``name =``."""
    return _expr(re.search(re.escape(name) + r" = ([^$]+)\$", instruction)[1])


def _check_sum(stem, ask: str) -> None:
    terms = re.search(r"\$(.+?)\$", stem.instruction)[1]
    a, b, c = _ints(terms.replace("+ ", "+").replace("- ", "-").replace("(", ""))[:3]
    assert c - b == b - a
    total = _rhs(ask, "S_n")
    for k, want in enumerate((a, a + b, a + b + c), start=1):
        assert total.subs(N, k) == want


def _check_general(stem, ask: str) -> None:
    x = _rhs(ask, "x")
    terms = [
        _expr(t).subs(X, x)
        for t in stem.display_math.split(";")
        if "dots" not in t and t.strip("\\, ")
    ]
    assert len(terms) == 4
    d = [v - u for u, v in zip(terms, terms[1:], strict=False)]
    assert d[2] - d[1] == d[1] - d[0] != 0
    general = _rhs(ask, "T_n")
    assert [general.subs(N, k) for k in range(1, 5)] == terms


def _check_cubic(stem, ask: str) -> None:
    lead = re.search(r"h\(x\) = (-?\d*)x\^3", stem.instruction)[1]
    a = {"": 1, "-": -1}.get(lead) or int(lead)
    at = {
        k: int(re.search(rf"\${k}\((-?\d+);", stem.instruction)[1]) for k in ("A", "C")
    }
    p, q, r = (_rhs(ask, k) for k in "pqr")
    h = a * X**3 + p * X**2 + q * X + r
    assert h.subs(X, at["A"]) == 0
    assert h.subs(X, at["C"]) == sympy.diff(h, X).subs(X, at["C"]) == 0


def _check_t(stem, ask: str) -> None:
    left, right = re.search(r"circle \$(.+?) = (\d+)\$", stem.instruction).groups()
    y = sympy.Symbol("y")
    line = _rhs(stem.instruction, "y")
    meets = sympy.solve(_expr(left).subs(y, line) - int(right), X)
    first = min if r"x_T < x_V" in stem.instruction else max
    tx, ty = _ints(ask)
    assert len(meets) == 2
    assert tx == first(meets)
    assert ty == line.subs(X, tx)


def _check_g(stem, ask: str) -> None:
    f, g = _rhs(stem.instruction, "f(x)"), _rhs(ask, "g(x)")
    assert sympy.degree(g, X) == 1
    assert g.subs(X, 0) == f.subs(X, 0)
    (b,) = sympy.solve(g, X)
    assert f.subs(X, b) == 0


def _check_k(stem, ask: str) -> None:
    (cx, cy), (dx, dy) = (
        map(int, m) for m in re.findall(r"\((-?\d+);\s*(-?\d+)\)", stem.instruction)[:2]
    )
    bx = int(re.search(r"B\((-?\d+);k\)", stem.instruction)[1])
    k = _rhs(ask, "k")
    assert (k - cy) * (dx - cx) == (dy - cy) * (bx - cx)


CHECKS = {
    "sum_formula": _check_sum,
    "general": _check_general,
    "coefficients": _check_cubic,
    "T": _check_t,
    "g": _check_g,
    "k": _check_k,
}


@pytest.mark.parametrize(("pid", "number", "key"), PARTS)
def test_the_printed_result_follows_from_the_stem(pid, number, key):
    for seed in SEEDS:
        slots = _build(_only(pid, number), seed, True)
        ask = slots[number].instruction
        assert "how that" in ask
        CHECKS[key](slots[number.rpartition(".")[0]], ask)


@pytest.mark.parametrize(("pid", "number", "key"), PARTS)
def test_the_two_forms_keep_the_part_and_move_its_ticks(pid, number, key):
    for seed in SEEDS:
        shown, asked = (
            _build(_only(pid, number), seed, s)[number] for s in (True, False)
        )
        assert "how that" not in asked.instruction
        assert shown.slot.marks == asked.slot.marks
        assert shown.part == asked.part == key  # one skill in a student's record
        assert shown.auto_marks == 0 < asked.auto_marks
        check_slot(shown)
        check_slot(asked)


@pytest.mark.parametrize("pid", sorted({pid for pid, _, _ in PARTS}))
def test_nothing_else_in_the_paper_moves(pid):
    choosing = {number for p, number, _ in PARTS if p == pid}
    for seed in (1, 2):  # whole papers
        shown, asked = (_build(PAPERS[pid], seed, s) for s in (True, False))
        differ = {n for n in asked if repr(shown[n]) != repr(asked[n])}
        assert differ == choosing


def test_these_are_all_the_parts_that_choose():
    found = {
        (pid, pick.key)
        for pid, spec in PAPERS.items()
        for slot in spec.slots
        for pick in slot.parts or ()
        if isinstance(pick, PartPick) and pick.show is not None
    }
    assert found == {(pid, key) for pid, _, key in PARTS}


@pytest.mark.parametrize(("pid", "number", "key"), PARTS)
def test_two_seeds_in_three_show_the_result(pid, number, key):
    source = PAPERS[pid].source
    shown = sum(shows_result(source, number, s) for s in range(1, 10_000))
    assert 0.64 < shown / 9_999 < 0.69


def test_a_link_keeps_its_form():
    # the choice is part of what a printed copy's number brings back
    source = PAPERS["2026_mj_p1"].source
    picks = [shows_result(source, n, 710) for n in ("2.1.2", "2.2.2", "8.1")]
    assert picks == [True, False, True]


def test_a_show_form_the_compound_lacks_is_loud():
    spec = _only("2024_nov_p2", "3.3")
    parts = (PartPick("k", show="no_such_form"),)
    bad = replace(spec.slots[0], marks=1, parts=parts)
    with pytest.raises(ValueError, match="no_such_form"):
        build_paper(replace(spec, slots=(bad,)), seed=1)
