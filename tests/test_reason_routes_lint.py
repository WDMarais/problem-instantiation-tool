"""
Every theorem a reason step's own memo names is one the step accepts (board item
reason-routes, step 2).

A ``value_and_reason`` step grades the reason against its routes
(``reason_routes``, ``reason_may_add``; verifier.py). Where the memo for the step's
part writes another theorem, in its working or on an "or:" line, a learner who
writes that working is marked wrong unless a route declares it: the eval smokes'
reason misses were almost all of this kind. This check reads the reasons in each
part's memo lines (the bracketed text after a statement), finds the theorems they
name against every family's wordings, and fails on any the step's routes leave out.

Our own memo text only: no exam words.
"""

from __future__ import annotations

import re

import pytest

from problem_instantiation_tool.verifier import reason_routes, reasons_named
from worksheets.grading import _steps, reason_problems
from worksheets.variants import variants

SEEDS = [1, 2, 3]

_LATEX = [
    (r"\angle", "∠"),
    (r"\triangle", "△"),
    (r"\parallel", "∥"),
    (r"\perp", "⊥"),
    (r"^\circ", "°"),
    (r"\quad", " "),
    (r"\ ", " "),
    (r"\,", " "),
]
_TEXT = re.compile(r"\\(?:text|mathrm)\{([^{}]*)\}")
_HAT = re.compile(r"\\hat\{([^{}]*)\}")
# a bracketed reason, one level of nesting allowed ("(∠s of △; (given))")
_BRACKETED = re.compile(r"\(((?:[^()]|\([^()]*\))*)\)")


def _plain(latex: str) -> str:
    # ∥ᵐ, the memo's parallelogram, is said and typed "parm"
    latex = latex.replace(r"\parallel^{\text{m}}", "parm")
    text = _TEXT.sub(r"\1", latex)
    text = _HAT.sub(r"\1", text)
    for macro, plain in _LATEX:
        text = text.replace(macro, plain)
    return text.replace("{", "").replace("}", "")


def memo_reasons(line: str) -> list[str]:
    """The bracketed reasons in one memo line, as plain text."""
    found = _BRACKETED.findall(_plain(line))
    # a reason has words or angle signs; "(3k)" is a factor
    return [m for m in found if re.search(r"[a-z]{2,}|[∠△]", m)]


def _catalogue() -> dict[str, list[str]]:
    """Every family's wordings, per theorem id."""
    out: dict[str, list[str]] = {}
    for pid in reason_problems():
        for step in _steps(pid):
            for rid, wordings in step.get("reason_set", {}).items():
                out.setdefault(rid, [])
                out[rid].extend(w for w in wordings if w not in out[rid])
    return out


CATALOGUE = _catalogue()


def test_the_catalogue_reads_each_wording_as_one_theorem():
    clashes = sorted(
        (wording, rid, named)
        for rid, wordings in CATALOGUE.items()
        for wording in wordings
        if (named := reasons_named(wording, CATALOGUE, ["whitespace"])) != {rid}
    )
    assert clashes == []


def test_memo_reasons_are_read_from_brackets():
    line = r"\hat{R} = 66^\circ\quad(\angle\text{s of }\triangle QVR)"
    assert memo_reasons(line) == ["∠s of △ QVR"]
    assert memo_reasons(r"x = 2\quad(\text{prop theorem; }AD \parallel EF)") == [
        "prop theorem; AD ∥ EF"
    ]
    assert memo_reasons(r"(3k)(3t)") == []


def _cases():
    for pid in reason_problems():
        for index, step in enumerate(_steps(pid)):
            if step.get("kind") == "value_and_reason":
                yield pytest.param(pid, index, step, id=f"{pid}[{index}]")


@pytest.mark.parametrize("pid, index, step", list(_cases()))
def test_the_memo_names_only_theorems_the_step_accepts(pid, index, step):
    unaccepted, unread = set(), set()
    for v in variants(pid, SEEDS).variants:
        part = next((p for p in v.parts if p.part == step.get("part")), None)
        memo = part.memo_steps if part else v.memo_steps
        expected = v.params[step["reason_key"]]
        accepted = set().union(*(n | m for n, m in reason_routes(step, expected)))
        written = set()
        for line in memo:
            for reason in memo_reasons(line):
                named = reasons_named(reason, CATALOGUE, step.get("normalize", []))
                written |= named
                unaccepted |= {(v.seed, rid, reason) for rid in named - accepted}
        if expected not in written:
            unread.add((v.seed, expected))
    # the check reads the memo: it must at least find the step's own theorem there
    assert unread == set(), "the memo's own reason was not read; fix memo_reasons"
    assert unaccepted == set(), (
        "the memo writes these, but no route of the step accepts them: declare them "
        "in reason_may_add or reason_routes, or say why the step leaves them out"
    )
