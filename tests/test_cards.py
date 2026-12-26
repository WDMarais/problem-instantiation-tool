"""The cards helper (tools/dev/cards.py), against a faked `tea api`: which cards
are ready, a claim's race (earliest created_at, then lower comment id), a
PR's review bodies and inline comments, and the card graph's DOT. Never touches
the real Forgejo."""

from __future__ import annotations

import os
import re
import stat
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "dev"))
import cards  # noqa: E402

ISSUE = re.compile(r"/repos/sitrosi/pit/issues/(\d+)(/comments|/dependencies)?$")


class FakeForge:
    """Just enough of Forgejo's API for cards.py, recording every call. Each
    posted comment gets the next id and the time in `now` (set it to race)."""

    def __init__(self):
        self.issues: dict[int, dict] = {}
        self.comments: dict[int, list[dict]] = {}
        self.deps: dict[int, list[int]] = {}
        self.reviews: dict[int, list[dict]] = {}
        self.inline: dict[int, list[dict]] = {}
        self.prs: list[dict] = []
        self.calls: list[tuple[str, str, dict | None]] = []
        self.next_id = 100
        self.now = "2026-12-25T10:00:00+02:00"
        self.login = "mousebird"

    def issue(self, n, title="t", state="open", assignees=None, pr=False):
        self.issues[n] = {
            "number": n,
            "title": title,
            "state": state,
            "assignees": assignees,
            "pull_request": {"merged": False} if pr else None,
        }
        self.comments.setdefault(n, [])

    def pr(self, n, head, body="", merged=True):
        self.prs.append(
            {"number": n, "merged": merged, "body": body, "head": {"ref": head}}
        )

    def comment(self, n, login, body, at, cid=None):
        cid = cid if cid is not None else self.next_id
        self.next_id = max(self.next_id, cid) + 1
        self.comments[n].append(
            {"id": cid, "body": body, "created_at": at, "user": {"login": login}}
        )

    def __call__(self, method, path, body=None):
        self.calls.append((method, path, body))
        bare, _, query = path.partition("?")
        params = dict(p.split("=") for p in query.split("&") if p)
        page = int(params.get("page", 1))
        if bare == "/repos/sitrosi/pit/issues":
            assert params["state"] in ("open", "all") and params["type"] == "issues"
            rows = [
                dict(i, comments=len(self.comments[n]))
                for n, i in sorted(self.issues.items())
                if params["state"] == "all" or i["state"] == "open"
            ]
            lim = int(params["limit"])
            return rows[(page - 1) * lim : page * lim]
        if bare == "/repos/sitrosi/pit/pulls":
            assert params["state"] == "all"
            return self.prs if page == 1 else []
        if m := re.fullmatch(r"/repos/sitrosi/pit/pulls/(\d+)/reviews", bare):
            return self.reviews.get(int(m[1]), []) if page == 1 else []
        if m := re.fullmatch(
            r"/repos/sitrosi/pit/pulls/\d+/reviews/(\d+)/comments", bare
        ):
            return self.inline.get(int(m[1]), [])
        m = ISSUE.fullmatch(bare)
        assert m, f"unexpected path {path}"
        n, sub = int(m[1]), m[2]
        if sub == "/dependencies":
            if page > 1:
                return []
            return [
                {"number": d, "state": self.issues[d]["state"]}
                for d in self.deps.get(n, [])
            ]
        if sub == "/comments" and method == "GET":
            return list(self.comments[n])
        if sub == "/comments" and method == "POST":
            self.comment(n, self.login, body["body"], self.now)
            return self.comments[n][-1]
        if method == "PATCH":
            self.issues[n]["assignees"] = [{"login": a} for a in body["assignees"]]
            return self.issues[n]
        return self.issues[n]


@pytest.fixture
def forge():
    return FakeForge()


def test_ready_needs_open_unassigned_unclaimed_and_unblocked(forge):
    forge.issue(1, "plain")
    forge.issue(2, "assigned", assignees=[{"login": "weaver"}])
    forge.issue(3, "claimed")
    forge.comment(3, "weaver", "claimed by weaver; branch card-3", forge.now)
    forge.issue(4, "chatter only")
    forge.comment(4, "sitrosi", "this one claimed by nobody yet?", forge.now)
    forge.issue(5, "blocked by an open card")
    forge.deps[5] = [1]
    forge.issue(6, "blocker closed")
    forge.issue(7, "done", state="closed")
    forge.deps[6] = [7]
    forge.issue(8, "a PR", pr=True)
    assert cards.ready(forge) == [
        (1, "plain"),
        (4, "chatter only"),
        (6, "blocker closed"),
    ]


