"""
Where a session's turns went: its tool calls, by kind of work, per commit — to see
how much is mechanical (lint, registration, tests, snapshots, screenshots, commits)
and so whether a tool would pay off, and afterwards whether it did.

    uv run python tools/dev/turns.py                      # latest session, last 7 days
    uv run python tools/dev/turns.py --since 2026-10-17 -v
    uv run python tools/dev/turns.py ~/.claude/projects/<dir>/<session>.jsonl

The kinds are a heuristic on the command text; read shares as about ±5 points.
"""

import argparse
import collections
import datetime as dt
import json
import re
import subprocess
from pathlib import Path

REG = (
    "worksheets/generate.py",
    "content/scope_predicates.py",
    "content/scope/",
    "worksheets/paper.py",
    "test_compound_characterization",
    "test_audit_hand_marks",
    "audit_hand_marks.py",
    "snapshots",
    "next-deploy",
)
MECH = {
    "registration",
    "lint",
    "test",
    "snapshot",
    "render-check",
    "coverage",
    "commit",
    "server",
    "memory",
}


def labels(name, inp):
    if name == "Read":
        p = inp.get("file_path", "")
        return {"registration"} if any(r in p for r in REG) else {"read"}
    if name in ("Edit", "Write"):
        p = inp.get("file_path", "")
        if "/memory/" in p:
            return {"memory"}
        if any(r in p for r in REG):
            return {"registration"}
        if "/tests/" in p:
            return {"design:tests"}
        if "scratchpad" in p:
            return {"experiment"}
        return {"design:code"}
    if name in ("Grep", "Glob"):
        return {"read"}
    if name != "Bash":
        return {"other"}
    c = inp.get("command", "")
    out = set()
    if "ruff" in c:
        out.add("lint")
    if "pytest" in c:
        out.add("test")
    if "--write" in c:
        out.add("snapshot")
    if re.search(r"katex|shot\.py|chrom|wslview|playwright", c):
        out.add("render-check")
    if "corpus.coverage" in c:
        out.add("coverage")
    if re.search(r"git (commit|add|branch -f)", c):
        out.add("commit")
    if re.search(r"server\.sh|ss -ltn|curl", c):
        out.add("server")
    if "/memory" in c:
        out.add("memory")
    if any(r in c for r in REG) and re.search(r"sed -i|python3? - <<|write_text", c):
        out.add("registration")
    if not out:
        if re.search(r"python", c):
            out.add("experiment")
        elif re.search(r"git (log|show|diff|status|stash)", c):
            out.add("read")
        else:
            out.add("read")
    return out


ROOT = Path(__file__).resolve().parents[2]
TRANSCRIPTS = Path.home() / ".claude" / "projects" / str(ROOT).replace("/", "-")


def commits(since):
    log = subprocess.run(
        ["git", "log", f"--since={since} 00:00", "--reverse", "--format=%h %aI %s"],
        capture_output=True,
        text=True,
        cwd=ROOT,
    ).stdout.splitlines()
    return [
        (dt.datetime.fromisoformat(ln.split()[1]), ln.split()[0], ln.split(" ", 2)[2])
        for ln in log
    ]


def main(path, since, verbose):
    cs = commits(since)
    start = dt.datetime.fromisoformat(since).astimezone()

    def seg_of(ts):
        for i, (when, _, _) in enumerate(cs):
            if ts <= when:
                return i
        return len(cs)

    calls = {}
    per = collections.defaultdict(collections.Counter)
    errs = collections.defaultdict(collections.Counter)
    users = collections.Counter()
    for line in open(path):
        d = json.loads(line)
        ts = d.get("timestamp")
        if not ts:
            continue
        ts = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if ts < start:
            continue
        s = seg_of(ts)
        if d["type"] == "assistant":
            msg = d["message"]
            blocks = msg.get("content") or []
            uses = [
                b for b in blocks if isinstance(b, dict) and b.get("type") == "tool_use"
            ]
            for b in uses:
                ls = labels(b["name"], b.get("input", {}))
                calls[b["id"]] = (s, ls)
                for lab in ls:
                    per[s][lab] += 1
        elif d["type"] == "user":
            content = d["message"].get("content")
            if isinstance(content, str):
                if not d.get("isMeta") and not content.lstrip().startswith("<"):
                    users[s] += 1
                continue
            for b in content or []:
                if not isinstance(b, dict):
                    continue
                if (
                    b.get("type") == "text"
                    and not d.get("isMeta")
                    and not b["text"].lstrip().startswith("<")
                ):
                    users[s] += 1
                if b.get("type") != "tool_result" or b["tool_use_id"] not in calls:
                    continue
                cs_, ls = calls[b["tool_use_id"]]
                text = b.get("content")
                if isinstance(text, list):
                    text = " ".join(
                        x.get("text", "") for x in text if isinstance(x, dict)
                    )
                text = text or ""
                if b.get("is_error") or re.search(
                    r"\b\d+ failed|Traceback \(most|Found \d+ error|would reformat",
                    text,
                ):
                    for lab in ls:
                        errs[cs_][lab] += 1
    tot, terr = collections.Counter(), collections.Counter()
    for s in per:
        tot.update(per[s])
        terr.update(errs[s])
    n_users = sum(users.values())
    n_calls = sum(tot.values())
    print(f"since {since}: {n_calls} calls, {n_users} user messages, {len(cs)} commits")
    print(f"{'kind':16}{'calls':>7}{'failed':>8}")
    for k, n in tot.most_common():
        print(f"{k:16}{n:7}{terr[k]:8}")
    mech = sum(n for k, n in tot.items() if k in MECH)
    print(f"mechanical share of calls: {mech / sum(tot.values()):.0%}")
    if verbose:
        print()
        print(f"{'commit':9}{'calls':>6}{'mech':>6}{'fail':>6}{'user':>6}  subject")
        for i, (_, h, subj) in enumerate(cs + [(None, "tail", "(uncommitted)")]):
            n = sum(per[i].values())
            m = sum(v for k, v in per[i].items() if k in MECH)
            e = sum(errs[i].values())
            print(f"{h:9}{n:6}{m:6}{e:6}{users[i]:6}  {subj[:60]}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("transcript", nargs="?", help="default: the latest session")
    week = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    ap.add_argument("--since", default=week, help="YYYY-MM-DD (default: a week ago)")
    ap.add_argument("-v", action="store_true", help="a row per commit")
    a = ap.parse_args()
    path = a.transcript or max(
        TRANSCRIPTS.glob("*.jsonl"), key=lambda p: p.stat().st_mtime
    )
    main(path, a.since, a.v)
