"""Bring the demo box up to this checkout of the repo, and check that it serves.

``bootstrap.sh`` installs uv and Deno on a fresh box, because that has to happen before
any of this can run; everything that makes a decision lives here. The module is
stdlib-only, so the box's own ``python3`` runs it with nothing installed, and the
checks it performs are the ones ``tests/test_deploy_check.py`` runs against the app.

    python3 deploy/box.py setup     # once, on a fresh box: certificate, vhost, service
    python3 deploy/box.py update    # pull main and re-apply everything
    python3 deploy/box.py check     # is the live site serving?
    python3 deploy/box.py reports   # what readers have said about a page

Settings come from ``deploy/box.env`` (untracked; see box.env.example).
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SERVICE = "pit-demo"
PORT = 8000
WEBROOT = Path("/var/www/certbot")  # certbot's ACME challenge directory
STATE = Path("/var/lib") / SERVICE  # systemd's StateDirectory= for the service

# What "serving" means, as (path, status, text the body must contain). A paper exercises
# the whole path: sympy, the renderers, and the Deno KaTeX pass.
CHECKS = (
    ("/healthz", 200, "ok"),
    ("/", 200, 'data-doc="paper/2025_mj_p1"'),  # the menu was built
    ("/robots.txt", 200, "Disallow: /"),
    ("/paper/2025_mj_p1?seed=7", 200, "katex"),
    ("/sheet/linear_balance?seed=7", 200, "pit-report"),  # the report form is on
    ("/classset/sheet/linear_balance?seed=7", 200, "Student #0007"),
    ("/print/paper/2025_mj_p1?seed=7&count=2&copy=memo", 200, "Paper #0008"),
    ("/sheet/nope?seed=1", 404, "no sheet"),
    # The API is reachable and shut: 401 says it is wired and wants a token, and needs
    # no secret to check. 503 here would mean PIT_API_TOKENS never reached the service.
    ("/api/problems", 401, "Bearer"),
)


class DeployError(RuntimeError):
    """The box is not in a state this script can carry on from."""


class MissingSetting(DeployError):
    """A value the deploy needs is absent from deploy/box.env."""


class CommandFailed(DeployError):
    """A command the deploy ran returned non-zero."""


class MissingCertificate(DeployError):
    """The real vhost names certificate files that do not exist yet."""


class CheckFailed(DeployError):
    """The site answered, but not the way it should."""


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


def render(template: Path, domain: str) -> str:
    """Substitute ``${PIT_DOMAIN}`` only, leaving nginx's own ``$variables`` alone."""
    return template.read_text(encoding="utf-8").replace("${PIT_DOMAIN}", domain)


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


def failing_checks(get: Callable[[str], tuple[int, str]]) -> list[str]:
    """Every check in CHECKS that *get* does not satisfy, described."""
    failures = []
    for path, want_status, needle in CHECKS:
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


def check(base: str) -> None:
    say(f"checking {base}")
    failures = failing_checks(_fetch(base))
    if failures:
        raise CheckFailed(f"{base} is not serving:\n  " + "\n  ".join(failures))
    print(f"   {len(CHECKS)} checks passed", flush=True)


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


def wait_for_local_health(seconds: int = 60) -> None:
    """Give the restarted service time to import sympy and bind its port."""
    get = _fetch(f"http://127.0.0.1:{PORT}")
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            if get("/healthz")[0] == 200:
                return
        except Exception:  # noqa: BLE001 — not up yet; keep waiting
            pass
        time.sleep(1)
    raise CheckFailed(
        f"{SERVICE} did not answer /healthz within {seconds}s — "
        f"see: sudo journalctl -u {SERVICE} -n 50"
    )


# ── the steps ─────────────────────────────────────────────────────────────────


def install_vhost(domain: str, template: str) -> None:
    site = Path("/etc/nginx/sites-available") / domain
    write_root_file(site, render(HERE / template, domain))
    run(["ln", "-sf", str(site), f"/etc/nginx/sites-enabled/{domain}"], sudo=True)
    run(["rm", "-f", "/etc/nginx/sites-enabled/default"], sudo=True)
    run(["nginx", "-t"], sudo=True)


def obtain_certificate(domain: str, email: str) -> None:
    """Fetch the certificate over the ACME challenge path, leaving nginx config alone.

    ``certbot --nginx`` would rewrite the vhost in place; ``certonly --webroot`` only
    writes files under /etc/letsencrypt, so the rendered vhost stays the one in git.
    certbot.timer renews from here on, and the deploy hook reloads nginx when it does.
    """
    live = Path("/etc/letsencrypt/live") / domain / "fullchain.pem"
    if subprocess.run(["sudo", "test", "-f", str(live)]).returncode == 0:
        print(f"   certificate for {domain} already present", flush=True)
        return
    run(["mkdir", "-p", str(WEBROOT)], sudo=True)
    install_vhost(domain, "nginx-acme.conf.template")
    run(["systemctl", "enable", "--now", "nginx"], sudo=True)
    run(["systemctl", "reload", "nginx"], sudo=True)
    run(
        [
            "certbot", "certonly", "--webroot", "-w", str(WEBROOT),
            "-d", domain, "--non-interactive", "--agree-tos", "-m", email,
            "--deploy-hook", "systemctl reload nginx",
        ],
        sudo=True,
    )  # fmt: skip


def install_service() -> None:
    write_root_file(
        Path(f"/etc/systemd/system/{SERVICE}.service"),
        (HERE / f"{SERVICE}.service").read_text(encoding="utf-8"),
    )
    run(["systemctl", "daemon-reload"], sudo=True)
    run(["systemctl", "enable", SERVICE], sudo=True)
    run(["systemctl", "restart", SERVICE], sudo=True)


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
    domain = setting(env, "PIT_DOMAIN")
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

    say("nginx")
    if subprocess.run(
        ["sudo", "test", "-f", f"/etc/letsencrypt/live/{domain}/fullchain.pem"]
    ).returncode:
        raise MissingCertificate(
            f"no certificate for {domain} yet — run `python3 deploy/box.py setup` first"
        )
    install_vhost(domain, "nginx.conf.template")
    run(["systemctl", "reload", "nginx"], sudo=True)

    say("site service")
    install_service()
    wait_for_local_health()

    check(f"https://{domain}")


def setup(env: dict[str, str]) -> None:
    domain, email = setting(env, "PIT_DOMAIN"), setting(env, "PIT_EMAIL")
    say(f"certificate for {domain}")
    obtain_certificate(domain, email)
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
    args = parser.parse_args(argv)

    try:
        if args.command == "check" and args.base:
            check(args.base.rstrip("/"))
        elif args.command == "check":
            check(f"https://{setting(load_env(), 'PIT_DOMAIN')}")
        elif args.command == "reports":
            show_reports(setting(load_env(), "PIT_DOMAIN"))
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
