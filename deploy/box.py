"""Bring the demo box up to this checkout of the repo, and check that it serves.

``bootstrap.sh`` installs uv and Deno on a fresh box, because that has to happen before
any of this can run; everything that makes a decision lives here. The module is
stdlib-only, so the box's own ``python3`` runs it with nothing installed, and the
checks it performs are the ones ``tests/test_deploy_check.py`` runs against the app.

    python3 deploy/box.py setup     # once, on a fresh box: certificate, vhost, service
    python3 deploy/box.py update    # pull main and re-apply everything
    python3 deploy/box.py check     # is the live site serving, on all its names?
    python3 deploy/box.py reports   # what readers have said about a page
    python3 deploy/box.py stats     # who used it in the last day, and how fast it was

Settings come from ``deploy/box.env`` (untracked; see box.env.example).
"""

from __future__ import annotations

import argparse
import gzip
import ipaddress
import json
import os
import re
import shlex
import subprocess
import sys
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterable, Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SERVICE = "pit-demo"
PORT = 8000
# A second copy of the app that serves while the first restarts, so a deploy shows no
# "restarting" page: nginx's upstream (nginx.conf.template) falls back to it.
STANDBY = "pit-demo-standby"
STANDBY_PORT = 8001
WEBROOT = Path("/var/www/certbot")  # certbot's ACME challenge directory
STATE = Path("/var/lib") / SERVICE  # systemd's StateDirectory= for the service
AUTO_REBOOT = Path("/etc/apt/apt.conf.d/52pit-auto-reboot")

# The box has 2 GB and no swap: a burst of papers while apt is upgrading could have the
# kernel kill a worker. A swap file catches that; low swappiness keeps it a last resort
# rather than somewhere pages drift to.
SWAPFILE = Path("/swapfile")
SWAP_SIZE = "1G"
SWAPPINESS = Path("/etc/sysctl.d/60-pit-swap.conf")
FSTAB = Path("/etc/fstab")

# What "serving" means, as (path, status, text the body must contain). A paper exercises
# the whole path: sympy, the renderers, and the Deno KaTeX pass.
CHECKS = (
    ("/healthz", 200, "ok"),
    ("/", 200, 'data-doc="paper/2025_mj_p1"'),  # the menu was built
    ("/robots.txt", 200, "Disallow: /"),
    ("/paper/2025_mj_p1?seed=7", 200, "katex"),
    ("/paper/2026_mj_p2?seed=7", 200, "katex"),
    # a redo set naming a lettered part (2026 P1 has 6.2.2(a) and (b))
    ("/paper/2026_mj_p1?seed=7&parts=6.2.2(b)", 200, 'memo-num">6.2.2(b)<'),
    ("/sheet/linear_balance?seed=7", 200, "pit-report"),  # the report form is on
    ("/classset/sheet/linear_balance?seed=7", 200, "Student #0007"),
    ("/print/paper/2025_mj_p1?seed=7&count=2&copy=memo", 200, "Paper #0008"),
    ("/sheet/nope?seed=1", 404, "no sheet"),
    # The API is reachable and shut: 401 says it is wired and wants a token, and needs
    # no secret to check. 503 here would mean PIT_API_TOKENS never reached the service.
    ("/api/problems", 401, "Bearer"),
)


# The landing page on the bare domain (PIT_SITE_DOMAIN). The app serves it there and
# sends every other path to the tool, so a tool page asked for on the landing host has
# to come back from the tool: urllib follows the redirect.
SITE_CHECKS = (
    ("/", 200, "Used up your past papers?"),  # the landing page's h1, not the tool's
    ("/robots.txt", 200, "Allow: /"),
    ("/paper/2025_mj_p1?seed=7", 200, "katex"),
)

# A name the tool used to have (PIT_MOVED_DOMAINS): nginx sends it all to the tool.
MOVED_CHECKS = (("/paper/2025_mj_p1?seed=7", 200, "katex"),)


class DeployError(RuntimeError):
    """The box is not in a state this script can carry on from."""


class MissingSetting(DeployError):
    """A value the deploy needs is absent from deploy/box.env."""


class CommandFailed(DeployError):
    """A command the deploy ran returned non-zero."""


