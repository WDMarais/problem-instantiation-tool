"""syllabus_of: which notation a type's students write, from the papers it sits on
or else its source item. Checked against named types, not against the rule."""

import pytest

from problem_instantiation_tool.exceptions import ProblemNotFoundError
from worksheets.generate import PROBLEMS
from worksheets.maths_reader import notation_for
from worksheets.syllabus import syllabus_of


@pytest.mark.parametrize(
    "problem_id, want",
    [
        ("hyperbola_properties", "nsc"),  # on the NSC papers
        ("arith_seq_find_term", "nsc"),  # on no paper, no source: where we started
        ("fraction_tree_complete", "cambridge"),  # 0580 specimen Paper 4
        ("segment_length_perpendicular", "cambridge"),
        ("charge_current_time", "cambridge"),  # on no paper; its source is 0625
        ("evaporation_cooling_explain", "cambridge"),
    ],
)
def test_named_types(problem_id, want):
    assert syllabus_of(problem_id) == want


def test_every_type_has_one_syllabus_with_a_notation():
    # MixedSyllabusError would fail this: no type sits on papers of two syllabi
    for pid in PROBLEMS:
        notation_for(syllabus_of(pid))


def test_an_unknown_type():
    with pytest.raises(ProblemNotFoundError):
        syllabus_of("no_such_type")