def test_ready_reads_every_page_of_issues(forge, monkeypatch):
    monkeypatch.setattr(cards, "PAGE", 2)
    for n in range(1, 6):
        forge.issue(n, f"card {n}")
    assert [n for n, _ in cards.ready(forge)] == [1, 2, 3, 4, 5]


def test_ready_skips_the_comment_call_when_there_are_no_comments(forge):
    forge.issue(1)
    cards.ready(forge)
    assert not any(p.endswith("/comments") for _, p, _ in forge.calls)


def test_a_lone_claim_wins_and_assigns(forge):
    forge.issue(15)
    assert cards.claim(forge, 15, "mousebird") == "#15 claimed by mousebird, assigned"
    assert forge.comments[15][0]["body"] == "claimed by mousebird; branch card-15"
    assert forge.issues[15]["assignees"] == [{"login": "mousebird"}]
    methods = [m for m, _, _ in forge.calls]
    assert methods.index("PATCH") > methods.index("POST")  # assigns only after


def test_an_earlier_claim_wins_and_the_loser_yields_without_assigning(forge):
    forge.issue(15)
    forge.comment(
        15, "weaver", "claimed by weaver; branch card-15", "2026-12-25T09:59:59+02:00"
    )
    with pytest.raises(cards.ClaimLostError, match="weaver"):
        cards.claim(forge, 15, "mousebird")
    assert forge.comments[15][-1]["body"] == "yielding to weaver"
    assert forge.issues[15]["assignees"] is None
    assert not any(m == "PATCH" for m, _, _ in forge.calls)


def test_created_at_is_compared_as_a_time_not_a_string(forge):
    # 08:00:30Z is 10:00:30+02:00: after mousebird's 10:00:00+02:00
    forge.issue(15)
    forge.comment(15, "weaver", "claimed by weaver", "2026-12-25T08:00:30Z", cid=1)
    assert cards.claim(forge, 15, "mousebird").startswith("#15 claimed by mousebird")


@pytest.mark.parametrize(("weaver_id", "winner"), [(5, "weaver"), (20, "mousebird")])
def test_a_tie_on_created_at_goes_to_the_lower_comment_id(forge, weaver_id, winner):
    forge.issue(15)
    forge.comment(15, "weaver", "claimed by weaver", forge.now, cid=weaver_id)
    forge.next_id = 10  # mousebird's claim: same second, id 10
    if winner == "weaver":
        with pytest.raises(cards.ClaimLostError):
            cards.claim(forge, 15, "mousebird")
    else:
        assert "claimed by mousebird" in cards.claim(forge, 15, "mousebird")


def test_claiming_a_closed_card_is_refused_before_posting(forge):
    forge.issue(15, state="closed")
    with pytest.raises(cards.NotOpenError):
        cards.claim(forge, 15, "mousebird")
    assert [m for m, _, _ in forge.calls] == ["GET"]


def test_claim_exits_nonzero_on_a_loss(forge, capsys):
    forge.issue(15)
    forge.comment(15, "weaver", "claimed by weaver", "2026-12-25T09:00:00+02:00")
    assert cards.main(["claim", "15", "--as", "mousebird"], api=forge) == 1
    assert "weaver claimed it first" in capsys.readouterr().err


def test_claim_needs_a_login():
    with pytest.raises(cards.UsageError):
        cards.main(["claim", "15"], api=FakeForge())


def test_reviews_print_bodies_and_inline_comments_with_path_and_line(forge, capsys):
    forge.reviews[9] = [
        {
            "id": 3,
            "state": "COMMENT",
            "body": "",
            "comments_count": 1,
            "user": {"login": "sitrosi"},
        },
        {
            "id": 5,
            "state": "APPROVED",
            "body": "ship it",
            "comments_count": 0,
            "user": {"login": "sitrosi"},
        },
    ]
    forge.inline[3] = [
        {
            "path": "deploy/x.conf",
            "position": 169,
            "body": "why\nthis?",
            "user": {"login": "sitrosi"},
        }
    ]
    assert cards.main(["reviews", "9"], api=forge) == 0
    assert capsys.readouterr().out.splitlines() == [
        "review 3 COMMENT by sitrosi",
        "  deploy/x.conf:169 sitrosi: why",
        "    this?",
        "review 5 APPROVED by sitrosi: ship it",
    ]


