"""Plain-words names for the programme's skills (numbers only)."""

import pytest

from srs.items import item_skills, programme
from srs.labels import LABELS, MissingSkillLabelError, label


def _programme_skills() -> set[str]:
    return {s for it in programme() for s in item_skills(it.key)}


def test_every_skill_the_programme_reaches_has_a_label():
    assert _programme_skills() <= set(LABELS)


def test_no_label_is_left_for_a_skill_the_programme_dropped():
    assert set(LABELS) <= _programme_skills()


def test_labels_are_plain_text_and_tell_skills_apart():
    for text in LABELS.values():
        assert text and "$" not in text and "<" not in text
    assert len(set(LABELS.values())) == len(LABELS)


def test_a_skill_with_no_label_is_loud():
    with pytest.raises(MissingSkillLabelError):
        label("sequences.no_such_op")
