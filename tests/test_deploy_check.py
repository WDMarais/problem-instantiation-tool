"""
``deploy/box.py check`` is what says a box is serving. Its checks run here against the
app itself, so a route it names can't quietly stop existing: the check list is tested
on every suite run, not only on the box.
"""

from __future__ import annotations

import importlib.util
import re
import shutil
import subprocess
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
def test_every_deploy_check_passes_against_the_app(monkeypatch):
    # as the box is configured: box.env carries the API's tokens, so a check there
    # meets a route that refuses for want of one, not one that is switched off
    monkeypatch.setenv("PIT_API_TOKENS", "check:unused-by-this-test")
    client = TestClient(app)

    def get(path: str) -> tuple[int, str]:
        response = client.get(path)
        return response.status_code, response.text

    assert box.failing_checks(get) == []


@needs_deno
def test_the_landing_and_moved_checks_pass_against_the_app():
    # the landing host is told apart by name; a redirect to the tool is followed, as
    # urllib does on the box
    landing = TestClient(app, base_url="https://chunkingtools.com")

    def get(path: str) -> tuple[int, str]:
        response = landing.get(path)
        return response.status_code, response.text

    assert box.failing_checks(get, box.SITE_CHECKS) == []
    assert box.failing_checks(get, box.MOVED_CHECKS) == []


def test_the_landing_check_tells_the_landing_page_from_the_tool():
    # served the tool instead (the host not recognised), "/" would be the picker
    tool = TestClient(app)
    status, body = tool.get("/").status_code, tool.get("/").text
    assert status == 200 and box.SITE_CHECKS[0][2] not in body


def test_an_acme_vhost_names_every_name_on_the_certificate():
    names = "chunkingtools.com www.chunkingtools.com"
    text = box.render(box.HERE / "nginx-acme.conf.template", "x", NAMES=names)
    assert f"server_name {names};" in text and "${PIT_" not in text


@pytest.mark.parametrize(
    ("template", "more"),
    [
        ("nginx.conf.template", {}),
        ("nginx-site.conf.template", {}),
        ("nginx-moved.conf.template", {"TOOL": "beta.example"}),
    ],
)
def test_every_vhost_renders_completely(template, more):
    assert "${PIT_" not in box.render(box.HERE / template, "d.example", **more)


def test_the_moved_name_is_sent_to_the_tool_path_and_all():
    text = box.render(
        box.HERE / "nginx-moved.conf.template", "demo.example", TOOL="beta.example"
    )
    assert text.count("return 301 https://beta.example$request_uri;") == 2


def test_box_env_names_the_tool_the_landing_page_and_the_old_names():
    env = {
        "PIT_DOMAIN": "beta.example",
        "PIT_SITE_DOMAIN": "site.test",
        "PIT_MOVED_DOMAINS": "demo.example old.example",
    }
    moved = ["demo.example", "old.example"]
    assert box.domains(env) == ("beta.example", "site.test", moved)
    assert box.domains({"PIT_DOMAIN": "beta.example"}) == ("beta.example", "", [])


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


# ── an update applies itself ──────────────────────────────────────────────────


class _Stopped(Exception):
    """Ends an update at the first step past the one under test."""


def _stub_run(calls):
    def run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[0] == "uv":  # past the pull; the rest of update() is not under test
            raise _Stopped
        return ""

    return run


def _update_with(monkeypatch, heads):
    """Run update() with the box's commands stubbed, returning what it did."""
    calls = []
    monkeypatch.setattr(box, "head", lambda: next(heads))
    monkeypatch.setattr(box, "run", _stub_run(calls))
    monkeypatch.setattr(
        box, "restart_as_the_pulled_version", lambda: calls.append(["handover"])
    )
    with pytest.raises(_Stopped):
        box.update({"PIT_DOMAIN": "demo.example"})
    return [cmd[0] for cmd in calls]


