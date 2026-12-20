import subprocess
from pathlib import Path
from unittest.mock import ANY, patch

import pytest

from aiautocommit.utils import (
    get_current_branch,
    get_git_common_dir,
    get_git_dir,
    get_git_toplevel,
    render_tag,
    run_command,
)


def test_run_command_success() -> None:
    result = run_command(["echo", "hello"])
    assert result.stdout.strip() == "hello"
    assert result.returncode == 0


def test_run_command_passes_stdin() -> None:
    result = run_command(["cat"], input="trailer stdin")
    assert result.stdout == "trailer stdin"


def test_run_command_uses_custom_timing_label() -> None:
    with patch("aiautocommit.timing.log.debug") as mock_debug:
        run_command(["echo", "hello"], timing_label="git_diff")

    mock_debug.assert_called_once_with(
        "git_diff",
        execution_time=ANY,
        function_name="git_diff",
    )


def test_run_command_failure() -> None:
    with pytest.raises(subprocess.CalledProcessError):
        run_command(["ls", "/non-existent-directory-12345"], check=True)


def test_run_command_error() -> None:
    with pytest.raises(subprocess.CalledProcessError):
        run_command(["false"], check=True)


def test_get_current_branch() -> None:
    branch = get_current_branch()
    assert branch is not None


def _init_git_repo(path: Path) -> None:
    subprocess.check_call(["git", "init"], cwd=path)
    subprocess.check_call(["git", "config", "user.email", "test@example.com"], cwd=path)
    subprocess.check_call(["git", "config", "user.name", "Test User"], cwd=path)


def test_get_git_toplevel_repo_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _init_git_repo(tmp_path)
    monkeypatch.chdir(tmp_path)
    toplevel = get_git_toplevel()
    assert toplevel is not None
    assert toplevel.resolve() == tmp_path.resolve()


def test_get_git_toplevel_from_subdirectory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _init_git_repo(tmp_path)
    nested = tmp_path / "src" / "pkg"
    nested.mkdir(parents=True)
    monkeypatch.chdir(nested)
    toplevel = get_git_toplevel()
    assert toplevel is not None
    assert toplevel.resolve() == tmp_path.resolve()


def test_get_git_toplevel_outside_repo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert get_git_toplevel() is None
    assert get_git_dir() is None
    assert get_git_common_dir() is None


def test_get_git_toplevel_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    main = tmp_path / "main"
    worktree = tmp_path / "worktree"
    main.mkdir()
    _init_git_repo(main)
    (main / "file.txt").write_text("hello")
    subprocess.check_call(["git", "add", "file.txt"], cwd=main)
    subprocess.check_call(["git", "commit", "-m", "init"], cwd=main)
    subprocess.check_call(
        ["git", "worktree", "add", str(worktree), "-b", "feature"], cwd=main
    )

    nested = worktree / "nested"
    nested.mkdir()
    monkeypatch.chdir(nested)
    wt_toplevel = get_git_toplevel()
    assert wt_toplevel is not None
    assert wt_toplevel.resolve() == worktree.resolve()

    monkeypatch.chdir(main)
    main_toplevel = get_git_toplevel()
    assert main_toplevel is not None
    assert main_toplevel.resolve() == main.resolve()


def test_get_git_toplevel_git_missing() -> None:
    with patch("aiautocommit.utils.run_command", side_effect=FileNotFoundError):
        assert get_git_toplevel() is None


def test_render_tag_single_line_string() -> None:
    assert render_tag("branch", "main") == "<branch>main</branch>"


def test_render_tag_multiline_string() -> None:
    assert render_tag("body", "line1\nline2") == "<body>\nline1\nline2\n</body>"


def test_render_tag_strips_string() -> None:
    assert render_tag("branch", "  main\n") == "<branch>main</branch>"


def test_render_tag_list_is_block_and_skips_empty() -> None:
    result = render_tag(
        "repo_information",
        ["<branch>main</branch>", None, "  ", "<pr>x</pr>"],
    )
    assert result == (
        "<repo_information>\n<branch>main</branch>\n<pr>x</pr>\n</repo_information>"
    )


def test_render_tag_list_single_item_is_block() -> None:
    assert render_tag("examples", ["<example>one</example>"]) == (
        "<examples>\n<example>one</example>\n</examples>"
    )