class CheckFailed(DeployError):
    """The site answered, but not the way it should."""


class BadNetworks(DeployError):
    """deploy/networks.toml is missing a table or has a block that isn't one."""


# ── settings ──────────────────────────────────────────────────────────────────


def load_env(path: Path | None = None) -> dict[str, str]:
    """Read ``box.env``: ``KEY=value`` lines, the value optionally quoted."""
    path = path or HERE / "box.env"
    if not path.exists():
        raise MissingSetting(
            f"{path} not found — copy box.env.example to box.env and fill it in"
        )
    env = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        env[key.strip()] = value.strip().strip("\"'")
    return env


def setting(env: dict[str, str], key: str) -> str:
    value = env.get(key, "")
    if not value or value.startswith(("vpc-xxx", "subnet-xxx")) or ".example." in value:
        raise MissingSetting(
            f"set {key} in {HERE / 'box.env'} (it is still the example)"
        )
    return value


# ── running things ────────────────────────────────────────────────────────────


def run(cmd: list[str], *, sudo: bool = False, capture: bool = False) -> str:
    """Run *cmd*, raising CommandFailed with what it was on a non-zero exit."""
    argv = (["sudo"] if sudo else []) + cmd
    print(f"   $ {shlex.join(argv)}", flush=True)
    proc = subprocess.run(argv, cwd=REPO, text=True, capture_output=capture)
    if proc.returncode:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise CommandFailed(
            f"{shlex.join(argv)} exited {proc.returncode}"
            + (f"\n{detail}" if detail else "")
        )
    return proc.stdout if capture else ""


def say(step: str) -> None:
    print(f"\n==> {step}", flush=True)


def write_root_file(path: Path, text: str) -> None:
    """Write *text* to a root-owned *path* (this script runs as ubuntu)."""
    proc = subprocess.run(
        ["sudo", "tee", str(path)], input=text, text=True, capture_output=True
    )
    if proc.returncode:
        raise CommandFailed(f"could not write {path}: {proc.stderr.strip()}")


def render(template: Path, domain: str, **more: str) -> str:
    """Substitute ``${PIT_DOMAIN}`` and any ``${PIT_<KEY>}`` passed in *more*, leaving
    nginx's own ``$variables`` alone."""
    text = template.read_text(encoding="utf-8").replace("${PIT_DOMAIN}", domain)
    for key, value in more.items():
        text = text.replace(f"${{PIT_{key}}}", value)
    return text


def domains(env: dict[str, str]) -> tuple[str, str, list[str]]:
    """The tool's name, the landing page's ("" if none), and the tool's old names."""
    site = env.get("PIT_SITE_DOMAIN", "")
    moved = env.get("PIT_MOVED_DOMAINS", "").split()
    return setting(env, "PIT_DOMAIN"), site, moved


# ── checking ──────────────────────────────────────────────────────────────────