def test_an_update_hands_over_to_the_version_it_just_pulled(monkeypatch):
    # a pull can change box.py itself, including what CHECKS demands
    did = _update_with(monkeypatch, iter(["old", "new"]))
    assert "handover" in did
    assert did.index("handover") < did.index("uv")  # before it applies anything


def test_an_update_that_pulled_nothing_new_carries_straight_on(monkeypatch):
    assert "handover" not in _update_with(monkeypatch, iter(["same", "same"]))


# ── the box looks after itself ────────────────────────────────────────────────


@pytest.mark.skipif(not shutil.which("apt-config"), reason="needs apt-config")
def test_the_auto_reboot_settings_are_ones_apt_reads():
    conf = box.HERE / "apt-auto-reboot.conf"
    dump = subprocess.run(
        ["apt-config", "-c", str(conf), "dump"], capture_output=True, text=True
    )
    assert dump.returncode == 0, dump.stderr
    assert 'Unattended-Upgrade::Automatic-Reboot "true";' in dump.stdout
    assert 'Unattended-Upgrade::Automatic-Reboot-Time "23:30";' in dump.stdout
    assert 'Unattended-Upgrade::Automatic-Reboot-WithUsers "true";' in dump.stdout


def _swap_with(monkeypatch, tmp_path, *, active: str, fstab: str):
    """Run ensure_swap() against stand-ins for the box, returning what it did."""
    calls, written = [], {}
    swapfile = tmp_path / "swapfile"
    (tmp_path / "fstab").write_text(fstab.replace("SWAP", str(swapfile)))
    monkeypatch.setattr(box, "SWAPFILE", swapfile)
    monkeypatch.setattr(box, "FSTAB", tmp_path / "fstab")

    def run(cmd, **kwargs):
        calls.append(cmd[0])
        return active.replace("SWAP", str(swapfile)) if cmd[0] == "swapon" else ""

    monkeypatch.setattr(box, "run", run)
    monkeypatch.setattr(
        box, "write_root_file", lambda p, text: written.update({p: text})
    )
    box.ensure_swap()
    return calls, written, swapfile


def test_a_box_without_swap_gets_a_swap_file_that_survives_a_reboot(
    monkeypatch, tmp_path
):
    calls, written, swapfile = _swap_with(
        monkeypatch, tmp_path, active="", fstab="LABEL=root / ext4 defaults 0 1\n"
    )
    assert ["fallocate", "chmod", "mkswap"] == calls[1:4]
    assert calls.count("swapon") == 2  # the query, then turning it on
    assert written[box.FSTAB].endswith(f"{swapfile} none swap sw 0 0\n")
    assert written[box.FSTAB].startswith("LABEL=root")  # nothing else lost
    assert written[box.SWAPPINESS] == "vm.swappiness = 10\n"


def test_a_box_with_its_swap_on_is_left_alone(monkeypatch, tmp_path):
    calls, written, _ = _swap_with(
        monkeypatch, tmp_path, active="SWAP\n", fstab="SWAP none swap sw 0 0\n"
    )
    assert calls == ["swapon", "sysctl"]  # asked, and re-applied swappiness only
    assert box.FSTAB not in written


# ── box.py stats ──────────────────────────────────────────────────────────────

_PHONE = "Mozilla/5.0 (Linux; Android 14) Mobile"


def _log(at, address, uri, *, host="beta.example", status=200, secs=0.5, agent=_PHONE):
    return f"{at}\t{address}\t{host}\tGET\t{uri}\t{status}\t1234\t{secs}\t{agent}\n"


_SINCE = box.datetime.fromisoformat("2026-10-12T06:00:00+00:00")


