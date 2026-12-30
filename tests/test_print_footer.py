"""Every printed page names its paper, its version and the site, so a copy handed
on says where it came from. The footer sits in the page margin; that it moves
nothing is checked by the page counts in test_paper_export.py."""

import pytest

from worksheets.paper import (
    PAPERS,
    SITE_NAME,
    build_paper,
    render_class_print_html,
    render_paper_html,
)

PID = "2025_mj_p1"


@pytest.fixture(scope="module")
def built():
    spec = PAPERS[PID]
    return spec, [(s, build_paper(spec, seed=s)) for s in (7, 1234)]


def test_a_paper_page_prints_its_version_and_the_site(built):
    spec, [(seed, rendered), _] = built
    page = render_paper_html(spec, rendered, seed=seed)
    assert "@bottom-center" in page
    assert f'content: "{spec.title} · Paper #0007 · {SITE_NAME}"' in page


def test_an_unseeded_paper_page_has_no_footer(built):
    spec, [(_, rendered), _] = built
    assert "@bottom-center" not in render_paper_html(spec, rendered)


@pytest.mark.parametrize(
    ("copy", "whose"), [("paper", "Paper #{:04d}"), ("memo", "Memo for paper #{:04d}")]
)
def test_each_copy_in_a_class_print_names_its_own_version(built, copy, whose):
    spec, copies = built
    page = render_class_print_html(PID, spec, copies, copy)
    for seed, _ in copies:
        name = f"s{seed:04d}"
        assert f'<div class="doc" style="page: {name}">' in page
        footer = f"@page {name} {{ @bottom-center {{ "
        footer += f'content: "{spec.title} · {whose.format(seed)} · {SITE_NAME}"'
        assert footer in page
