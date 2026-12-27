"""
The step models of the exponent families (run 8, stream E). Numbers only.

Each model's results are worked out again here from what the card prints, parsed
back off its display maths, by means the ops don't use: powers multiplied out at
whole-number values of the letter, and roots found by trying them. The ops are also
replayed, the answers compared with what the verifier grades, and one slip carried
through each method.
"""

from __future__ import annotations

import functools
import re

import sympy

from content.model_catalogue import MODELS
from problem_instantiation_tool.model import check, replay, same
from worksheets.generate import PROBLEMS
from worksheets.variants import _engine

_SEEDS = range(1, 201)


@functools.cache
def _drawn(pid: str) -> list[tuple]:
    """(seed, instance, model, printed maths) per seed."""
    out = []
    for seed in _SEEDS:
        inst = _engine().instantiate(pid, seed=seed)
        card = PROBLEMS[pid].template(inst.params)
        out.append((seed, inst, MODELS[pid].model(inst.params), card.display_math))
    return out


def _plain(v):
    """``v`` with its letters free of assumptions (a drawn x may be positive)."""
    v = sympy.sympify(v)
    return v.xreplace({s: sympy.Symbol(s.name) for s in v.free_symbols})


def _holds_together(pid: str) -> None:
    """The ops replay to the model's results, which are the values the generator
    stored where it stored one, and the answers are what the verifier grades."""
    for seed, inst, m, _ in _drawn(pid):
        got = replay(m, MODELS[pid].ops)
        assert got.keys() == m.results().keys()
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)
        answers = list(m.answers().items())
        assert len(answers) == len(inst.verifier.canonicals), seed
        for (name, value), canonical in zip(answers, inst.verifier.canonicals):
            stored = inst.params[name]
            if isinstance(value, frozenset):
                assert value == stored == frozenset(canonical), (seed, name)
            else:
                assert _plain(value) == _plain(stored) == _plain(canonical), seed


def _statuses(pid: str, model, typed: dict) -> dict[str, str]:
    return {v.name: v.status for v in check(model, MODELS[pid].ops, typed)}


# ── exponential_common_base: a^(x+k) + a^x = N ────────────────────────────────


def test_common_base_steps_match_the_printed_equation():
    pid = "exponential_common_base"
    _holds_together(pid)
    for seed, _, m, printed in _drawn(pid):
        got = re.fullmatch(r"(\d)\^\{x \+ (\d)\} \+ (\d)\^\{x\} = (\d+)", printed)
        a, k, b, total = map(int, got.groups())
        assert a == b, seed
        (x,) = [x for x in range(20) if a ** (x + k) + a**x == total]
        r = m.results()
        assert (r["power"], r["n"], r["x_answer"]) == (a**x, x, x), seed
        assert r["coeff"] * a**x == total, seed
        assert m.givens == {"base": a, "k": k, "total": total}, seed


def test_common_base_a_bracket_slip_is_followed_through():
    # 2^(x+2) + 2^x = N with the bracket read as 2² instead of 2² + 1: N/4
    pid = "exponential_common_base"
    m = next(m for *_, m, _ in _drawn(pid) if m.givens["k"] == 2)
    c, total = m.results()["coeff"], m.givens["total"]
    typed = {"coeff": c - 1, "power": sympy.Rational(total, c - 1)}
    got = _statuses(pid, m, typed)
    assert (got["coeff"], got["power"]) == ("wrong", "follow_through")
