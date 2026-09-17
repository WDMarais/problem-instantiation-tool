"""
``deploy/box.py check`` is what says a box is serving. Its checks run here against the
app itself, so a route it names can't quietly stop existing: the check list is tested
on every suite run, not only on the box.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from content.renderers.katex_static import _deno_bin
from demo.app import app

_SPEC = importlib.util.spec_from_file_location(
    "deploy_box", Path(__file__).resolve().parents[1] / "deploy" / "box.py"
)
box = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(box)


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


needs_deno = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")


@needs_deno
def test_every_deploy_check_passes_against_the_app():
    client = TestClient(app)

    def get(path: str) -> tuple[int, str]:
        response = client.get(path)
        return response.status_code, response.text

    assert box.failing_checks(get) == []


def test_a_route_that_stops_answering_is_reported():
    def gone(path: str) -> tuple[int, str]:
        return 502, "Bad Gateway"

    failures = box.failing_checks(gone)
    assert len(failures) == len(box.CHECKS)
    assert all("502" in failure for failure in failures)


def test_an_unreachable_site_is_reported_not_raised():
    def refused(path: str) -> tuple[int, str]:
        raise ConnectionRefusedError("connection refused")

    assert "ConnectionRefusedError" in box.failing_checks(refused)[0]


def test_the_example_settings_are_refused():
    env = {"PIT_DOMAIN": "pit.example.dev", "PIT_EMAIL": ""}
    for key in env:
        with pytest.raises(box.MissingSetting):
            box.setting(env, key)
    assert box.setting({"PIT_DOMAIN": "pit.wdmarais.dev"}, "PIT_DOMAIN")


def test_rendering_a_template_leaves_nginx_variables_alone(tmp_path):
    template = tmp_path / "t.conf"
    template.write_text("server_name ${PIT_DOMAIN}; set $host x;")
    assert box.render(template, "d.example") == "server_name d.example; set $host x;"
