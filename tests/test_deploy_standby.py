"""A deploy restarts the site with no gap: nginx falls back to a standby copy of the
app on a second port while the site restarts (deploy/nginx.conf.template's upstream,
deploy/box.py's install_service)."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "deploy_box", Path(__file__).resolve().parents[1] / "deploy" / "box.py"
)
box = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(box)

SITE_UNIT = (box.HERE / f"{box.SERVICE}.service").read_text(encoding="utf-8")
VHOSTS = ["nginx.conf.template", "nginx-site.conf.template"]


@pytest.mark.parametrize("template", VHOSTS)
def test_every_vhost_proxies_to_the_upstream_not_a_port(template):
    text = (box.HERE / template).read_text(encoding="utf-8")
    targets = re.findall(r"proxy_pass\s+([^;]+);", text)
    assert targets
    assert set(targets) == {"http://pit_app"}


def test_the_upstream_tries_the_site_first_then_the_standby():
    text = (box.HERE / "nginx.conf.template").read_text(encoding="utf-8")
    block = re.search(r"upstream pit_app \{(.*?)\}", text, re.S)
    assert block is not None
    servers = re.findall(r"server\s+([^;]+);", block.group(1))
    assert servers == [
        f"127.0.0.1:{box.PORT} max_fails=0",
        f"127.0.0.1:{box.STANDBY_PORT} max_fails=0 backup",
    ]


def test_the_standby_unit_differs_from_the_site_only_where_it_must():
    standby = box.standby_unit(SITE_UNIT)
    assert f"--port {box.STANDBY_PORT} --workers 1" in standby
    assert f"--port {box.PORT}" not in standby
    assert "[Install]" not in standby
    assert "MemoryMax=700M" in standby
    # everything else, the sandboxing and the state directory included, is the site's
    same = [line for line in SITE_UNIT.splitlines() if line in standby.splitlines()]
    assert "StateDirectory=pit-demo" in same
    assert "NoNewPrivileges=yes" in same
    assert (
        "EnvironmentFile=-/home/ubuntu/problem-instantiation-tool/deploy/box.env"
        in same
    )


def test_a_site_unit_the_standby_cant_be_made_from_is_refused():
    with pytest.raises(box.UnitTemplateChanged):
        box.standby_unit(SITE_UNIT.replace("--workers 2", "--workers 3"))


def test_a_deploy_starts_the_standby_before_restarting_the_site(monkeypatch):
    steps: list[str] = []
    monkeypatch.setattr(box, "write_root_file", lambda path, text: None)
    monkeypatch.setattr(box, "run", lambda cmd, **kw: steps.append(" ".join(cmd)))
    monkeypatch.setattr(
        box,
        "wait_for_local_health",
        lambda seconds=60, *, port=box.PORT: steps.append(f"health {port}"),
    )
    box.install_service()
    assert steps[-5:] == [
        f"systemctl restart {box.STANDBY}",
        f"health {box.STANDBY_PORT}",
        f"systemctl restart {box.SERVICE}",
        f"health {box.PORT}",
        f"systemctl stop {box.STANDBY}",
    ]


def test_a_site_that_doesnt_come_back_leaves_the_standby_serving(monkeypatch):
    steps: list[str] = []
    monkeypatch.setattr(box, "write_root_file", lambda path, text: None)
    monkeypatch.setattr(box, "run", lambda cmd, **kw: steps.append(" ".join(cmd)))

    def health(seconds=60, *, port=box.PORT):
        if port == box.PORT:
            raise box.CheckFailed("no answer")

    monkeypatch.setattr(box, "wait_for_local_health", health)
    with pytest.raises(box.CheckFailed, match="standby .* is still serving"):
        box.install_service()
    assert f"systemctl stop {box.STANDBY}" not in steps
