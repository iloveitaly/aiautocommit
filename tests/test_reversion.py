from pathlib import Path
from unittest.mock import MagicMock, patch

from aiautocommit.git import is_reversion

from tests.utils import GitTestMixin


def test_is_reversion_none(git_repo: GitTestMixin) -> None:
    assert is_reversion() is False


def test_is_reversion_no_git_dir() -> None:
    with patch("aiautocommit.git.get_git_dir", return_value=None):
        assert is_reversion() is False


def test_is_reversion_revert_head(git_repo: GitTestMixin) -> None:
    Path(".git/REVERT_HEAD").write_text("reverting")
    assert is_reversion() is True


def test_is_reversion_merge_msg(git_repo: GitTestMixin) -> None:
    Path(".git/MERGE_MSG").write_text("merging")
    assert is_reversion() is True


def test_is_reversion_cherry_pick_and_rebase(git_repo: GitTestMixin) -> None:
    cherry = Path(".git/CHERRY_PICK_HEAD")
    cherry.write_text("deadbeef")
    assert is_reversion() is True
    cherry.unlink()

    rebase_merge = Path(".git/rebase-merge")
    rebase_merge.mkdir()
    assert is_reversion() is True
    rebase_merge.rmdir()

    rebase_apply = Path(".git/rebase-apply")
    rebase_apply.mkdir()
    assert is_reversion() is True
    rebase_apply.rmdir()


def test_is_reversion_fixup_and_squash(git_repo: GitTestMixin) -> None:
    msg_path = Path("COMMIT_EDITMSG")
    msg_path.write_text("fixup! something")
    assert is_reversion(str(msg_path)) is True

    msg_path.write_text("\n# comment\nsquash! something")
    assert is_reversion(str(msg_path)) is True


def test_is_reversion_empty_msg(git_repo: GitTestMixin) -> None:
    msg_path = Path("COMMIT_EDITMSG")
    msg_path.write_text("")
    assert is_reversion(str(msg_path)) is False


def test_is_reversion_amend(git_repo: GitTestMixin) -> None:
    git_repo.create_file("test.txt", "content")
    git_repo.git_add("test.txt")
    git_repo.git_commit("First commit")

    msg_path = Path("COMMIT_EDITMSG")
    msg_path.write_text("First commit")

    assert is_reversion(str(msg_path)) is True


def test_is_reversion_amend_mismatch(git_repo: GitTestMixin) -> None:
    git_repo.create_file("test.txt", "content")
    git_repo.git_add("test.txt")
    git_repo.git_commit("First")

    msg_path = Path("COMMIT_EDITMSG")
    msg_path.write_text("Second")

    assert is_reversion(str(msg_path)) is False


def test_is_reversion_amend_git_log_failure(git_repo: GitTestMixin) -> None:
    git_repo.create_file("test.txt", "content")
    git_repo.git_add("test.txt")
    git_repo.git_commit("First")

    msg_path = Path("COMMIT_EDITMSG")
    msg_path.write_text("Different")

    failed_proc = MagicMock(returncode=1, stdout="")
    with patch("aiautocommit.git.run_command", return_value=failed_proc):
        assert is_reversion(str(msg_path)) is False