def test_stats_count_people_and_their_pages_not_files_or_bots():
    lines = [
        _log("2026-10-12T07:00:01+00:00", "1.1.1.1", "/paper/2025_mj_p1?seed=7"),
        _log("2026-10-12T07:00:02+00:00", "1.1.1.1", "/static/katex/katex.css"),
        _log("2026-10-12T07:00:03+00:00", "2.2.2.2", "/paper/2025_mj_p2?seed=9"),
        _log("2026-10-12T07:00:04+00:00", "3.3.3.3", "/", host="site.example"),
        _log(
            "2026-10-12T07:00:05+00:00", "4.4.4.4", "/", agent="facebookexternalhit/1.1"
        ),
        _log("2026-10-12T05:00:00+00:00", "5.5.5.5", "/paper/x?seed=1"),  # too early
        "not a pit-format line\n",
        _log("2026-10-12T07:00:06+00:00", "6.6.6.6", "\\x03\\x00garbage", status=400),
    ]
    out = box.summarise(lines, since=_SINCE, site="site.example")
    assert "3 requests from 3 addresses (plus 1 from bots" in out
    assert "paper" in out and "landing page" in out
    assert "other" not in out  # the scanner's garbage isn't a page


def test_stats_count_as_visitors_only_those_who_opened_a_question():
    # On launch day 70 "addresses" were 2 people: scanners ask for / by the dozen, and
    # the box's own check after a deploy is not a reader either.
    lines = [
        # a reader on the landing page, whose script fetches the sample question
        _log("2026-10-12T07:00:01+00:00", "1.1.1.1", "/", host="site.example"),
        _log("2026-10-12T07:00:02+00:00", "1.1.1.1", "/home/paper/2025_mj_p1?q=1"),
        # a student following a handed-out link straight to their paper
        _log("2026-10-12T07:00:03+00:00", "2.2.2.2", "/paper/2025_mj_p1?seed=7"),
        # scanners and a reader who only glanced: the front of the site, nothing more
        *(
            _log(
                f"2026-10-12T07:01:{i:02}+00:00", f"9.9.9.{i}", "/", host="site.example"
            )
            for i in range(5)
        ),
        _log("2026-10-12T07:02:00+00:00", "8.8.8.8", "/help"),
        _log(
            "2026-10-12T07:03:00+00:00", "7.7.7.7", "/paper/p?seed=1", agent="pit-check"
        ),
        # Meta checking a shared link, under an ordinary browser's name
        _log("2026-10-12T07:04:00+00:00", "57.141.22.14", "/home/paper/2025_mj_p1?q=1"),
    ]
    out = box.summarise(lines, since=_SINCE, site="site.example")
    assert "2 visitors opened a question or a paper" in out
    assert "from 8 addresses" in out  # neither the pit-check nor Meta among them
    assert "(plus 2 from bots, link previews and our own checks)" in out


def test_stats_say_how_fast_and_how_full():
    lines = [
        _log(f"2026-10-12T07:00:{i:02}+00:00", f"10.0.0.{i}", "/paper/p?seed=1", secs=s)
        for i, s in enumerate([0.4, 0.5, 0.6, 0.7, 3.0])
    ] + [
        _log("2026-10-12T07:00:30+00:00", "10.0.1.1", "/paper/p?seed=2", status=503),
        _log("2026-10-12T07:05:00+00:00", "10.0.1.2", "/print/paper/p", status=429),
    ]
    out = box.summarise(lines, since=_SINCE)
    assert "0.60s" in out  # the median of the paper times
    assert "3.00s" in out  # the slowest
    assert "busiest minute: 2026-10-12 09:00, 6 requests" in out  # shown in SAST
    assert "1 busy (503), 1 too fast (429)" in out


