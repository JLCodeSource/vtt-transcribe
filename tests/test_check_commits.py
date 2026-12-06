"""scripts/check_commits.py: the commit rules for a pull request's own commits (beads vtt-z6b, vtt-commit-lint-no-empty)."""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "check_commits.py"
_spec = importlib.util.spec_from_file_location("check_commits", SCRIPT)
assert _spec is not None
assert _spec.loader is not None
check_commits = importlib.util.module_from_spec(_spec)
sys.modules["check_commits"] = check_commits
_spec.loader.exec_module(check_commits)

FOOTER = "\n\nBead: vtt-x22"


@pytest.mark.parametrize(
    "subject",
    [
        "feat: add the thing",
        "fix(queue): stop the double start",
        "test: a failing test",
        "refactor: split the long function",
        "docs: explain the rule",
        "chore: tidy",
        "ci: run the check",
        "deps: bump uvicorn",
        "build: pin the base image",
        "perf: cache the lookup",
        "style: format",
        "revert: undo the change",
        "feat!: drop the old endpoint",
    ],
)
def test_a_conventional_subject_with_a_bead_footer_passes(subject: str) -> None:
    assert check_commits.check_message(subject + FOOTER) == []


@pytest.mark.parametrize(
    "subject",
    ["Add the thing", "feature: add the thing", "feat add the thing", "feat:add the thing", "Feat: add", "feat: "],
)
def test_a_subject_without_a_conventional_type_is_rejected(subject: str) -> None:
    problems = check_commits.check_message(subject + FOOTER)
    assert any("type" in p for p in problems)


def test_a_subject_over_72_characters_is_rejected() -> None:
    assert check_commits.check_message("feat: " + "x" * 66 + FOOTER) == []
    problems = check_commits.check_message("feat: " + "x" * 67 + FOOTER)
    assert any("73" in p and "72" in p for p in problems)


@pytest.mark.parametrize(
    "subject",
    ["feat: WIP", "wip: thing", "fix: fix stuff", "chore: misc", "chore: Update", "fix: updates.", "docs: address review"],
)
def test_a_vague_subject_is_rejected(subject: str) -> None:
    problems = check_commits.check_message(subject + FOOTER)
    assert any("vague" in p for p in problems)


def test_a_subject_that_merely_starts_with_a_vague_word_is_fine() -> None:
    assert check_commits.check_message("fix: update the retention sweeper to skip locked rows" + FOOTER) == []


@pytest.mark.parametrize("kind", ["feat", "fix", "test", "refactor"])
def test_these_types_need_a_bead_footer(kind: str) -> None:
    problems = check_commits.check_message(f"{kind}: do it")
    assert any("Bead:" in p for p in problems)


@pytest.mark.parametrize("kind", ["docs", "chore", "ci", "deps", "build", "perf", "style", "revert"])
def test_the_other_types_do_not_need_a_bead_footer(kind: str) -> None:
    assert check_commits.check_message(f"{kind}: do it") == []


def test_a_footer_may_name_several_beads_and_may_follow_a_body() -> None:
    message = "fix: two things\n\nWhy.\n\nBead: vtt-a1, vtt-b-2\nCo-Authored-By: Someone <noreply@example.com>"
    assert check_commits.check_message(message) == []


@pytest.mark.parametrize("footer", ["Bead:", "Bead: ", "Bead: not a bead", "bead vtt-x22", "Bead: vtt-x22 and more"])
def test_a_malformed_bead_footer_is_rejected(footer: str) -> None:
    assert check_commits.check_message(f"fix: it\n\n{footer}") != []


def test_merge_commits_are_allowed() -> None:
    assert check_commits.check_message("Merge pull request #1 from owner/beads/vtt-x22\n\nfeat: title") == []
    assert check_commits.check_message("Merge origin/main into beads/vtt-x22", empty=True) == []


def test_git_revert_subjects_are_allowed() -> None:
    assert check_commits.check_message('Revert "feat: add the thing"\n\nThis reverts commit abc.') == []


def test_a_bot_commit_is_exempt_from_the_subject_and_bead_rules() -> None:
    assert check_commits.check_message("Bump actions/checkout from 4 to 7", bot=True) == []
    assert check_commits.check_message("feat: no footer", bot=True) == []


def test_an_empty_commit_is_rejected() -> None:
    problems = check_commits.check_message("docs: nothing here", empty=True)
    assert any("empty commit" in p for p in problems)


def test_an_empty_commit_is_rejected_even_from_a_bot() -> None:
    assert check_commits.check_message("chore(deps): bump", empty=True, bot=True) != []


def test_an_empty_refactor_is_rejected_and_named() -> None:
    problems = check_commits.check_message("refactor: tidy" + FOOTER, empty=True)
    assert any("empty refactor" in p for p in problems)


def test_a_whitespace_only_refactor_is_rejected() -> None:
    problems = check_commits.check_message("refactor(queue): tidy" + FOOTER, whitespace_only=True)
    assert any("whitespace" in p for p in problems)


