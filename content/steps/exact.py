"""
Exact values for the step ops: a move's input as a SymPy number, kept as it is.

Not ``sympy.nsimplify``. That is for turning a float into a nearby exact form, and
on an exact input it can do damage: it turns 5307/10000 into
2**(445/792)*3**(199/396)*5**(59/88)*7**(49/88)/42.
"""

from __future__ import annotations

import sympy


class InexactValueError(TypeError):
    """A step op was handed a float where an exact value belongs."""


def exact(x) -> sympy.Expr:
    """``x`` as a SymPy expression, unchanged; a float is refused, not guessed."""
    if isinstance(x, float):
        raise InexactValueError(f"{x!r} is a float, not an exact value")
    value = sympy.sympify(x)
    if value.has(sympy.Float):
        raise InexactValueError(f"{value} holds a float, not an exact value")
    return value
