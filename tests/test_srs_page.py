"""The draft route page: a day of a simulated student's route, behind PIT_DRAFTS.
Numbers only."""

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from srs.page import MAX_DAY, RouteDayError, render_route_html
from srs.simulate import run


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


needs_deno = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")
client = TestClient(app_module.app)


@needs_deno
@pytest.mark.parametrize("day", [0, 3])
def test_the_page_shows_each_item_on_the_route(day):
    route = run("sim-1", day + 1)[-1].route
    page = render_route_html("sim-1", day)
    assert page.count('class="item"') == len(route.items)
    for key in route.items:
        assert key in page
    assert "katex-error" not in page


@pytest.mark.parametrize("day", [-1, MAX_DAY + 1])
def test_a_day_out_of_range_is_loud(day):
    with pytest.raises(RouteDayError):
        render_route_html("sim-1", day)


def test_the_route_is_not_served_without_the_drafts():
    assert not app_module.DRAFTS
    assert client.get("/srs/simulated?day=0").status_code == 404


@needs_deno
def test_with_the_drafts_the_route_is_served(monkeypatch):
    monkeypatch.setattr(app_module, "DRAFTS", True)
    page = client.get("/srs/simulated?student=t&day=1")
    assert page.status_code == 200
    assert 'href="/srs/simulated?student=t&amp;day=2"' in page.text
    assert client.get(f"/srs/simulated?day={MAX_DAY + 1}").status_code == 400
