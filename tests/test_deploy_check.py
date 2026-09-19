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


def test_a_report_is_printed_with_the_url_that_brings_the_page_back(tmp_path, capsys):
    path = tmp_path / "reports.jsonl"
    path.write_text(
        '{"at": "2026-09-19T08:00:00+00:00", "doc": "paper/2025_mj_p1",'
        ' "seed": 4173, "question": "4.2", "text": "memo rounds to 3 dp"}\n',
        encoding="utf-8",
    )
    box.show_reports("demo.example", path)
    printed = capsys.readouterr().out
    assert "Q4.2" in printed and "memo rounds to 3 dp" in printed
    # the seed is what makes the report replayable
    assert "https://demo.example/paper/2025_mj_p1?seed=4173" in printed


def test_no_reports_yet_says_so_rather_than_failing(tmp_path, capsys):
    box.show_reports("demo.example", tmp_path / "nothing.jsonl")
    assert "no reports yet" in capsys.readouterr().out