def _fetch(base: str) -> Callable[[str], tuple[int, str]]:
    def get(path: str) -> tuple[int, str]:
        request = urllib.request.Request(
            base + path, headers={"User-Agent": "pit-check"}
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.status, response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as error:  # a 404 is an answer we check too
            return error.code, error.read().decode("utf-8", "replace")

    return get


def failing_checks(
    get: Callable[[str], tuple[int, str]], checks: tuple = CHECKS
) -> list[str]:
    """Every check in *checks* that *get* does not satisfy, described."""
    failures = []
    for path, want_status, needle in checks:
        try:
            status, body = get(path)
        except Exception as error:  # noqa: BLE001 — any failure to reach it is a failure
            failures.append(f"{path}: {type(error).__name__}: {error}")
            continue
        if status != want_status:
            failures.append(f"{path}: {status}, wanted {want_status}")
        elif needle not in body:
            failures.append(f"{path}: {status}, but no {needle!r} in the body")
        else:
            print(f"   ok  {status}  {path}", flush=True)
    return failures


def check(base: str, checks: tuple = CHECKS) -> None:
    say(f"checking {base}")
    failures = failing_checks(_fetch(base), checks)
    if failures:
        raise CheckFailed(f"{base} is not serving:\n  " + "\n  ".join(failures))
    print(f"   {len(checks)} checks passed", flush=True)


def check_all(env: dict[str, str]) -> None:
    """The tool, then the landing page and each old name, if box.env has them."""
    tool, site, moved = domains(env)
    check(f"https://{tool}")
    if site:
        check(f"https://{site}", SITE_CHECKS)
    for old in moved:
        check(f"https://{old}", MOVED_CHECKS)


def show_reports(domain: str, path: Path | None = None) -> None:
    """Print what readers have sent, newest last, each with the URL that brings the
    page back: the seed regenerates it down to the numbers."""
    path = path or STATE / "reports.jsonl"
    if not path.exists():
        print(f"no reports yet ({path})", flush=True)
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        report = json.loads(line)
        question = f" Q{report['question']}" if report.get("question") else ""
        print(f"\n{report['at']}{question}\n   {report['text']}", flush=True)
        print(
            f"   https://{domain}/{report['doc']}?seed={report['seed']}",
            flush=True,
        )


# ── who is using it ───────────────────────────────────────────────────────────

ACCESS_LOG = Path("/var/log/nginx/pit.log")  # the `pit` format in nginx.conf.template
SAST = timezone(timedelta(hours=2), "SAST")  # the log is UTC; the readers are not

# What a request was, by its path's first segment. Static files and health checks are
# left out: a page brings its own CSS and fonts, so counting them counts nothing new.
KINDS = {
    "paper": "paper",
    "sheet": "sheet",
    "print": "print",
    "classset": "class set",
    "api": "api",
    "report": "report",
    "home": "front page",
    "help": "help",
    "teachers": "teachers",
    "me": "my page",
    "settings": "settings",
}
PROBE = "probe"  # a path the site has never had: someone scanning for a weakness
_UNCOUNTED = ("/static/", "/healthz", "/robots.txt", "/favicon")
_BOTS = (
    "bot",
    "crawl",
    "spider",
    "facebookexternalhit",
    "whatsapp",
    "preview",
    "pit-check",  # `box.py check`: the box asking itself, after every deploy
    "iphone os 13_2_3 ",  # a 2019 iPhone's name, worn by scanners of the front page
)
# Meta's link checkers and the data centres, kept as data: see the file's own notes.
NETWORKS = HERE / "networks.toml"


class Networks(NamedTuple):
    meta: tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]
    cloud: dict[ipaddress.IPv4Network | ipaddress.IPv6Network, str]


def load_networks(path: Path = NETWORKS) -> Networks:
    """Read *path*; a block that isn't one names itself and the file."""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    try:
        return Networks(
            meta=tuple(ipaddress.ip_network(n) for n in data["meta"]["networks"]),
            cloud={ipaddress.ip_network(n): name for n, name in data["cloud"].items()},
        )
    except (KeyError, ValueError) as e:
        raise BadNetworks(f"{path}: {e}") from e


# A visitor is an address that opened a question or a paper. The landing page's script
# fetches its sample question, the tool's loads the paper, and a handed-out link goes
# straight to one; scanners only ever ask for /, /help, or paths the site never had.
OPENED = {"paper", "sheet", "print", "class set", "front page"}
_FRONT_PAGE = re.compile(r"/home/?|/home/paper/[\w-]+")  # demo/app.py's two routes


class LogLine(NamedTuple):
    at: datetime
    address: str
    host: str
    method: str
    uri: str
    status: int
    secs: float
    agent: str


def parse_log_line(line: str) -> LogLine | None:
    """One line of the `pit` format, or None for a line in some other format."""
    fields = line.rstrip("\n").split("\t")
    if len(fields) != 9:
        return None
    at, address, host, method, uri, status, _bytes, secs, agent = fields
    try:
        return LogLine(
            datetime.fromisoformat(at), address, host, method, uri,
            int(status), float(secs), agent,
        )  # fmt: skip
    except ValueError:
        return None


def kind_of(line: LogLine, site: str) -> str | None:
    path = line.uri.split("?", 1)[0]
    # scanners probing the port send garbage nginx can't parse as a request at all
    if not path.startswith("/") or path.startswith(_UNCOUNTED):
        return None
    if path == "/":
        kind = "landing page" if line.host == site else "tool"
    else:
        kind = KINDS.get(path.strip("/").split("/", 1)[0], PROBE)
    # the front page has two paths of its own; scanners try /home/.env and the like
    if kind == "front page" and not _FRONT_PAGE.fullmatch(path):
        kind = PROBE
    # A redirect (www., http://, a tool path asked of the landing host) is followed by
    # the request it points to, which is the one counted. A probe is one either way.
    if kind != PROBE and 300 <= line.status < 400 and line.status != 304:
        return None
    return kind


