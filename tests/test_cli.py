import os
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from aiautocommit import main
from aiautocommit.ai import complete, format_error_json
from aiautocommit.config import (
    DEFAULT_PROMPT_CUTOFF,
    UserFacingError,
    get_model_name,
    update_env_variables,
)
from aiautocommit.git import git_commit, should_skip_commit_source
from aiautocommit.utils import get_git_dir
from aiautocommit.version import get_cli_version, is_local_source_checkout

from tests.utils import GitTestMixin


def test_update_env_variables() -> None:
    with patch.dict(os.environ, {"AIAUTOCOMMIT_TEST_VAR_123": "new_value"}):
        update_env_variables()
        assert os.environ.get("TEST_VAR_123") == "new_value"


def test_update_env_variables_precedence() -> None:
    with patch.dict(os.environ, {"AIAUTOCOMMIT_TEST_VAR": "new", "TEST_VAR": "old"}):
        update_env_variables()
        assert os.environ["TEST_VAR"] == "new"


def test_output_prompt(runner: CliRunner) -> None:
    result = runner.invoke(main, ["output-prompt"])
    assert result.exit_code == 0
    assert result.output.strip() != ""
    assert "<subject_line>" in result.output
    assert "<body>" in result.output
    assert "<output>" in result.output
    assert "<examples>" in result.output
    assert "<instructions>" not in result.output
    assert "# Instructions" not in result.output
    assert "## Subject Line" not in result.output
    assert "## Examples" not in result.output


def test_output_exclusions(runner: CliRunner) -> None:
    result = runner.invoke(main, ["output-exclusions"])
    assert result.exit_code == 0
    lines = result.output.splitlines()
    assert "uv.lock" in lines
    assert "Cargo.lock" in lines
    assert "go.sum" in lines
    assert "bun.lock" in lines
    assert "[" not in result.output


