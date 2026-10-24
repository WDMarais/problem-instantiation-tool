"""
``worksheets.registration``: a template declares its own worksheet entry, and a
problem id can be claimed once only — listed or registered, never both.
"""

import types

import pytest

from worksheets import registration
from worksheets.registration import DuplicateRegistrationError, register, registers


@pytest.fixture
def fresh(monkeypatch):
    monkeypatch.setattr(registration, "_ENTRIES", {})


def _problem(pid):
    return types.SimpleNamespace(id=pid)


def test_the_decorator_registers_and_returns_the_template(fresh):
    @registers(_problem("p"))
    def template_p(params, detail="full"):
        return params

    entries = {}
    registration.merge_into(entries)
    assert entries["p"].template is template_p
    assert template_p({"a": 1}) == {"a": 1}


def test_a_problem_registered_twice_is_refused(fresh):
    register(_problem("p"), print)
    with pytest.raises(DuplicateRegistrationError, match="p is registered twice"):
        register(_problem("p"), print)


def test_a_listed_problem_cannot_also_be_registered(fresh):
    register(_problem("p"), print)
    with pytest.raises(DuplicateRegistrationError, match="listed and registered: p"):
        registration.merge_into({"p": object()})


def test_registered_templates_reach_problems():
    from worksheets.generate import PROBLEMS, REGISTRY, TEMPLATES
    from worksheets.templates.trigonometry import template_sinusoid_and_tan

    assert PROBLEMS["sinusoid_and_tan"].template is template_sinusoid_and_tan
    assert TEMPLATES["sinusoid_and_tan"] is template_sinusoid_and_tan
    assert REGISTRY["sinusoid_and_tan"] is PROBLEMS["sinusoid_and_tan"].problem
