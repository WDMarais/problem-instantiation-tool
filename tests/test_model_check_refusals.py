"""check() when an op refuses a student's earlier value: no follow-through, no crash,
and a log line naming the op, so a real bug in an op still shows."""

import decimal
import logging

import pytest
import sympy

from problem_instantiation_tool.model import (
    Ask,
    ModelLookupError,
    Move,
    OpError,
    ProblemModel,
    check,
)

TABLE = {1: 10, 2: 20}


def _model(op: str) -> ProblemModel:
    return ProblemModel(
        "toy",
        {"k": 1},
        (
            Ask(
                "a",
                (
                    Move("double", {"k": "k"}, {"n": 2}),
                    Move(op, {"n": "n"}, {"m": 20}),
                ),
                ("n", "m"),
            ),
        ),
    )


def _raises(exc):
    def op(n):
        raise exc

    return op


REFUSALS = {
    "KeyError": lambda n: (TABLE[n],),  # a value off the table
    "AttributeError": lambda n: (n.p * 10,),  # reads a Rational's numerator
    "NotImplementedError": _raises(NotImplementedError("no solver for this")),
    "InvalidOperation": lambda n: (int(decimal.Decimal(str(n)) * 10),),
    # the other root: none left when the student's value is the one it removes
    "StopIteration": lambda n: (next(iter({2, 10} - {n, 2})),),
}


@pytest.mark.parametrize("name", sorted(REFUSALS))
def test_an_op_refusing_a_wrong_value_gives_no_follow_through(name, caplog):
    ops = {"double": lambda k: (2 * k,), name: REFUSALS[name]}
    wrong = {
        "AttributeError": sympy.sqrt(2),
        "InvalidOperation": sympy.Symbol("x"),
        "StopIteration": sympy.Integer(10),
    }.get(name, sympy.Rational(7, 3))
    with caplog.at_level(logging.WARNING, logger="problem_instantiation_tool.model"):
        verdicts = check(_model(name), ops, {"n": wrong, "m": 99})
    status = {v.name: (v.status, v.followed) for v in verdicts}
    assert status == {"n": ("wrong", 2), "m": ("wrong", None)}
    assert f"op {name} refused a student's value" in caplog.text


@pytest.mark.parametrize("name", sorted(REFUSALS))
def test_the_same_op_follows_through_from_a_value_it_can_take(name):
    """The refusing ops are honest ops: from a wrong value they can take (n = 1
    where the model has 2), they give follow-through as any op does."""
    ops = {"double": lambda k: (2 * k,), name: REFUSALS[name]}
    if name == "NotImplementedError":
        pytest.skip("this op refuses every value")
    verdicts = check(_model(name), ops, {"n": sympy.Integer(1), "m": 10})
    assert [(v.name, v.status) for v in verdicts] == [
        ("n", "wrong"),
        ("m", "follow_through"),
    ]


def test_a_model_naming_a_value_it_lacks_is_still_loud():
    """Only the op call is guarded: a move reading a name nothing defines is a bug
    in the model, raised, not a missed follow-through."""
    model = ProblemModel(
        "toy",
        {},
        (Ask("a", (Move("double", {"k": "k"}, {"n": 2}),), ("n",)),),
    )
    with pytest.raises(ModelLookupError):
        check(model, {"double": lambda k: (2 * k,)}, {"n": 2})


def test_an_op_giving_the_wrong_number_of_values_is_still_loud():
    model = _model("pair")
    ops = {"double": lambda k: (2 * k,), "pair": lambda n: (n, n)}
    with pytest.raises(OpError):
        check(model, ops, {"n": 2, "m": 20})