def test_stats_count_who_came_by_a_tagged_link_and_what_they_opened():
    # the newsletter's link is https://<site>/?from=nov-2026-nl; the tag is on the first
    # request only, so what that address does next counts towards it
    tagged = "/?from=nov-2026-nl"
    lines = [
        _log("2026-10-12T07:00:01+00:00", "1.1.1.1", tagged, host="site.ex"),
        _log("2026-10-12T07:00:02+00:00", "1.1.1.1", "/home/paper/2025_mj_p1?q=1"),
        _log("2026-10-12T07:00:03+00:00", "1.1.1.1", "/paper/2025_mj_p1?seed=7"),
        _log("2026-10-12T07:00:04+00:00", "2.2.2.2", tagged, host="site.ex"),
        _log("2026-10-12T07:00:05+00:00", "3.3.3.3", tagged + "&x=1", host="site.ex"),
        _log("2026-10-12T07:00:06+00:00", "3.3.3.3", "/paper/2025_mj_p2?seed=2"),
        _log("2026-10-12T07:00:07+00:00", "4.4.4.4", "/paper/2025_mj_p1?seed=9"),
        # a link preview of the newsletter isn't a reader
        _log(
            "2026-10-12T07:00:08+00:00",
            "5.5.5.5",
            tagged,
            host="site.ex",
            agent="facebookexternalhit/1.1",
        ),
        # a scanner's junk in the tag isn't a source
        _log(
            "2026-10-12T07:00:09+00:00",
            "6.6.6.6",
            "/?from=%27%20OR%201=1",
            host="site.ex",
        ),
    ]
    out = box.summarise(lines, since=_SINCE, site="site.ex")
    assert (
        "came by ?from=nov-2026-nl: 3 addresses, 2 opened a question or a paper" in out
    )
    assert "OR" not in out and "%27" not in out


def test_stats_without_tagged_links_leave_the_line_out():
    out = box.summarise(
        [_log("2026-10-12T07:00:01+00:00", "1.1.1.1", "/paper/p?seed=1")], since=_SINCE
    )
    assert "came by" not in out


def test_stats_on_an_empty_log_say_so():
    out = box.summarise([], since=_SINCE)
    assert "0 visitors" in out and "0 requests from 0 addresses" in out


def test_stats_leave_out_redirects_and_scanner_probes():
    lines = [
        # a tool link on the landing host: the redirect, then the page itself
        _log("2026-10-12T07:00:01+00:00", "1.1.1.1", "/paper/p?seed=1", status=302),
        _log("2026-10-12T07:00:02+00:00", "1.1.1.1", "/paper/p?seed=1"),
        _log("2026-10-12T07:00:03+00:00", "9.9.9.9", "/js/twint_ch.js", status=302),
        _log("2026-10-12T07:00:04+00:00", "9.9.9.9", "/wp-login.php", status=404),
    ]
    out = box.summarise(lines, since=_SINCE)
    assert "1 requests from 1 addresses" in out
    assert "left out: 2 probes" in out
    assert "probe " not in out.split("left out")[1]  # not a row in the table


def test_stats_count_only_the_front_page_s_own_paths_as_the_front_page():
    # Scanners ask for /home/.env and the like; only /home and the sample question
    # under it are the site's.
    lines = [
        _log("2026-10-12T07:00:01+00:00", "1.1.1.1", "/home"),
        _log("2026-10-12T07:00:02+00:00", "1.1.1.1", "/home/paper/2025_mj_p1?q=1"),
        _log("2026-10-12T07:00:03+00:00", "9.9.9.1", "/home/.env", status=404),
        _log("2026-10-12T07:00:04+00:00", "9.9.9.2", "/home/.aws/credentials"),
        _log("2026-10-12T07:00:05+00:00", "9.9.9.3", "/home/ubuntu/.env"),
        _log("2026-10-12T07:00:06+00:00", "9.9.9.4", "/home/paper/x/.git/config"),
    ]
    out = box.summarise(lines, since=_SINCE)
    assert "1 visitors opened a question or a paper" in out
    assert "left out: 4 probes" in out


def test_stats_count_the_scanners_stale_iphone_as_a_bot():
    # Scanners on the front page in October 2026 all sent one 2019 iPhone's name
    # (iOS 13.2.3); a phone still on it would not run the site's pages anyway.
    stale = (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 13_2_3 like Mac OS X) AppleWebKit/605.1.15"
        " (KHTML, like Gecko) Version/13.0.3 Mobile/15E148 Safari/604.1"
    )
    current = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) Mobile"
    lines = [
        _log("2026-10-12T07:00:01+00:00", "1.1.1.1", "/home", agent=stale),
        _log("2026-10-12T07:00:02+00:00", "2.2.2.2", "/home", agent=current),
    ]
    out = box.summarise(lines, since=_SINCE)
    assert "1 visitors opened a question or a paper" in out
    assert "(plus 1 from bots" in out