def test_dump_prompts(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(main, ["dump-prompts"])
    assert result.exit_code == 0
    assert Path(".aiautocommit/commit_prompt.txt").exists()


def test_dump_prompts_exists(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    Path(".aiautocommit").mkdir()
    Path(".aiautocommit/commit_prompt.txt").write_text("existing")

    result = runner.invoke(main, ["dump-prompts"])
    assert "already exists" in result.output


def test_dump_prompts_source_missing(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    missing_dir = tmp_path / "does_not_exist"
    with patch("aiautocommit.cli._prompt_source_dir", return_value=missing_dir):
        result = runner.invoke(main, ["dump-prompts"])
        assert "Source prompt directory does not exist" in result.output


def test_dump_prompts_to_git_root(runner: CliRunner, git_repo: GitTestMixin) -> None:
    Path("subdir").mkdir()
    os.chdir("subdir")

    result = runner.invoke(main, ["dump-prompts"])
    assert result.exit_code == 0
    assert (Path("..") / ".aiautocommit" / "commit_prompt.txt").exists()
    assert not Path(".aiautocommit").exists()


def test_install(runner: CliRunner, git_repo: GitTestMixin) -> None:
    result = runner.invoke(main, ["install"])
    assert result.exit_code == 0
    assert "Installed prepare-commit-msg hook" in result.output
    assert "Set local core.editor=true" in result.output
    assert Path(".git/hooks/prepare-commit-msg").exists()
    editor = subprocess.check_output(
        ["git", "config", "--local", "--get", "core.editor"],
        text=True,
    ).strip()
    assert editor == "true"
    managed = subprocess.check_output(
        ["git", "config", "--local", "--get", "aiautocommit.managedEditor"],
        text=True,
    ).strip()
    assert managed == "true"


def test_install_skip_edit(runner: CliRunner, git_repo: GitTestMixin) -> None:
    result = runner.invoke(main, ["install", "--skip-edit"])
    assert result.exit_code == 0
    assert "Installed prepare-commit-msg hook" in result.output
    assert "Set local core.editor=true" in result.output
    assert Path(".git/hooks/prepare-commit-msg").exists()
    editor = subprocess.check_output(
        ["git", "config", "--local", "--get", "core.editor"],
        text=True,
    ).strip()
    assert editor == "true"


def test_install_no_skip_edit(runner: CliRunner, git_repo: GitTestMixin) -> None:
    result = runner.invoke(main, ["install", "--no-skip-edit"])
    assert result.exit_code == 0
    assert "Installed prepare-commit-msg hook" in result.output
    assert "Set local core.editor=true" not in result.output
    assert Path(".git/hooks/prepare-commit-msg").exists()
    proc = subprocess.run(
        ["git", "config", "--local", "--get", "core.editor"],
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0


def test_install_existing_hook_does_not_modify_core_editor(
    runner: CliRunner, git_repo: GitTestMixin
) -> None:
    hook_path = Path(".git/hooks/prepare-commit-msg")
    hook_path.write_text("#!/bin/sh\necho custom\n")

    result = runner.invoke(main, ["install"])
    assert result.exit_code == 0
    assert "prepare-commit-msg hook already exists" in result.output
    assert "echo custom" in hook_path.read_text()

    proc = subprocess.run(
        ["git", "config", "--local", "--get", "core.editor"],
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0


def test_uninstall_removes_hook_and_unsets_core_editor(
    runner: CliRunner, git_repo: GitTestMixin
) -> None:
    runner.invoke(main, ["install"])
    assert Path(".git/hooks/prepare-commit-msg").exists()

    result = runner.invoke(main, ["uninstall"])
    assert result.exit_code == 0
    assert "Removed prepare-commit-msg hook" in result.output
    assert "Unset local core.editor" in result.output
    assert not Path(".git/hooks/prepare-commit-msg").exists()

    proc = subprocess.run(
        ["git", "config", "--local", "--get", "core.editor"],
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0

    result2 = runner.invoke(main, ["uninstall"])
    assert result2.exit_code == 0
    assert "prepare-commit-msg hook not found" in result2.output


def test_uninstall_refuses_foreign_hook_without_force(
    runner: CliRunner, git_repo: GitTestMixin
) -> None:
    hook_path = Path(".git/hooks/prepare-commit-msg")
    hook_path.write_text("#!/bin/sh\necho custom hook\n")

    result = runner.invoke(main, ["uninstall"])
    assert result.exit_code == 1
    assert "not installed by aiautocommit" in result.output
    assert hook_path.exists()

    forced = runner.invoke(main, ["uninstall", "--force"])
    assert forced.exit_code == 0
    assert not hook_path.exists()


def test_debug_prompt(runner: CliRunner, git_repo: GitTestMixin) -> None:
    git_repo.create_file("test.txt", "content")
    git_repo.git_add("test.txt")
    git_repo.git_commit("First commit\n\nGenerated-by: aiautocommit")

    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()

    result = runner.invoke(main, ["debug-prompt", sha, "test message"])
    assert result.exit_code == 0
    assert "First commit" in result.output
    assert (
        "Generated-by: aiautocommit"
        not in result.output.split("Here is the diff:")[1].split(
            "It was written using"
        )[0]
    )
    assert "test message" in result.output
    assert "git commit message" in result.output


def test_version_option(runner: CliRunner) -> None:
    result = runner.invoke(main, ["--version"])
    assert result.exit_code == 0

    cli_version = get_cli_version()
    model_name = get_model_name()
    assert cli_version in result.output
    assert f"model: {model_name}" in result.output

    if is_local_source_checkout():
        assert cli_version.endswith(".dev")


def test_version_option_configured_model(runner: CliRunner) -> None:
    with patch.dict(os.environ, {"AIAUTOCOMMIT_MODEL": "openai:gpt-4o"}):
        result = runner.invoke(main, ["--version"])

    assert result.exit_code == 0
    assert "model: openai:gpt-4o" in result.output


def test_complete_truncation() -> None:
    with patch("aiautocommit.ai.Agent") as mock_agent_class:
        mock_agent = mock_agent_class.return_value
        mock_agent.run_sync.return_value.output = "Commit message"

        long_diff = "a" * (DEFAULT_PROMPT_CUTOFF + 100)
        complete("prompt", long_diff)

        call_args = mock_agent.run_sync.call_args[0][0]
        assert call_args.startswith(long_diff[:DEFAULT_PROMPT_CUTOFF])
        assert "[diff truncated]" in call_args
        assert "<diff>" not in call_args


def test_complete_truncation_respects_newline_boundary() -> None:
    with patch("aiautocommit.ai.Agent") as mock_agent_class:
        mock_agent = mock_agent_class.return_value
        mock_agent.run_sync.return_value.output = "Commit message"

        diff = "line one\nline two\nline three\nline four"
        complete("prompt", diff, prompt_cutoff=22)

        call_args = mock_agent.run_sync.call_args[0][0]
        assert call_args == "line one\nline two\n\n[diff truncated]"


def test_complete_returns_none() -> None:
    with patch("aiautocommit.ai.Agent") as MockAgent:
        mock_agent_instance = MockAgent.return_value
        mock_result = MagicMock()
        mock_result.output = None
        mock_agent_instance.run_sync.return_value = mock_result
        assert complete("prompt", "diff") == ""


def test_complete_503_graceful_fallback() -> None:
    from pydantic_ai.exceptions import ModelHTTPError

    with patch("aiautocommit.ai.Agent") as mock_agent_class:
        mock_agent = mock_agent_class.return_value
        mock_agent.run_sync.side_effect = ModelHTTPError(
            status_code=503,
            model_name="gemini-3.1-flash-lite-preview",
            body={
                "error": {
                    "code": 503,
                    "message": "This model is currently experiencing high demand.",
                    "status": "UNAVAILABLE",
                }
            },
        )

        result = complete("prompt", "diff")
        assert (
            result
            == "# aiautocommit: AI model unavailable. Falling back to manual message."
        )


def test_format_error_json() -> None:
    assert format_error_json(None) is None
    assert format_error_json({"error": "test"}) == '{\n  "error": "test"\n}'
    assert format_error_json('{"code": 400}') == '{\n  "code": 400\n}'
    assert format_error_json(b'{"bytes": true}') == '{\n  "bytes": true\n}'
    assert format_error_json("plain error text") == "plain error text"


def test_complete_model_http_error_no_body() -> None:
    from pydantic_ai.exceptions import ModelHTTPError

    with patch("aiautocommit.ai.Agent") as mock_agent_class:
        mock_agent = mock_agent_class.return_value
        mock_agent.run_sync.side_effect = ModelHTTPError(
            status_code=500,
            model_name="test-model",
            body=None,
        )
        result = complete("prompt", "diff")
        assert (
            result
            == "# aiautocommit: AI model unavailable. Falling back to manual message."
        )


def test_complete_model_api_error() -> None:
    from pydantic_ai.exceptions import ModelAPIError

    with patch("aiautocommit.ai.Agent") as mock_agent_class:
        mock_agent = mock_agent_class.return_value
        mock_agent.run_sync.side_effect = ModelAPIError(
            model_name="test-model",
            message="Connection failed",
        )
        result = complete("prompt", "diff")
        assert (
            result
            == "# aiautocommit: AI model unavailable. Falling back to manual message."
        )


def test_complete_user_error_as_red_message(
    runner: CliRunner, git_repo: GitTestMixin
) -> None:
    from pydantic_ai.exceptions import UserError

    git_repo.create_file("test.txt", "hello\n")
    git_repo.git_add("test.txt")
    git_repo.cleanup_commit_editmsg()

    with patch("aiautocommit.ai.Agent") as mock_agent_class:
        mock_agent_class.side_effect = UserError(
            "Set the `GOOGLE_API_KEY` environment variable or pass it via "
            "`GoogleProvider(api_key=...)` to use the Gemini API."
        )
        result = runner.invoke(main, ["commit", "--print-message"])

    assert result.exit_code == 1
    assert "GOOGLE_API_KEY" in result.output
    assert "Traceback" not in result.output


def test_complete_user_error_in_hook_mode_falls_back(
    runner: CliRunner, git_repo: GitTestMixin
) -> None:
    from pydantic_ai.exceptions import UserError

    git_repo.create_file("test.txt", "hello\n")
    git_repo.git_add("test.txt")
    msg_file = Path("COMMIT_EDITMSG")
    msg_file.write_text("# Please enter commit message\n")

    with patch("aiautocommit.ai.Agent") as mock_agent_class:
        mock_agent_class.side_effect = UserError("missing API key")
        result = runner.invoke(main, ["commit", "--output-file", str(msg_file)])

    assert result.exit_code == 0
    assert "# aiautocommit: missing API key" in msg_file.read_text()


def test_complete_user_error_raises_user_facing_error() -> None:
    from pydantic_ai.exceptions import UserError

    with patch("aiautocommit.ai.Agent") as mock_agent_class:
        mock_agent_class.side_effect = UserError("missing API key")
        with pytest.raises(UserFacingError, match="missing API key"):
            complete("prompt", "diff")


def test_git_commit() -> None:
    with patch("aiautocommit.git.run_command") as mock_run:
        mock_run.return_value.returncode = 0
        result = git_commit("test message")
        assert result == 0
        mock_run.assert_called_once()
        assert "test message" in mock_run.call_args[0][0]


def test_git_commit_fallback_overrides_core_editor_true(
    git_repo: GitTestMixin,
) -> None:
    subprocess.check_call(["git", "config", "--local", "core.editor", "true"])

    mock_true = MagicMock(returncode=0, stdout="true\n")
    mock_commit = MagicMock(returncode=0, stdout="")

    with (
        patch.dict(os.environ, {"VISUAL": "", "EDITOR": "nano"}),
        patch(
            "aiautocommit.git.run_command", side_effect=[mock_true, mock_commit]
        ) as mock_run,
    ):
        rc = git_commit("# aiautocommit: AI model unavailable.")

    assert rc == 0
    commit_call = mock_run.call_args_list[1]
    assert "--template" in commit_call.args[0]
    assert commit_call.kwargs["env"]["GIT_EDITOR"] == "nano"


def test_git_commit_failure() -> None:
    with patch("aiautocommit.git.run_command") as mock_run:
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_run.return_value = mock_result
        assert git_commit("msg") == 1


def test_get_git_dir_failure() -> None:
    with patch("aiautocommit.utils.run_command") as mock_run:
        mock_run.side_effect = subprocess.CalledProcessError(1, "cmd")
        assert get_git_dir() is None


def test_whitespace_change(runner: CliRunner, git_repo: GitTestMixin) -> None:
    git_repo.create_file("test.txt", "hello\n")
    git_repo.git_add("test.txt")
    git_repo.git_commit("initial")

    git_repo.create_file("test.txt", "hello \n")
    git_repo.git_add("test.txt")
    git_repo.cleanup_commit_editmsg()

    with patch("aiautocommit.ai.Agent") as mock_agent_class:
        result = runner.invoke(main, ["commit", "--print-message"])

    assert result.exit_code == 0
    assert "style: whitespace change" in result.output
    mock_agent_class.assert_not_called()


def test_no_changes(runner: CliRunner, git_repo: GitTestMixin) -> None:
    result = runner.invoke(main, ["commit", "--print-message"])
    assert result.exit_code == 1
    assert "No changes staged" in result.output


def test_no_changes_in_hook_mode_allows_empty_commit(
    runner: CliRunner, git_repo: GitTestMixin
) -> None:
    msg_file = Path("COMMIT_EDITMSG")
    msg_file.write_text("# empty commit\n")
    result = runner.invoke(main, ["commit", "--output-file", str(msg_file)])
    assert result.exit_code == 0
    assert msg_file.read_text() == "# empty commit\n"


def test_static_commit_python(runner: CliRunner, git_repo: GitTestMixin) -> None:
    git_repo.create_file("uv.lock", "content\n")
    git_repo.git_add("uv.lock")
    git_repo.cleanup_commit_editmsg()

    result = runner.invoke(main, ["commit", "--print-message"])
    assert result.exit_code == 0
    assert "chore(deps): update uv.lock" in result.output


def test_static_commit_node(runner: CliRunner, git_repo: GitTestMixin) -> None:
    git_repo.create_file("package-lock.json", "content\n")
    git_repo.git_add("package-lock.json")
    git_repo.cleanup_commit_editmsg()

    result = runner.invoke(main, ["commit", "--print-message"])
    assert result.exit_code == 0
    assert "chore(deps): update package-lock.json" in result.output


@pytest.mark.parametrize(
    "lock_file",
    ["Cargo.lock", "go.sum", "bun.lock", "pdm.lock", "flake.lock"],
)
def test_static_commit_all_lockfiles_via_cli(
    runner: CliRunner, git_repo: GitTestMixin, lock_file: str
) -> None:
    git_repo.create_file(lock_file, "content\n")
    git_repo.git_add(lock_file)
    git_repo.cleanup_commit_editmsg()

    with patch("aiautocommit.ai.Agent") as mock_agent_class:
        result = runner.invoke(main, ["commit", "--print-message"])

    assert result.exit_code == 0
    assert f"chore(deps): update {lock_file}" in result.output
    mock_agent_class.assert_not_called()


def test_custom_excluded_only_file_does_not_error(
    runner: CliRunner, git_repo: GitTestMixin
) -> None:
    config_dir = Path("config")
    config_dir.mkdir()
    (config_dir / "excluded_files.txt").write_text("*.generated.sql\n")
    (config_dir / "commit_prompt.txt").write_text("prompt")

    git_repo.create_file("schema.generated.sql", "CREATE TABLE t (id INT);\n")
    git_repo.git_add("schema.generated.sql")
    git_repo.cleanup_commit_editmsg()

    result = runner.invoke(
        main, ["commit", "--print-message", "--config-dir", str(config_dir)]
    )
    assert result.exit_code == 0
    assert "chore: update schema.generated.sql" in result.output


def test_static_commit_mixed_cli(runner: CliRunner, git_repo: GitTestMixin) -> None:
    git_repo.create_file("uv.lock", "content\n")
    git_repo.create_file("package-lock.json", "content\n")
    git_repo.git_add("uv.lock")
    git_repo.git_add("package-lock.json")
    git_repo.cleanup_commit_editmsg()

    result = runner.invoke(main, ["commit", "--print-message"])
    assert result.exit_code == 0
    assert "chore(deps): update lock files" in result.output


def test_lock_file_not_excluded(runner: CliRunner, git_repo: GitTestMixin) -> None:
    config_dir = Path("config")
    config_dir.mkdir()
    (config_dir / "excluded_files.txt").write_text("")
    (config_dir / "commit_prompt.txt").write_text("Write 'AI message'")

    git_repo.create_file("uv.lock", "content\n")
    git_repo.git_add("uv.lock")
    git_repo.cleanup_commit_editmsg()

    with patch("aiautocommit.cli.generate_commit_message", return_value="AI message"):
        result = runner.invoke(
            main, ["commit", "--print-message", "--config-dir", str(config_dir)]
        )

    assert result.exit_code == 0
    assert "AI message" in result.output


def test_static_commit_terraform(runner: CliRunner, git_repo: GitTestMixin) -> None:
    git_repo.create_file(".terraform.lock.hcl", "content\n")
    git_repo.git_add(".terraform.lock.hcl")
    git_repo.cleanup_commit_editmsg()

    result = runner.invoke(main, ["commit", "--print-message"])
    assert result.exit_code == 0
    assert "chore(deps): update .terraform.lock.hcl" in result.output


def test_commit_binary_file(runner: CliRunner, git_repo: GitTestMixin) -> None:
    binary_path = Path("test.bin")
    binary_path.write_bytes(b"\x80\x81\x82")
    git_repo.git_add("test.bin")

    result = runner.invoke(main, ["commit", "--print-message"])
    assert "aiautocommit does not support binary files" in result.output
    assert result.exit_code == 0


def test_commit_binary_file_exit_path(
    runner: CliRunner, git_repo: GitTestMixin
) -> None:
    with patch(
        "aiautocommit.cli.get_diff",
        side_effect=UnicodeDecodeError("codec", b"", 0, 1, "reason"),
    ):
        result = runner.invoke(main, ["commit"])
        assert result.exit_code == 1
        assert "does not support binary files" in result.output


def test_commit_no_internet(runner: CliRunner, git_repo: GitTestMixin) -> None:
    git_repo.create_file("test.py", "print('hello')")
    git_repo.git_add("test.py")

    with (
        patch("aiautocommit.cli.get_diff", return_value="some diff"),
        patch(
            "aiautocommit.cli.wait_for_internet_connection",
            side_effect=ConnectionError("No internet"),
        ),
    ):
        result = runner.invoke(main, ["commit", "--print-message"])
        assert result.exit_code == 0
        assert "no internet connection" in result.output


def test_commit_local_model_skips_internet_check(
    runner: CliRunner, git_repo: GitTestMixin
) -> None:
    git_repo.create_file("test.py", "print('hello')")
    git_repo.git_add("test.py")

    with (
        patch.dict(os.environ, {"AIAUTOCOMMIT_MODEL": "ollama:llama3"}),
        patch(
            "aiautocommit.cli.wait_for_internet_connection",
            side_effect=AssertionError("should not check internet for ollama"),
        ),
        patch("aiautocommit.cli.generate_commit_message", return_value="feat: local"),
    ):
        result = runner.invoke(main, ["commit", "--print-message"])
        assert result.exit_code == 0
        assert "feat: local" in result.output


def test_commit_empty_message(runner: CliRunner, git_repo: GitTestMixin) -> None:
    git_repo.create_file("test.py", "print('hello')")
    git_repo.git_add("test.py")

    with patch("aiautocommit.cli.generate_commit_message", return_value=""):
        result = runner.invoke(main, ["commit", "--output-file", "out.txt"])
        assert result.exit_code == 0


def test_commit_performs_git_commit(runner: CliRunner, git_repo: GitTestMixin) -> None:
    git_repo.create_file("test.py", "print('hello')")
    git_repo.git_add("test.py")
    with (
        patch("aiautocommit.cli.generate_commit_message", return_value="feat: test"),
        patch("aiautocommit.cli.git_commit", return_value=0) as mock_commit,
    ):
        result = runner.invoke(main, ["commit"])
        assert result.exit_code == 0
        assert mock_commit.called


def test_commit_with_output_file(runner: CliRunner, git_repo: GitTestMixin) -> None:
    git_repo.create_file("test.py", "print('hello')")
    git_repo.git_add("test.py")
    with patch("aiautocommit.cli.generate_commit_message", return_value="feat: test"):
        result = runner.invoke(main, ["commit", "--output-file", "out.txt"])
        assert result.exit_code == 0
        assert Path("out.txt").read_text() == "feat: test"


def test_commit_with_existing_output_file(
    runner: CliRunner, git_repo: GitTestMixin
) -> None:
    git_repo.create_file("test.py", "print('hello')")
    git_repo.git_add("test.py")
    out_path = Path("out.txt")
    out_path.write_text("# existing content")
    with patch("aiautocommit.cli.generate_commit_message", return_value="feat: test"):
        result = runner.invoke(main, ["commit", "--output-file", "out.txt"])
        assert result.exit_code == 0
        assert out_path.read_text() == "feat: test\n\n# existing content"


def test_commit_reversion_exit(runner: CliRunner) -> None:
    with patch("aiautocommit.cli.is_reversion", return_value=True):
        result = runner.invoke(main, ["commit"])
        assert result.exit_code == 0


def test_main_default_invoke() -> None:
    from aiautocommit.cli import commit

    mock_ctx = MagicMock()
    mock_ctx.invoked_subcommand = None
    assert main.callback is not None
    with patch("click.get_current_context", return_value=mock_ctx):
        main.callback()
        mock_ctx.invoke.assert_called_with(commit)


@pytest.mark.parametrize(
    "commit_source",
    [None, "", "   ", "{2}", "{10}"],
)
def test_should_skip_commit_source_false(commit_source: str | None) -> None:
    assert should_skip_commit_source(commit_source) is False


@pytest.mark.parametrize(
    "commit_source",
    ["message", "commit", "merge", "squash", "template"],
)
def test_should_skip_commit_source_true(commit_source: str) -> None:
    assert should_skip_commit_source(commit_source) is True


def test_should_skip_commit_source_template_comment_only_vs_prefilled(
    tmp_path: Path,
) -> None:
    comment_only = tmp_path / "comment_template.txt"
    comment_only.write_text("# Ticket: \n# Please follow style\n")
    assert should_skip_commit_source("template", comment_only) is False

    prefilled = tmp_path / "prefilled_template.txt"
    prefilled.write_text("feat: prefilled subject\n# guide\n")
    assert should_skip_commit_source("template", prefilled) is True


@pytest.mark.parametrize(
    "commit_source",
    ["message", "commit", "merge", "squash"],
)
def test_commit_skips_when_commit_source_supplied(
    runner: CliRunner, git_repo: GitTestMixin, commit_source: str
) -> None:
    msg_file = Path("COMMIT_EDITMSG")
    original_bytes = b"manual commit message\n\n# untouched\n"
    msg_file.write_bytes(original_bytes)

    with (
        patch("aiautocommit.cli.is_reversion") as mock_is_reversion,
        patch("aiautocommit.cli.get_diff") as mock_get_diff,
        patch("aiautocommit.cli.generate_commit_message") as mock_generate,
    ):
        result = runner.invoke(
            main,
            [
                "commit",
                "--output-file",
                str(msg_file),
                "--commit-source",
                commit_source,
            ],
        )

    assert result.exit_code == 0
    assert msg_file.read_bytes() == original_bytes
    mock_is_reversion.assert_not_called()
    mock_get_diff.assert_not_called()
    mock_generate.assert_not_called()


def test_commit_generates_for_comment_only_template(
    runner: CliRunner, git_repo: GitTestMixin
) -> None:
    git_repo.create_file("test.py", "print('hello')\n")
    git_repo.git_add("test.py")

    msg_file = Path("COMMIT_EDITMSG")
    msg_file.write_text("# Commit template guide\n")

    with (
        patch(
            "aiautocommit.cli.get_diff", return_value="diff --git a/test.py b/test.py"
        ),
        patch(
            "aiautocommit.cli.generate_commit_message",
            return_value="feat: add greeting",
        ),
    ):
        result = runner.invoke(
            main,
            [
                "commit",
                "--output-file",
                str(msg_file),
                "--commit-source",
                "template",
            ],
        )

    assert result.exit_code == 0
    assert msg_file.read_text() == "feat: add greeting\n\n# Commit template guide\n"


@pytest.mark.parametrize(
    "commit_source",
    ["{2}", ""],
)
def test_commit_generates_for_empty_or_placeholder_commit_source(
    runner: CliRunner, git_repo: GitTestMixin, commit_source: str
) -> None:
    git_repo.create_file("test.py", "print('hello')\n")
    git_repo.git_add("test.py")

    msg_file = Path("COMMIT_EDITMSG")
    msg_file.write_text("# Please enter the commit message\n")

    with (
        patch(
            "aiautocommit.cli.get_diff", return_value="diff --git a/test.py b/test.py"
        ) as mock_get_diff,
        patch(
            "aiautocommit.cli.generate_commit_message",
            return_value="feat: add greeting",
        ) as mock_generate,
    ):
        result = runner.invoke(
            main,
            [
                "commit",
                "--output-file",
                str(msg_file),
                "--commit-source",
                commit_source,
            ],
        )

    assert result.exit_code == 0
    assert mock_get_diff.called
    assert mock_generate.call_args.args[0] == "diff --git a/test.py b/test.py"
    assert (
        msg_file.read_text()
        == "feat: add greeting\n\n# Please enter the commit message\n"
    )
