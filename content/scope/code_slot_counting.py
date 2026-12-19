"""In-scope predicates (F1) for the problems in
``content.problems.code_slot_counting``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import string

import sympy

from content.problems.code_slot_counting import code_slot_counting
from content.scope import in_scope_of


@in_scope_of(code_slot_counting)
def code_slot_counting_in_scope(inst) -> list[str]:
    """Codes counted slot by slot (2024 Nov P1 Q12): the barred letters and barred
    starts are distinct capital letters that do not overlap (a barred start must be
    a letter that could otherwise start the code), the digit rule leaves at least
    one digit, the dropped rule is one of the three, and the stored counts and
    percentage are the counting principle's, worked here by closed form."""
    p = inst.params
    out = []
    barred, starts = set(p["barred"]), set(p["starts"])
    alphabet = set(string.ascii_uppercase)
    if not (barred <= alphabet and starts <= alphabet):
        out.append("a barred letter that is not a capital letter")
    if len(barred) != len(p["barred"]) or len(starts) != len(p["starts"]):
        out.append("a letter listed twice")
    if barred & starts:
        out.append(f"barred starts {sorted(barred & starts)} are barred anyway")
    tests = {
        "odd": lambda d: d % 2,
        "even": lambda d: not d % 2,
        "prime": lambda d: d in (2, 3, 5, 7),
        "more_than": lambda d: d > p["k"],
    }
    if p["rule"] not in tests:
        return [*out, f"unknown digit rule {p['rule']!r}"]
    if p["drop"] not in ("barred", "repeats", "start"):
        return [*out, f"unknown dropped rule {p['drop']!r}"]
    last = sum(1 for d in range(10) if tests[p["rule"]](d))
    if last == 0:
        return [*out, "no digit can end the code"]
    a = 26 - len(barred)
    old = (a - len(starts)) * 9 * (a - 1) * last
    new = {
        "barred": (26 - len(starts)) * 9 * 25 * last,
        "repeats": (a - len(starts)) * 10 * a * last,
        "start": a * 9 * (a - 1) * last,
    }[p["drop"]]
    want = {
        "n_free": 26**2 * 10**2,
        "n_restricted": old,
        "n_relaxed": new,
        "pct": sympy.Rational(100 * (new - old), old) if old else None,
    }
    if old <= 0:
        out.append("no code keeps the rules")
    for key, value in want.items():
        if p.get(key) != value:
            out.append(f"{key} stored as {p.get(key)}, expected {value}")
    return out
