"""
The practice worksheets (``worksheets/practice_sets.py``) and their draft page,
``/worksheet/<name>``: every question printed and marked, a memo that adds up, the same
questions for the same seed, and only the live ones served without the drafts.
Numbers only.
"""

import re

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.generate import BUNDLES, PROBLEMS, REGISTRY
from worksheets.paper import PAPERS, build_paper
from worksheets.practice_sets import LIVE, TITLES, UnknownWorksheetError, worksheet
from worksheets.ticks import check_slot, is_ticked


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


needs_deno = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(app_module, "DRAFTS", True)
    return TestClient(app_module.app)


@pytest.mark.parametrize("name", TITLES)
def test_every_question_builds_with_its_marks_accounted_for(name):
    spec = worksheet(name)
    asked = [s.problem_id for s in spec.slots]
    assert asked == [pid for pid, n in BUNDLES[name] for _ in range(n)]
    for seed in range(1, 9):
        rendered = build_paper(spec, seed=seed)
        assert [w for rs in rendered for w in rs.warnings] == [], seed
        questions = [rs for rs in rendered if not rs.is_stem]
        assert sum(rs.slot.marks for rs in questions) == spec.total_marks
        for rs in questions:
            assert rs.slot.marks > 0 and rs.memo_steps, (seed, rs.slot.number)
            assert rs.auto_marks <= rs.slot.marks
            # the memo shows where each mark is earned
            assert is_ticked(rs.memo_steps), (seed, rs.slot.problem_id)
            check_slot(rs, where=f"{name} seed {seed} ")


@pytest.mark.parametrize(
    "pid", ["arith_seq_from_two_terms", "geo_seq_from_two_terms", "quad_seq_next_terms"]
)
def test_a_memo_writes_no_idle_ones_or_double_signs(pid):
    """d and not 1d, r and not r^1, a - 2 and not a + -2."""
    engine = Engine(registry=InMemoryRegistry(REGISTRY))
    for seed in range(1, 201):
        card = PROBLEMS[pid].template(engine.instantiate(pid, seed=seed).params)
        memo = " ".join(str(line) for line in card.worked_steps)
        assert not re.search(r"(?<!\d)[01][a-z(]|\^\{[01]\}|[+-] -", memo), (seed, memo)


@pytest.mark.parametrize("name", TITLES)
def test_a_seed_brings_the_same_questions_back_and_another_new_ones(name):
    def shown(seed):
        return [
            (rs.instruction, rs.display_math, rs.graph_svg)
            for rs in build_paper(worksheet(name), seed=seed)
        ]

    assert shown(5) == shown(5) != shown(6)


def test_between_them_the_worksheets_ask_every_sequence_family():
    """All but those a paper's compound question brings with its own story."""
    import worksheets.templates.sequences as school
    import worksheets.templates.sequences_practice as practice

    asked = {pid for name in TITLES for pid, _ in BUNDLES[name]}
    ours = {
        pid
        for pid, e in PROBLEMS.items()
        if e.template.__module__ in (school.__name__, practice.__name__)
    }
    compound = {
        pid
        for pid in ours - asked
        if isinstance(PROBLEMS[pid].problem.verifier_spec, list)
        and PROBLEMS[pid].problem.corpus_anchor is not None
    }
    assert ours - asked == compound


def test_a_worksheet_is_not_a_paper():
    assert not set(TITLES) & set(PAPERS)
    with pytest.raises(UnknownWorksheetError):
        worksheet("2025_nov_p1")


@needs_deno
def test_the_page_has_the_questions_the_memo_and_a_report_form(client):
    page = client.get("/worksheet/sequences_sigma?seed=3")
    assert page.status_code == 200
    assert TITLES["sequences_sigma"] in page.text
    assert 'data-doc="worksheet/sequences_sigma"' in page.text
    assert "paper/worksheet" not in page.text and "Not an official" in page.text
    sent = client.get("/worksheet/sequences_sigma", follow_redirects=False)
    assert sent.status_code == 307
    assert sent.headers["location"].startswith("/worksheet/sequences_sigma?seed=")
    assert client.get("/worksheet/2025_nov_p1?seed=1").status_code == 404


def test_without_the_drafts_only_the_live_worksheets_are_served(monkeypatch):
    draft, *live = LIVE  # one taken back to a draft
    monkeypatch.setattr(app_module, "DRAFTS", False)
    monkeypatch.setattr(app_module, "LIVE_WORKSHEETS", tuple(live))
    client = TestClient(app_module.app)
    assert client.get(f"/worksheet/{draft}?seed=1").status_code == 404
    assert client.get(f"/classset/worksheet/{draft}?seed=1").status_code == 404
    with pytest.raises(app_module.HTTPException):
        app_module._check_doc(f"worksheet/{draft}")
    for name in live:
        app_module._check_doc(f"worksheet/{name}")  # can be reported against
        sent = client.get(f"/classset/worksheet/{name}", follow_redirects=False)
        assert sent.status_code == 307


def test_the_full_revision_takes_the_types_in_turn():
    """No question comes after one of its own type, bar the two proofs at the end."""
    ids = [s.problem_id for s in worksheet("sequences_full").slots]
    assert ids[-2:] == ["arith_sum_proof", "geo_sum_proof"]
    types = [pid.split("_")[0] for pid in ids]  # arith, geo, quad or the sorting ones
    assert all(a != b for a, b in zip(types, types[1:]))


def test_every_worksheet_has_a_formula_for_its_menu_button():
    """Drafts too: without one the button's empty ``$$`` swallows the next title."""
    forms = app_module._WORKSHEET_FORMS
    assert set(forms) == set(TITLES) and all(f.strip() for f in forms.values())


def test_the_menu_lists_the_live_worksheets_and_no_drafts(monkeypatch):
    draft, *live = LIVE  # one taken back to a draft
    monkeypatch.setattr(app_module, "DRAFTS", False)
    monkeypatch.setattr(app_module, "LIVE_WORKSHEETS", tuple(live))
    app_module._menu_html.cache_clear()
    try:
        menu = app_module._menu_html()
    finally:
        app_module._menu_html.cache_clear()
    listed = re.findall(r'data-doc="worksheet/(\w+)"', menu)
    assert listed == live and TITLES[draft] not in menu
    assert "Practice worksheets" in menu


@needs_deno
def test_a_live_worksheet_and_its_class_set_are_served(monkeypatch):
    monkeypatch.setattr(app_module, "DRAFTS", False)
    client = TestClient(app_module.app)
    page = client.get("/worksheet/logarithms?seed=7")
    assert page.status_code == 200 and TITLES["logarithms"] in page.text
    four = client.get("/classset/worksheet/logarithms?seed=7")
    assert four.status_code == 200 and TITLES["logarithms"] in four.text
