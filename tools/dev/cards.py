"""
Cards (issues on pit's local Forgejo) for the birds: which are ready, claiming
one without a race, and a PR's review comments.

    uv run python tools/dev/cards.py ready [--as LOGIN]       # number and title
    uv run python tools/dev/cards.py claim N --as LOGIN       # exit 1 on a loss
    uv run python tools/dev/cards.py reviews N [--as LOGIN]   # bodies + inline
    uv run python tools/dev/cards.py graph [--out SVG]        # the card DAG

Ready: open, no assignee, no "claimed by" comment, and every dependency (the
issue's blockers, /issues/N/dependencies) closed.

Claim: post "claimed by LOGIN; branch card-N", re-read the comments, and the
earliest claim wins (created_at, then the lower comment id on a tie). Only the
winner assigns itself; a loser posts "yielding to WINNER" and exits non-zero.

Reviews: each review's state and body, then its inline comments with path and
line (`tea pr N` shows neither).

Graph: every card (open and closed) as a node coloured by state (done, in
progress = claimed or assigned, ready, blocked), an arrow from each dependency
to its dependant, and the merged PR that closed a card (head branch card-N or
"Closes #N" in its body). Graphviz DOT rendered with `dot -Tsvg` to
var/cards/graph.svg unless --out; prints the path.

Everything goes through `tea api -l LOGIN` (no LOGIN: tea's default login), and
prints one line per thing, nothing else.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

REPO = "sitrosi/pit"
PAGE = 50  # Forgejo's largest page
CLAIM = "claimed by "
GRAPH_OUT = Path(__file__).resolve().parents[2] / "var" / "cards" / "graph.svg"
PRE_CARD_PRS = {3}  # merged on branch card-1 before cards existed
TITLE_MAX = 40
COLOURS = {  # state -> fill
    "done": "#d9d9d9",
    "in progress": "#ffd37a",
    "ready": "#9fe09f",
    "blocked": "#f4a6a6",
}

# (method, path under /api/v1, JSON body or None) -> parsed JSON
Api = Callable[[str, str, dict | None], Any]


class TeaError(RuntimeError):
    """`tea api` failed, or Forgejo answered with an error status."""


class UsageError(ValueError):
    """cards.py was called with arguments it doesn't take."""


class NotOpenError(RuntimeError):
    """The card to claim is closed."""


class ClaimLostError(RuntimeError):
    """Another bird's claim on the card came first; this one yielded."""


class DotError(RuntimeError):
    """Graphviz `dot` is missing, or it failed to render the graph."""


def tea_api(login: str | None) -> Api:
    """An Api that shells out to `tea api`, as LOGIN if given."""

    def call(method: str, path: str, body: dict | None = None) -> Any:
        cmd = ["tea", "api", "-i", "-X", method]
        if login:
            cmd += ["-l", login]
        if body is not None:
            cmd += ["-d", json.dumps(body)]
        cmd.append(path)
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True)
        except FileNotFoundError as e:
            raise TeaError("tea is not on PATH") from e
        status = proc.stderr.split("\n", 1)[0].split()  # -i: "HTTP/1.1 200 OK"
        code = int(status[1]) if len(status) > 1 and status[1].isdigit() else None
        if proc.returncode or code is None or code >= 400:
            detail = proc.stdout.strip() or proc.stderr.strip()
            raise TeaError(f"{method} {path}: {code or 'no status'}: {detail[:300]}")
        return json.loads(proc.stdout) if proc.stdout.strip() else None

    return call


def _paged(api: Api, path: str) -> list[dict]:
    sep = "&" if "?" in path else "?"
    out: list[dict] = []
    page = 1
    while True:
        got = api("GET", f"{path}{sep}limit={PAGE}&page={page}", None) or []
        out += got
        if len(got) < PAGE:
            return out
        page += 1


def _issue(n: int) -> str:
    return f"/repos/{REPO}/issues/{n}"


def _claims(comments: list[dict]) -> list[dict]:
    """Claim comments, earliest first (created_at, then comment id)."""
    claims = [c for c in comments if c["body"].lower().startswith(CLAIM)]
    return sorted(
        claims, key=lambda c: (datetime.fromisoformat(c["created_at"]), c["id"])
    )


def _taken(api: Api, issue: dict) -> bool:
    """Assigned, or carrying a claim comment (read only if it has comments)."""
    if issue.get("assignees"):
        return True
    n = issue["number"]
    return bool(
        issue.get("comments") and _claims(api("GET", f"{_issue(n)}/comments", None))
    )


def ready(api: Api) -> list[tuple[int, str]]:
    """(number, title) of every ready card, lowest number first."""
    out = []
    for issue in _paged(api, f"/repos/{REPO}/issues?state=open&type=issues"):
        if issue.get("pull_request") or _taken(api, issue):
            continue
        n = issue["number"]
        blockers = _paged(api, f"{_issue(n)}/dependencies")
        if any(b["state"] != "closed" for b in blockers):
            continue
        out.append((n, issue["title"]))
    return sorted(out)


def claim(api: Api, n: int, login: str) -> str:
    """Claim card N as LOGIN; returns the line to print. Raises ClaimLostError
    (after posting "yielding to WINNER") if an earlier claim exists."""
    issue = api("GET", _issue(n), None)
    if issue["state"] != "open":
        raise NotOpenError(f"#{n} is {issue['state']}")
    body = f"{CLAIM}{login}; branch card-{n}"
    api("POST", f"{_issue(n)}/comments", {"body": body})
    claims = _claims(api("GET", f"{_issue(n)}/comments", None))
    if not claims:
        raise TeaError(f"#{n}: the claim comment posted but isn't listed")
    winner = claims[0]["user"]["login"]
    if winner != login:
        api("POST", f"{_issue(n)}/comments", {"body": f"yielding to {winner}"})
        raise ClaimLostError(f"#{n}: {winner} claimed it first; yielded")
    api("PATCH", _issue(n), {"assignees": [login]})
    return f"#{n} claimed by {login}, assigned"


