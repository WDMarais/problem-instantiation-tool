"""
content/reasons.py: the DBE and international wordings added to each family's
reason set. Numbers only, no exam text: the wordings are theorem names.
"""

from content.reasons import DBE, INTERNATIONAL, widen
from worksheets.grading import _steps, reason_problems


def test_widen_keeps_the_menu_wording_first_and_adds_both_sources():
    out = widen({"tan_chord": ["tan-chord angle"], "made_up": ["x"]})
    assert out["tan_chord"][0] == "tan-chord angle"
    assert set(DBE["tan_chord"]) <= set(out["tan_chord"])
    assert set(INTERNATIONAL["tan_chord"]) <= set(out["tan_chord"])
    assert out["made_up"] == ["x"]


def test_widen_adds_no_repeats():
    out = widen({"tan_chord": ["tan chord theorem", "tan chord theorem"]})
    assert len(out["tan_chord"]) == len(set(out["tan_chord"]))


def test_every_reason_family_is_widened():
    for pid in reason_problems():
        for step in _steps(pid):
            if step.get("kind") != "value_and_reason":
                continue
            for rid, wordings in step["reason_set"].items():
                extra = DBE.get(rid, []) + INTERNATIONAL.get(rid, [])
                assert set(extra) <= set(wordings), (pid, rid)


def test_catalogue_ids_are_ids_some_family_uses():
    used = {
        rid
        for pid in reason_problems()
        for step in _steps(pid)
        if step.get("kind") == "value_and_reason"
        for rid in step["reason_set"]
    }
    assert set(DBE) | set(INTERNATIONAL) <= used
