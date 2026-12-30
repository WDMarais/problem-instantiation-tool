"""The report's plain names for questions (placement/question_names.py): one for every
question of a served paper, short, and never two questions of one name."""

import re

from placement.question_names import QUESTION_NAMES
from placement.skill_names import names
from worksheets.generate import PROBLEMS
from worksheets.paper import DRAFT_PAPERS, PAPERS


def _asked(papers):
    return {
        s.problem_id for spec in papers.values() for s in spec.slots if s.problem_id
    }


def test_every_question_of_a_served_paper_has_a_name():
    assert sorted(_asked(PAPERS) - set(QUESTION_NAMES)) == []


def test_no_name_is_for_a_question_that_does_not_exist():
    assert sorted(set(QUESTION_NAMES) - set(PROBLEMS)) == []


def test_no_two_questions_share_a_name():
    assert len(set(QUESTION_NAMES.values())) == len(QUESTION_NAMES)


def test_a_name_is_one_short_plain_line():
    for pid, name in QUESTION_NAMES.items():
        assert re.match(r"[A-Z][a-z]+ ", name), (pid, "starts with a verb")
        assert len(name) <= 80, (pid, len(name))
        assert not re.search(r"[—$\\]|show-that|rider", name), pid


def test_the_report_uses_them_and_a_draft_question_keeps_its_title():
    got = names({**PAPERS, **DRAFT_PAPERS})
    for pid in _asked(PAPERS):
        assert got[f"part:{pid}"][0] == QUESTION_NAMES[pid]
    for pid in _asked(DRAFT_PAPERS) - set(QUESTION_NAMES):
        assert got[f"part:{pid}"][0]
    assert all(
        name[0] == name[0].upper()
        for name, _ in got.values()
        if name[0].isalpha() and _ != "Physics"
    )