def reviews(api: Api, n: int) -> list[str]:
    """One block per review: state, author and body, then each inline comment
    as path:line and its body."""
    lines = []
    for r in _paged(api, f"/repos/{REPO}/pulls/{n}/reviews"):
        body = r.get("body", "").strip()
        head = f"review {r['id']} {r['state']} by {r['user']['login']}"
        lines.append(f"{head}: {body}" if body else head)
        if not r.get("comments_count"):
            continue
        path = f"/repos/{REPO}/pulls/{n}/reviews/{r['id']}/comments"
        for c in api("GET", path, None) or []:
            line = c.get("position") or c.get("original_position") or "?"
            text = c["body"].strip().replace("\n", "\n    ")
            lines.append(f"  {c['path']}:{line} {c['user']['login']}: {text}")
    return lines


def _short(title: str) -> str:
    return title if len(title) <= TITLE_MAX else title[: TITLE_MAX - 1] + "…"


def _quote(text: str) -> str:
    """A DOT string: backslashes and quotes escaped, newlines as DOT's \\n."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    return '"' + escaped.replace("\n", "\\n") + '"'


def _closing_prs(api: Api, cards: set[int]) -> dict[int, list[int]]:
    """Card -> the merged PRs that closed it, by head branch card-N or a
    "Closes #N" in the body; PRs that predate cards are skipped."""
    out: dict[int, list[int]] = {}
    for pr in _paged(api, f"/repos/{REPO}/pulls?state=all"):
        if not pr.get("merged") or pr["number"] in PRE_CARD_PRS:
            continue
        found = set(re.findall(r"(?i)\bcloses #(\d+)", pr.get("body") or ""))
        if m := re.fullmatch(r"card-(\d+)", pr["head"]["ref"]):
            found.add(m[1])
        for n in sorted(int(f) for f in found if int(f) in cards):
            out.setdefault(n, []).append(pr["number"])
    return out


def graph_dot(api: Api) -> str:
    """The card DAG as Graphviz DOT: one node per card coloured by state, an
    edge from each dependency to its dependant, and closing PRs as a second
    label line."""
    issues = _paged(api, f"/repos/{REPO}/issues?state=all&type=issues")
    issues = sorted(
        (i for i in issues if not i.get("pull_request")), key=lambda i: i["number"]
    )
    numbers = {i["number"] for i in issues}
    prs = _closing_prs(api, numbers)
    nodes, edges = [], []
    for issue in issues:
        n = issue["number"]
        blockers = _paged(api, f"{_issue(n)}/dependencies")
        if issue["state"] == "closed":
            state = "done"
        elif _taken(api, issue):
            state = "in progress"
        elif any(b["state"] != "closed" for b in blockers):
            state = "blocked"
        else:
            state = "ready"
        label = f"#{n} {_short(issue['title'])}"
        if prs.get(n):
            label += "\n" + ", ".join(f"PR #{p}" for p in prs[n])
        nodes.append(
            f"  c{n} [label={_quote(label)}, fillcolor={_quote(COLOURS[state])},"
            f" tooltip={_quote(state)}];"
        )
        edges += [f"  c{b['number']} -> c{n};" for b in blockers]
    legend = [
        f"    l{i} [label={_quote(state)}, fillcolor={_quote(colour)}];"
        for i, (state, colour) in enumerate(COLOURS.items())
    ]
    return "\n".join(
        [
            "digraph cards {",
            "  rankdir=LR;",
            '  node [shape=box, style="rounded,filled", fontname="sans-serif"];',
            "  subgraph cluster_legend {",
            '    label="state"; fontname="sans-serif";',
            *legend,
            "  }",
            *nodes,
            *edges,
            "}",
            "",
        ]
    )


def render(dot: str, out: Path) -> Path:
    """Render DOT to an SVG at OUT with Graphviz; raises DotError."""
    exe = shutil.which("dot")
    if not exe:
        raise DotError("Graphviz `dot` is not on PATH (apt install graphviz)")
    out.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [exe, "-Tsvg", "-o", str(out)], input=dot, capture_output=True, text=True
    )
    if proc.returncode:
        raise DotError(f"dot exited {proc.returncode}: {proc.stderr.strip()[:300]}")
    return out


def main(argv: list[str] | None = None, api: Api | None = None) -> int:
    ap = argparse.ArgumentParser(prog="cards.py", description=__doc__.split("\n")[1])
    ap.add_argument("cmd", choices=["ready", "claim", "reviews", "graph"])
    ap.add_argument("n", nargs="?", type=int, help="card (claim) or PR (reviews)")
    ap.add_argument("--as", dest="login", help="tea login to act as")
    ap.add_argument("--out", type=Path, default=GRAPH_OUT, help="graph: SVG path")
    a = ap.parse_args(argv)
    if a.cmd in ("claim", "reviews") and a.n is None:
        raise UsageError(f"{a.cmd} needs a number")
    if a.cmd == "claim" and not a.login:
        raise UsageError("claim needs --as LOGIN")
    api = api or tea_api(a.login)
    if a.cmd == "ready":
        for n, title in ready(api):
            print(f"#{n} {title}")
    elif a.cmd == "claim":
        try:
            print(claim(api, a.n, a.login))
        except ClaimLostError as e:
            print(e, file=sys.stderr)
            return 1
    elif a.cmd == "graph":
        print(render(graph_dot(api), a.out))
    else:
        for line in reviews(api, a.n) or [f"PR #{a.n}: no reviews"]:
            print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
