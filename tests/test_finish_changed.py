"""finish.py's changed files: the working tree plus the branch's committed diff
since the base (#17), and the base itself (merge-base with main, or with
forgejo/main when that is ahead). Each test builds a throwaway git repo."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "dev"))
import finish  # noqa: E402


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


def _commit(repo: Path, path: str, text: str) -> str:
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(text)
    _git(repo, "add", path)
    _git(repo, "commit", "-q", "--no-verify", "-m", path)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.email", "t@localhost")
    _git(tmp_path, "config", "user.name", "t")
    _commit(tmp_path, "a.py", "a = 1\n")
    monkeypatch.setattr(finish, "ROOT", tmp_path)
    return tmp_path


def test_clean_main_changes_nothing(repo):
    base = finish.default_base()
    assert base == _git(repo, "rev-parse", "HEAD")
    assert finish.changed(base) == []


def test_a_committed_file_on_a_branch_still_counts(repo):
    _git(repo, "switch", "-q", "-c", "card")
    _commit(repo, "pkg/b.py", "b = 1\n")
    base = finish.default_base()
    assert finish.changed(base) == ["pkg/b.py"]
    assert finish.changed_py(base) == ["pkg/b.py"]


def test_working_tree_and_committed_changes_join(repo):
    _git(repo, "switch", "-q", "-c", "card")
    _commit(repo, "b.py", "b = 1\n")
    (repo / "a.py").write_text("a = 2\n")
    (repo / "notes.txt").write_text("x\n")
    base = finish.default_base()
    assert finish.changed(base) == ["a.py", "b.py", "notes.txt"]
    assert finish.changed_py(base) == ["a.py", "b.py"]


def test_a_deleted_file_is_changed_but_not_linted(repo):
    _git(repo, "switch", "-q", "-c", "card")
    _git(repo, "rm", "-q", "a.py")
    _git(repo, "commit", "-q", "--no-verify", "-m", "rm")
    base = finish.default_base()
    assert finish.changed(base) == ["a.py"]
    assert finish.changed_py(base) == []


def test_base_follows_forgejo_main_when_local_main_is_stale(repo):
    stale = _git(repo, "rev-parse", "HEAD")
    ahead = _commit(repo, "c.py", "c = 1\n")  # lands on forgejo/main only
    _git(repo, "update-ref", "refs/remotes/forgejo/main", ahead)
    _git(repo, "update-ref", "refs/heads/main", stale)
    _git(repo, "switch", "-q", "-c", "card", ahead)
    _commit(repo, "d.py", "d = 1\n")
    base = finish.default_base()
    assert base == ahead
    assert finish.changed(base) == ["d.py"]  # not c.py, already on forgejo/main


def test_base_falls_back_to_main_without_forgejo(repo):
    root = _git(repo, "rev-parse", "HEAD")
    _git(repo, "switch", "-q", "-c", "card")
    _commit(repo, "b.py", "b = 1\n")
    assert finish.default_base() == root


def test_a_model_file_brings_in_the_model_tests():
    # run 8: a private `_model` helper and missing MEANINGS lines passed --quick
    tests = finish.targeted_tests(["content/steps/linear.py"])
    assert set(finish.MODEL_TESTS) <= set(tests)


def test_a_file_outside_the_models_leaves_them_out():
    tests = finish.targeted_tests(["worksheets/paper.py"])
    assert not set(finish.MODEL_TESTS) & set(tests)


def test_every_model_test_exists():
    root = Path(__file__).resolve().parents[1]
    assert all((root / t).exists() for t in finish.MODEL_TESTS)