def test_tea_api_raises_on_an_error_status(tmp_path, monkeypatch):
    """The real wrapper, with a fake `tea` on PATH: tea exits 0 on a 404, so
    the status line from -i is what says it failed."""
    fake = tmp_path / "tea"
    fake.write_text(
        "#!/bin/sh\n"
        'echo "$@" > "$(dirname "$0")/args"\n'
        'case "$*" in *missing*) echo "HTTP/1.1 404 Not Found" >&2;\n'
        '  echo \'{"message":"nope"}\';;\n'
        '  *) echo "HTTP/1.1 200 OK" >&2; echo \'{"ok": true}\';; esac\n'
    )
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    api = cards.tea_api("mousebird")
    assert api("PATCH", "/x", {"a": 1}) == {"ok": True}
    assert (tmp_path / "args").read_text().split() == [
        "api",
        "-i",
        "-X",
        "PATCH",
        "-l",
        "mousebird",
        "-d",
        '{"a":',
        "1}",
        "/x",
    ]
    with pytest.raises(cards.TeaError, match="404"):
        api("GET", "/missing", None)


def _graph(forge):
    """The DOT's node lines by name (c1, ...) and its edges as pairs."""
    dot = cards.graph_dot(forge)
    nodes = dict(re.findall(r"^  (c\d+) \[(.*)\];$", dot, re.M))
    edges = re.findall(r"^  c(\d+) -> c(\d+);$", dot, re.M)
    return nodes, {(int(a), int(b)) for a, b in edges}


def _state(node):
    return re.search(r'tooltip="([^"]+)"', node)[1]


def test_graph_colours_each_card_by_state_and_draws_dependency_edges(forge):
    forge.issue(1, "done", state="closed")
    forge.issue(2, "assigned", assignees=[{"login": "weaver"}])
    forge.issue(3, "claimed in a comment")
    forge.comment(3, "weaver", "claimed by weaver; branch card-3", forge.now)
    forge.issue(4, "blocked by 2")
    forge.deps[4] = [2]
    forge.issue(5, "blocker done")
    forge.deps[5] = [1]
    forge.issue(6, "claimed and blocked")
    forge.comment(6, "weaver", "claimed by weaver", forge.now)
    forge.deps[6] = [4]
    nodes, edges = _graph(forge)
    assert {n: _state(v) for n, v in nodes.items()} == {
        "c1": "done",
        "c2": "in progress",
        "c3": "in progress",
        "c4": "blocked",
        "c5": "ready",
        "c6": "in progress",
    }
    assert edges == {(2, 4), (1, 5), (4, 6)}
    for state, colour in cards.COLOURS.items():
        assert all(
            f'fillcolor="{colour}"' in v for v in nodes.values() if _state(v) == state
        )


def test_graph_ready_agrees_with_the_ready_command(forge):
    forge.issue(1, "open blocker")
    forge.issue(2, "blocked")
    forge.deps[2] = [1]
    forge.issue(3, "claimed")
    forge.comment(3, "weaver", "claimed by weaver", forge.now)
    nodes, _ = _graph(forge)
    shown = {int(n[1:]) for n, v in nodes.items() if _state(v) == "ready"}
    assert shown == {n for n, _ in cards.ready(forge)} == {1}


def test_graph_labels_cards_with_a_short_title_and_the_closing_pr(forge):
    forge.issue(1, "first", state="closed")
    forge.issue(2, 'a "quoted" title that runs well past the forty-character cut')
    forge.issue(4, "closed by a body line", state="closed")
    forge.pr(3, "card-1")  # predates cards: skipped
    forge.pr(7, "card-1")
    forge.pr(8, "some-branch", body="Fixes it.\n\nCloses #4\n")
    forge.pr(9, "card-2", merged=False)  # not merged: not the closing PR
    nodes, _ = _graph(forge)
    assert nodes["c1"].startswith('label="#1 first\\nPR #7"')
    assert nodes["c4"].startswith('label="#4 closed by a body line\\nPR #8"')
    title = re.match(r'label="(.*?)", ', nodes["c2"])[1]
    assert title == '#2 a \\"quoted\\" title that runs well past th…'
    assert "PR #" not in nodes["c2"]


def test_graph_writes_the_svg_and_prints_its_path(forge, tmp_path, capsys):
    forge.issue(1, "only")
    out = tmp_path / "g" / "cards.svg"
    assert cards.main(["graph", "--out", str(out)], api=forge) == 0
    assert capsys.readouterr().out.strip() == str(out)
    assert out.read_text().lstrip().startswith("<?xml")


def test_graph_without_dot_raises_a_named_error(forge, tmp_path, monkeypatch):
    monkeypatch.setattr(cards.shutil, "which", lambda _: None)
    with pytest.raises(cards.DotError, match="not on PATH"):
        cards.render("digraph {}", tmp_path / "g.svg")