def test_a_whitespace_only_change_is_fine_for_other_types() -> None:
    assert check_commits.check_message("style: reindent" + FOOTER, whitespace_only=True) == []
    assert check_commits.check_message("docs: reflow" + FOOTER, whitespace_only=True) == []


# The range check, against real git repositories built in a temporary directory.


def _git(repo: Path, *args: str, author: str = "Test Author") -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": author,
        "GIT_COMMITTER_NAME": author,
        "GIT_AUTHOR_EMAIL": "author@example.invalid",
        "GIT_COMMITTER_EMAIL": "author@example.invalid",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_SYSTEM": os.devnull,
    }
    done = subprocess.run(["git", *args], cwd=repo, env=env, capture_output=True, text=True, check=True)  # noqa: S607
    return done.stdout.strip()


def _commit(repo: Path, message: str, *, name: str = "f.txt", text: str | None = None, author: str = "Test Author") -> str:
    if text is not None:
        (repo / name).write_text(text)
        _git(repo, "add", name)
    _git(repo, "commit", "-q", "--allow-empty", "-m", message, author=author)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    if shutil.which("git") is None:
        pytest.skip("git is not installed (the uv image of scripts/check.sh has none; CI and the runner do)")
    _git(tmp_path, "init", "-q", "-b", "main")
    _commit(tmp_path, "not conventional at all", text="one\n")
    return tmp_path


def _problems(repo: Path, base: str = "main", head: str = "HEAD") -> dict[str, list[str]]:
    return dict(check_commits.check_range(base, head, str(repo)))


def test_good_commits_in_the_range_pass(repo: Path) -> None:
    _git(repo, "switch", "-q", "-c", "work")
    _commit(repo, "test: pin it" + FOOTER, text="two\n")
    _commit(repo, "feat: do it" + FOOTER, text="three\n")
    assert _problems(repo) == {}


def test_only_the_commits_after_the_base_are_checked(repo: Path) -> None:
    _git(repo, "switch", "-q", "-c", "work")
    _commit(repo, "Add the thing", text="two\n")
    _commit(repo, "feat: do it" + FOOTER, text="three\n")
    assert len(_problems(repo, base="main")) == 1
    assert _problems(repo, base="HEAD~1") == {}


def test_a_bad_commit_is_reported_with_its_hash_and_subject(repo: Path) -> None:
    _git(repo, "switch", "-q", "-c", "work")
    sha = _commit(repo, "Add the thing", text="two\n")
    ((label, problems),) = _problems(repo).items()
    assert label.startswith(sha[:7])
    assert "Add the thing" in label
    assert any("type" in p for p in problems)


def test_an_empty_commit_is_reported(repo: Path) -> None:
    _git(repo, "switch", "-q", "-c", "work")
    _commit(repo, "docs: say nothing")
    ((_, problems),) = _problems(repo).items()
    assert any("empty commit" in p for p in problems)


def test_an_empty_refactor_is_reported(repo: Path) -> None:
    _git(repo, "switch", "-q", "-c", "work")
    _commit(repo, "refactor: nothing to see" + FOOTER)
    ((_, problems),) = _problems(repo).items()
    assert any("empty refactor" in p for p in problems)


@pytest.mark.parametrize("text", ["one  \n", "  one\n", "one\n\n"])
def test_a_whitespace_only_refactor_is_reported(repo: Path, text: str) -> None:
    _git(repo, "switch", "-q", "-c", "work")
    _commit(repo, "refactor: reindent" + FOOTER, text=text)
    ((_, problems),) = _problems(repo).items()
    assert any("whitespace" in p for p in problems)


def test_a_merge_of_main_into_the_branch_is_allowed(repo: Path) -> None:
    _git(repo, "switch", "-q", "-c", "work")
    _commit(repo, "feat: on the branch" + FOOTER, name="g.txt", text="g\n")
    _git(repo, "switch", "-q", "main")
    _commit(repo, "chore: main moves", name="h.txt", text="h\n")
    _git(repo, "switch", "-q", "work")
    _git(repo, "merge", "-q", "--no-ff", "-m", "Merge origin/main into beads/vtt-x22", "main")
    assert _problems(repo, base="main~1") == {}


def test_a_dependabot_commit_needs_no_bead_and_any_subject(repo: Path) -> None:
    _git(repo, "switch", "-q", "-c", "work")
    _commit(repo, "Bump uvicorn from 0.30 to 0.31", text="two\n", author="dependabot[bot]")
    assert _problems(repo) == {}


def test_main_exits_zero_on_a_clean_range_and_one_with_the_problems_on_stderr(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _git(repo, "switch", "-q", "-c", "work")
    _commit(repo, "feat: do it" + FOOTER, text="two\n")
    assert check_commits.main(["main", "HEAD", "--repo", str(repo)]) == 0
    _commit(repo, "oops", text="three\n")
    assert check_commits.main(["main", "HEAD", "--repo", str(repo)]) == 1
    assert "oops" in capsys.readouterr().err


def test_main_needs_a_base_and_a_head(capsys: pytest.CaptureFixture[str]) -> None:
    assert check_commits.main(["main"]) == 2
    assert "usage" in capsys.readouterr().err