def test_stats_count_data_centres_beside_the_visitors_not_among_them():
    # Headless browsers in data centres load a paper like a reader does; they are
    # shown, by whose data centre, rather than either passed off or dropped.
    lines = [
        _log("2026-10-12T07:00:01+00:00", "41.1.1.1", "/paper/2025_mj_p1?seed=7"),
        _log("2026-10-12T07:00:02+00:00", "13.220.155.86", "/paper/2025_mj_p1?seed=3"),
        _log("2026-10-12T07:00:03+00:00", "32.195.47.164", "/paper/2025_mj_p1?seed=4"),
        _log("2026-10-12T07:00:04+00:00", "51.158.248.207", "/home/paper/2025_mj_p1"),
    ]
    out = box.summarise(lines, since=_SINCE)
    assert "1 visitors opened a question or a paper" in out
    assert "+ 3 from data centres, likely automated: Amazon 2, Scaleway 1" in out
    assert "4 requests from 4 addresses" in out  # their requests still counted


def test_the_shipped_networks_file_loads():
    nets = box.load_networks()
    assert nets.meta and nets.cloud
    assert set(nets.cloud.values()) >= {"Amazon", "Google"}


def test_a_bad_block_in_the_networks_file_names_the_file(tmp_path):
    bad = tmp_path / "networks.toml"
    meta = '[meta]\nnetworks = ["57.141.0.0/16"]\n'
    bad.write_text(meta + '[cloud]\n"13.999.0.0/13" = "X"\n')
    with pytest.raises(box.BadNetworks, match="networks.toml"):
        box.load_networks(bad)
    bad.write_text('[cloud]\n"13.216.0.0/13" = "Amazon"\n')  # no [meta]
    with pytest.raises(box.BadNetworks):
        box.load_networks(bad)


def test_the_log_is_read_with_its_rotated_days_oldest_first(tmp_path):
    import gzip
    import os

    log = tmp_path / "pit.log"
    log.write_text("today\n")
    (tmp_path / "pit.log.1").write_text("yesterday\n")
    for n, text in ((2, "two days ago\n"), (10, "ten days ago\n")):
        with gzip.open(tmp_path / f"pit.log.{n}.gz", "wt") as f:
            f.write(text)
    old = box.datetime.fromisoformat("2026-10-01T00:00:00+00:00").timestamp()
    os.utime(tmp_path / "pit.log.10.gz", (old, old))
    assert list(box.read_access_log(log)) == [
        "ten days ago\n",
        "two days ago\n",
        "yesterday\n",
        "today\n",
    ]
    since = box.datetime.fromisoformat("2026-10-05T00:00:00+00:00")
    assert "ten days ago\n" not in list(box.read_access_log(log, since=since))


def test_every_zone_a_vhost_uses_is_declared_once():
    """nginx refuses a config that uses an undeclared zone or declares one twice."""
    text = "".join(
        (box.HERE / name).read_text(encoding="utf-8")
        for name in ("nginx.conf.template", "nginx-site.conf.template")
    )
    declared = re.findall(r"^limit_(?:req|conn)_zone .*zone=(\w+):", text, re.M)
    used = re.findall(r"^\s+limit_req zone=(\w+)", text, re.M)
    used += re.findall(r"^\s+limit_conn (\w+) \d+;", text, re.M)
    assert len(declared) == len(set(declared))
    assert set(used) == set(declared)


def test_only_the_catch_all_is_a_default_server():
    """nginx refuses two default servers for one port, so only one file may say it."""
    says = {
        path.name: re.findall(r"^\s*listen (\d+) .*default_server;", text, re.M)
        for path in box.HERE.glob("nginx*.template")
        if "default_server;" in (text := path.read_text(encoding="utf-8"))
    }
    assert says == {"nginx-catch-all.conf.template": ["80", "443"]}
    assert box.CATCH_ALL != "default"  # install_vhost deletes that name