def _percentile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))]


def summarise(
    lines: Iterable[str],
    *,
    since: datetime,
    site: str = "",
    networks: Networks | None = None,
) -> str:
    """What the log says since *since*: visitors, pages by kind, how fast, how full."""
    nets = networks or load_networks()
    logged = [
        (line, kind)
        for line in filter(None, map(parse_log_line, lines))
        if line.at >= since and (kind := kind_of(line, site))
    ]
    seen = [(line, kind) for line, kind in logged if kind != PROBE]
    people = [(line, kind) for line, kind in seen if not _is_bot(line, nets)]
    opened = {line.address for line, kind in people if kind in OPENED}
    clouds = {address: name for address in opened if (name := _cloud(address, nets))}
    out = [
        f"since {since.astimezone(SAST):%Y-%m-%d %H:%M %Z}",
        f"  {len(opened) - len(clouds)} visitors opened a question or a paper",
    ]
    for tag, came in sorted(_tagged(people).items()):
        out.append(
            f"  came by ?from={tag}: {len(came)} addresses, "
            f"{len(came & opened)} opened a question or a paper"
        )
    if clouds:
        names = sorted(set(clouds.values()))
        counts = ", ".join(f"{n} {list(clouds.values()).count(n)}" for n in names)
        out.append(f"  + {len(clouds)} from data centres, likely automated: {counts}")
    out += [
        f"  {len(people)} requests from {len({line.address for line, _ in people})} "
        f"addresses (plus {len(seen) - len(people)} from bots, link previews and our "
        "own checks)",
        f"  left out: {len(logged) - len(seen)} probes for paths the site doesn't have",
    ]
    if not people:
        return "\n".join(out)
    out.append(f"\n  {'kind':<14}{'count':>7}{'median':>9}{'95%':>8}{'slowest':>9}")
    by_kind: dict[str, list[float]] = {}
    for line, kind in people:
        by_kind.setdefault(kind, []).append(line.secs)
    for kind, secs in sorted(by_kind.items(), key=lambda kv: -len(kv[1])):
        out.append(
            f"  {kind:<14}{len(secs):>7}{_percentile(secs, 0.5):>8.2f}s"
            f"{_percentile(secs, 0.95):>7.2f}s{max(secs):>8.2f}s"
        )
    minutes: dict[str, int] = {}
    for line, _ in seen:
        minute = f"{line.at.astimezone(SAST):%Y-%m-%d %H:%M}"
        minutes[minute] = minutes.get(minute, 0) + 1
    busiest = max(minutes, key=minutes.__getitem__)
    out.append(f"\n  busiest minute: {busiest}, {minutes[busiest]} requests")
    statuses = [line.status for line, _ in seen]
    out.append(
        f"  turned away: {statuses.count(503)} busy (503), "
        f"{statuses.count(429)} too fast (429); "
        f"errors: {sum(500 <= s < 600 and s != 503 for s in statuses)} (5xx)"
    )
    return "\n".join(out)


# A link we hand out (a newsletter's, say) carries ?from=<tag>. Only short plain tags
# count, so a scanner's junk in the query never becomes a line of the report.
_TAG = re.compile(r"[a-z0-9-]{1,32}")


def _tagged(people: list[tuple[LogLine, str]]) -> dict[str, set[str]]:
    """Each tag a reader's request carried, and the addresses that carried it."""
    came: dict[str, set[str]] = {}
    for line, _ in people:
        query = line.uri.partition("?")[2]
        for tag in urllib.parse.parse_qs(query).get("from", []):
            if _TAG.fullmatch(tag):
                came.setdefault(tag, set()).add(line.address)
    return came


def _is_bot(line: LogLine, nets: Networks) -> bool:
    agent = line.agent.lower()
    if any(word in agent for word in _BOTS):
        return True
    try:
        address = ipaddress.ip_address(line.address)
    except ValueError:
        return False
    return any(address in net for net in nets.meta)


