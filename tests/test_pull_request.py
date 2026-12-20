import json
import os
import subprocess
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

from aiautocommit.pull_request import (
    NEGATIVE_CACHE_TTL,
    PR_CONTENT_CACHE_TTL,
    get_pr_number_from_git_config,
    get_pull_request_context,
)

from tests.utils import GitTestMixin


def test_pr_context_disabled_by_default(git_repo: GitTestMixin) -> None:
    assert get_pull_request_context("feature/foo") is None


def test_pr_context_skips_default_branch(git_repo: GitTestMixin) -> None:
    with patch.dict(os.environ, {"AIAUTOCOMMIT_INCLUDE_PR_CONTEXT": "true"}):
        assert get_pull_request_context("master") is None
        assert get_pull_request_context("") is None


def test_get_pr_number_from_git_config(git_repo: GitTestMixin) -> None:
    subprocess.check_call(["git", "config", "branch.feat/a.pr-number", "42"])
    assert get_pr_number_from_git_config("feat/a") == "42"

    subprocess.check_call(["git", "config", "branch.feat/b.merge", "refs/pull/99/head"])
    assert get_pr_number_from_git_config("feat/b") == "99"
    assert get_pr_number_from_git_config("feat/none") is None


def test_pr_context_handles_null_body_and_caches(git_repo: GitTestMixin) -> None:
    gh_proc = MagicMock(
        returncode=0,
        stdout=json.dumps(
            {
                "number": 12,
                "title": "Fix bug",
                "body": None,
                "state": "OPEN",
            }
        ),
        stderr="",
    )

    with (
        patch.dict(os.environ, {"AIAUTOCOMMIT_INCLUDE_PR_CONTEXT": "true"}),
        patch("aiautocommit.pull_request.shutil.which", return_value="/usr/bin/gh"),
        patch(
            "aiautocommit.pull_request._fetch_gh_pr", return_value=gh_proc
        ) as mock_fetch,
    ):
        first = get_pull_request_context("feature/null-body")
        second = get_pull_request_context("feature/null-body")

    assert first is not None
    assert "<pull_request_title>PR #12: Fix bug</pull_request_title>" in first
    assert "<pull_request_description>" not in first
    assert second == first
    mock_fetch.assert_called_once()


def test_pr_context_renders_non_empty_body(git_repo: GitTestMixin) -> None:
    gh_proc = MagicMock(
        returncode=0,
        stdout=json.dumps(
            {
                "number": 15,
                "title": "Add feature",
                "body": "Detailed context",
                "state": "OPEN",
            }
        ),
        stderr="",
    )

    with (
        patch.dict(os.environ, {"AIAUTOCOMMIT_INCLUDE_PR_CONTEXT": "true"}),
        patch("aiautocommit.pull_request.shutil.which", return_value="/usr/bin/gh"),
        patch("aiautocommit.pull_request._fetch_gh_pr", return_value=gh_proc),
    ):
        content = get_pull_request_context("feature/body")

    assert content is not None
    assert "<pull_request_title>PR #15: Add feature</pull_request_title>" in content
    assert (
        "<pull_request_description>Detailed context</pull_request_description>"
        in content
    )


def test_pr_context_stale_cache_preserved_on_transient_gh_error(
    git_repo: GitTestMixin,
) -> None:
    cache_dir = Path(".git/aiautocommit")
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / "77_pull_request.md"
    cache_file.write_text("<pull_request_title>PR #77: Cached</pull_request_title>\n")
    stale_mtime = time.time() - PR_CONTENT_CACHE_TTL - 60
    os.utime(cache_file, (stale_mtime, stale_mtime))
    subprocess.check_call(["git", "config", "branch.feature/stale.pr-number", "77"])

    transient_err = MagicMock(
        returncode=1,
        stdout="",
        stderr="error connecting to api.github.com",
    )

    with (
        patch.dict(os.environ, {"AIAUTOCOMMIT_INCLUDE_PR_CONTEXT": "true"}),
        patch("aiautocommit.pull_request.shutil.which", return_value="/usr/bin/gh"),
        patch("aiautocommit.pull_request._fetch_gh_pr", return_value=transient_err),
    ):
        result = get_pull_request_context("feature/stale")

    assert result == "<pull_request_title>PR #77: Cached</pull_request_title>\n"
    assert cache_file.exists()
    not_found = cache_dir / "not_found_feature_stale_pull_request.md"
    assert not not_found.exists()


def test_pr_context_negative_cache_only_on_not_found(git_repo: GitTestMixin) -> None:
    not_found_err = MagicMock(
        returncode=1,
        stdout="",
        stderr='no pull requests found for branch "feature/missing"',
    )

    with (
        patch.dict(os.environ, {"AIAUTOCOMMIT_INCLUDE_PR_CONTEXT": "true"}),
        patch("aiautocommit.pull_request.shutil.which", return_value="/usr/bin/gh"),
        patch(
            "aiautocommit.pull_request._fetch_gh_pr", return_value=not_found_err
        ) as mock_fetch,
    ):
        assert get_pull_request_context("feature/missing") is None
        assert get_pull_request_context("feature/missing") is None

    mock_fetch.assert_called_once()
    not_found_cache = Path(
        ".git/aiautocommit/not_found_feature_missing_pull_request.md"
    )
    assert not_found_cache.exists()

    # Expired negative cache re-queries gh
    expired_mtime = time.time() - NEGATIVE_CACHE_TTL - 10
    os.utime(not_found_cache, (expired_mtime, expired_mtime))
    with (
        patch.dict(os.environ, {"AIAUTOCOMMIT_INCLUDE_PR_CONTEXT": "true"}),
        patch("aiautocommit.pull_request.shutil.which", return_value="/usr/bin/gh"),
        patch(
            "aiautocommit.pull_request._fetch_gh_pr", return_value=not_found_err
        ) as mock_fetch2,
    ):
        assert get_pull_request_context("feature/missing") is None
    mock_fetch2.assert_called_once()


def test_pr_context_reused_branch_invalidates_closed_pr(
    git_repo: GitTestMixin,
) -> None:
    subprocess.check_call(["git", "config", "branch.feature/reused.pr-number", "10"])

    closed_proc = MagicMock(
        returncode=0,
        stdout=json.dumps(
            {
                "number": 10,
                "title": "Old PR",
                "body": "Old",
                "state": "MERGED",
            }
        ),
        stderr="",
    )
    open_proc = MagicMock(
        returncode=0,
        stdout=json.dumps(
            {
                "number": 55,
                "title": "New PR",
                "body": "Fresh",
                "state": "OPEN",
            }
        ),
        stderr="",
    )

    with (
        patch.dict(os.environ, {"AIAUTOCOMMIT_INCLUDE_PR_CONTEXT": "true"}),
        patch("aiautocommit.pull_request.shutil.which", return_value="/usr/bin/gh"),
        patch(
            "aiautocommit.pull_request._fetch_gh_pr",
            side_effect=[closed_proc, open_proc],
        ),
    ):
        content = get_pull_request_context("feature/reused")

    assert content is not None
    assert "PR #55: New PR" in content
    stored = subprocess.check_output(
        ["git", "config", "--local", "--get", "branch.feature/reused.pr-number"],
        text=True,
    ).strip()
    assert stored == "55"


def test_pr_context_missing_gh_cli(git_repo: GitTestMixin) -> None:
    with (
        patch.dict(os.environ, {"AIAUTOCOMMIT_INCLUDE_PR_CONTEXT": "true"}),
        patch("aiautocommit.pull_request.shutil.which", return_value=None),
    ):
        assert get_pull_request_context("feature/no-gh") is None