def _cloud(address: str, nets: Networks) -> str | None:
    """Whose data centre *address* is in, or None for anyone else."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return None
    return next((name for net, name in nets.cloud.items() if ip in net), None)


def read_access_log(
    path: Path = ACCESS_LOG, since: datetime | None = None
) -> Iterator[str]:
    """The log and its rotated days, oldest first: pit.log.1 as it is, pit.log.2.gz
    and older compressed. A rotated file last written before *since* is skipped."""
    days = {
        int(n): p
        for p in path.parent.glob(path.name + ".*")
        if (n := p.name[len(path.name) + 1 :].removesuffix(".gz")).isdigit()
    }
    rotated = [days[n] for n in sorted(days, reverse=True)]
    for older in (*rotated, path):
        if not older.exists():
            continue
        written = datetime.fromtimestamp(older.stat().st_mtime, timezone.utc)
        if since and older != path and written < since:
            continue
        opener = gzip.open if older.suffix == ".gz" else open
        with opener(older, "rt", encoding="utf-8", errors="replace") as f:
            yield from f


def show_stats(env: dict[str, str], hours: float) -> None:
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    _, site, _ = domains(env)
    print(summarise(read_access_log(since=since), since=since, site=site), flush=True)


def wait_for_local_health(seconds: int = 60, *, port: int = PORT) -> None:
    """Give the restarted service time to import sympy and bind its port."""
    get = _fetch(f"http://127.0.0.1:{port}")
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            if get("/healthz")[0] == 200:
                return
        except Exception:  # noqa: BLE001 — not up yet; keep waiting
            pass
        time.sleep(1)
    raise CheckFailed(
        f"port {port} did not answer /healthz within {seconds}s — see: "
        f"sudo journalctl -u {SERVICE if port == PORT else STANDBY} -n 50"
    )


# ── the steps ─────────────────────────────────────────────────────────────────


# The error pages both vhosts include (deploy/nginx-errors.conf names these paths).
# Not under the home directory, which nginx's user can't read, and not in conf.d,
# which nginx would read on its own outside any server.
ERROR_PAGES = Path("/etc/nginx/pit")
ERROR_SNIPPET = ERROR_PAGES / "nginx-errors.conf"  # the same name as in the repo


def install_error_pages() -> None:
    """Copy the error-page snippet and its pages to where nginx-errors.conf says."""
    run(["install", "-d", "-m", "755", str(ERROR_PAGES / "errors")], sudo=True)
    snippet = [str(HERE / ERROR_SNIPPET.name), str(ERROR_SNIPPET)]
    run(["install", "-m", "644", *snippet], sudo=True)
    pages = sorted(str(page) for page in (HERE / "errors").glob("*.html"))
    run(["install", "-m", "644", *pages, str(ERROR_PAGES / "errors")], sudo=True)


# The vhost for names that aren't ours. Not "default": install_vhost removes that one.
CATCH_ALL = "catch-all"


def install_vhost(domain: str, template: str, **more: str) -> None:
    site = Path("/etc/nginx/sites-available") / domain
    write_root_file(site, render(HERE / template, domain, **more))
    run(["ln", "-sf", str(site), f"/etc/nginx/sites-enabled/{domain}"], sudo=True)
    run(["rm", "-f", "/etc/nginx/sites-enabled/default"], sudo=True)
    run(["nginx", "-t"], sudo=True)


def obtain_certificate(domain: str, email: str, also: tuple[str, ...] = ()) -> None:
    """Fetch the certificate over the ACME challenge path, leaving nginx config alone.

    ``certbot --nginx`` would rewrite the vhost in place; ``certonly --webroot`` only
    writes files under /etc/letsencrypt, so the rendered vhost stays the one in git.
    certbot.timer renews from here on, and the deploy hook reloads nginx when it does.
    *also* adds names to the same certificate (``www.`` beside the bare domain); it is
    filed under *domain*.
    """
    live = Path("/etc/letsencrypt/live") / domain / "fullchain.pem"
    if subprocess.run(["sudo", "test", "-f", str(live)]).returncode == 0:
        print(f"   certificate for {domain} already present", flush=True)
        return
    run(["mkdir", "-p", str(WEBROOT)], sudo=True)
    names = (domain, *also)
    install_vhost(domain, "nginx-acme.conf.template", NAMES=" ".join(names))
    run(["systemctl", "enable", "--now", "nginx"], sudo=True)
    run(["systemctl", "reload", "nginx"], sudo=True)
    run(
        [
            "certbot", "certonly", "--webroot", "-w", str(WEBROOT),
            *(arg for name in names for arg in ("-d", name)),
            "--cert-name", domain, "--non-interactive", "--agree-tos", "-m", email,
            "--deploy-hook", "systemctl reload nginx",
        ],
        sudo=True,
    )  # fmt: skip


class UnitTemplateChanged(ValueError):
    """The site's unit no longer has a line the standby's unit is made by changing."""


# What makes the standby's unit out of the site's: its own port, one worker (it serves
# for the half minute of a restart, on a 2 GiB box that also holds the site), a smaller
# share of memory, and no [Install], so it never starts at boot.
_STANDBY_CHANGES = (
    ("Description=problem-instantiation-tool demo site (uvicorn)",
     "Description=problem-instantiation-tool demo site, standby during a restart"),
    (f"--port {PORT} --workers 2", f"--port {STANDBY_PORT} --workers 1"),
    ("MemoryHigh=1200M", "MemoryHigh=500M"),
    ("MemoryMax=1500M", "MemoryMax=700M"),
    ("[Install]\nWantedBy=multi-user.target\n", ""),
)  # fmt: skip


def standby_unit(site_unit: str) -> str:
    """The standby's unit file, made from the site's so the two never drift apart."""
    for old, new in _STANDBY_CHANGES:
        if site_unit.count(old) != 1:
            raise UnitTemplateChanged(f"{SERVICE}.service: expected {old!r} once")
        site_unit = site_unit.replace(old, new)
    return site_unit


def install_service() -> None:
    """Install the units and restart the site with no gap: the standby comes up on the
    new code first and takes the requests while the site restarts, then stops.

    If the site doesn't come back, the standby is left serving and the error says so.
    """
    unit = (HERE / f"{SERVICE}.service").read_text(encoding="utf-8")
    write_root_file(Path(f"/etc/systemd/system/{SERVICE}.service"), unit)
    write_root_file(Path(f"/etc/systemd/system/{STANDBY}.service"), standby_unit(unit))
    run(["systemctl", "daemon-reload"], sudo=True)
    run(["systemctl", "enable", SERVICE], sudo=True)
    run(["systemctl", "restart", STANDBY], sudo=True)
    wait_for_local_health(port=STANDBY_PORT)
    run(["systemctl", "restart", SERVICE], sudo=True)
    try:
        wait_for_local_health()
    except CheckFailed as e:
        raise CheckFailed(
            f"{e}\n   the standby ({STANDBY}, port {STANDBY_PORT}) is still serving the"
            f" site; once {SERVICE} is back: sudo systemctl stop {STANDBY}"
        ) from e
    run(["systemctl", "stop", STANDBY], sudo=True)


def install_auto_reboot() -> None:
    write_root_file(
        AUTO_REBOOT, (HERE / "apt-auto-reboot.conf").read_text(encoding="utf-8")
    )
    run(["apt-config", "dump"], capture=True)  # a syntax slip fails here, not at 23:30


def ensure_swap() -> None:
    """A swap file, on now and at every boot; a box that has one is left alone."""
    active = run(["swapon", "--show=NAME", "--noheadings"], capture=True).split()
    if str(SWAPFILE) not in active:
        if subprocess.run(["test", "-f", str(SWAPFILE)]).returncode:
            run(["fallocate", "-l", SWAP_SIZE, str(SWAPFILE)], sudo=True)
            run(["chmod", "600", str(SWAPFILE)], sudo=True)
            run(["mkswap", str(SWAPFILE)], sudo=True)
        run(["swapon", str(SWAPFILE)], sudo=True)
    fstab = FSTAB.read_text(encoding="utf-8")
    if not any(line.split()[:1] == [str(SWAPFILE)] for line in fstab.splitlines()):
        write_root_file(FSTAB, fstab + f"{SWAPFILE} none swap sw 0 0\n")
    write_root_file(SWAPPINESS, "vm.swappiness = 10\n")
    run(["sysctl", "-p", str(SWAPPINESS)], sudo=True)


def head() -> str:
    return run(["git", "rev-parse", "HEAD"], capture=True).strip()


def restart_as_the_pulled_version() -> None:  # pragma: no cover — replaces the process
    """Hand over to the box.py that was just pulled.

    Python read this file at startup, so a pull that changes the deploy — what CHECKS
    demands, which files the vhost is rendered from — would otherwise be applied by the
    version that preceded it. Re-exec so an update is always carried out by the code it
    is delivering.
    """
    print("   deploy changed in that pull; running the new one", flush=True)
    sys.stdout.flush()
    os.execv(
        sys.executable, [sys.executable, str(HERE / "box.py"), "update", "--pulled"]
    )


def update(env: dict[str, str], *, pull: bool = True) -> None:
    domain, site, moved = domains(env)
    if pull:
        say("pull")
        before = head()
        run(["git", "pull", "--ff-only"])
        if head() != before:
            restart_as_the_pulled_version()
    run(["git", "log", "--oneline", "-1"])

    say("python deps (locked, without the test tools)")
    run(["uv", "sync", "--frozen", "--no-dev"])

    say("KaTeX (Deno fetches the pinned katex once, so no visitor waits for it)")
    run(
        [
            ".venv/bin/python",
            "-c",
            "from content.renderers.katex_static import prerender_body;"
            " prerender_body('$x$')",
        ]
    )

    say("system (a reboot at night when an update needs one; swap)")
    install_auto_reboot()
    ensure_swap()

    say("certificates (any name new to box.env gets one; the rest are already there)")
    email = setting(env, "PIT_EMAIL")
    obtain_certificate(domain, email)
    if site:
        obtain_certificate(site, email, also=(f"www.{site}",))
    for old in moved:
        obtain_certificate(old, email)

    # Order matters: the tool's vhost declares the rate-limit zones the others use, and
    # nginx refuses a zone declared twice. A name the tool has moved off still has the
    # whole tool vhost until its redirect replaces it, so the redirects go first.
    say("nginx")
    install_error_pages()  # before the first `nginx -t` of a vhost that includes them
    for old in moved:
        install_vhost(old, "nginx-moved.conf.template", TOOL=domain)
    install_vhost(domain, "nginx.conf.template")
    if site:
        install_vhost(site, "nginx-site.conf.template")
    install_vhost(CATCH_ALL, "nginx-catch-all.conf.template")
    run(["systemctl", "reload", "nginx"], sudo=True)

    say("site service (a standby serves while it restarts)")
    install_service()

    check_all(env)


def setup(env: dict[str, str]) -> None:
    # an update fetches any certificate box.env's names don't have yet, so a fresh box
    # is an update that doesn't pull
    domain = setting(env, "PIT_DOMAIN")
    update(env, pull=False)
    print(f"\nlive: https://{domain}/", flush=True)
    print("updates: python3 deploy/box.py update", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("setup", help="fresh box: certificate, vhost, service, check")
    updater = sub.add_parser("update", help="pull main and re-apply everything")
    updater.add_argument(
        "--pulled",
        action="store_true",
        help="skip the pull: this process is the one it handed over to",
    )
    checker = sub.add_parser("check", help="is the site serving?")
    checker.add_argument("base", nargs="?", help="default: https://$PIT_DOMAIN")
    sub.add_parser("reports", help="what readers have said about a page")
    stats = sub.add_parser("stats", help="who used it lately, and how fast it was")
    stats.add_argument("--hours", type=float, default=24, help="default: 24")
    args = parser.parse_args(argv)

    try:
        if args.command == "check" and args.base:
            check(args.base.rstrip("/"))
        elif args.command == "check":
            check_all(load_env())
        elif args.command == "reports":
            show_reports(setting(load_env(), "PIT_DOMAIN"))
        elif args.command == "stats":
            show_stats(load_env(), args.hours)
        elif args.command == "setup":
            setup(load_env())
        else:
            update(load_env(), pull=not args.pulled)
    except DeployError as error:
        print(f"\n{type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
