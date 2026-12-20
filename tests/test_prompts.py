import os
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from aiautocommit.config import config_search_paths, load_prompt_config

from tests.utils import GitTestMixin


def test_configure_prompts_custom(git_repo: GitTestMixin) -> None:
    config_dir = Path("custom_config")
    config_dir.mkdir()
    (config_dir / "commit_prompt.txt").write_text("custom prompt")

    config = load_prompt_config(config_dir=config_dir)
    assert config.commit_prompt == "custom prompt"


def test_configure_prompts_custom_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    custom_dir = tmp_path / "custom_config"
    custom_dir.mkdir()
    (custom_dir / "commit_prompt.txt").write_text("custom prompt")
    (custom_dir / "excluded_files.txt").write_text("file1\nfile2")
    (custom_dir / "commit_suffix.txt").write_text("custom suffix")

    config = load_prompt_config(config_dir=custom_dir)

    assert config.commit_prompt == "custom prompt"
    assert config.excluded_files == ["file1", "file2"]
    assert config.commit_suffix == "custom suffix"


def test_configure_prompts_no_config() -> None:
    config = load_prompt_config(search_paths=[Path("/non/existent/path")])
    assert config.commit_prompt == ""
    assert config.excluded_files == []
    assert config.commit_suffix == ""


def test_configure_prompts_does_not_mutate_search_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    custom = tmp_path / "custom"
    custom.mkdir()
    before = config_search_paths()
    load_prompt_config(config_dir=custom)
    after = config_search_paths()
    assert custom not in before
    assert custom not in after


def test_configure_prompts_partial_dir_falls_back_for_exclusions_and_suffix(
    git_repo: GitTestMixin,
) -> None:
    local_dir = Path(".aiautocommit")
    local_dir.mkdir()
    (local_dir / "commit_prompt.txt").write_text("repo custom prompt")

    config = load_prompt_config()
    assert config.commit_prompt == "repo custom prompt"
    assert "uv.lock" in config.excluded_files
    assert config.commit_suffix == "Generated-by: aiautocommit"


def test_configure_prompts_from_subdirectory(git_repo: GitTestMixin) -> None:
    config_dir = Path(".aiautocommit")
    config_dir.mkdir()
    (config_dir / "commit_prompt.txt").write_text("from repo root")

    nested = Path("src/pkg")
    nested.mkdir(parents=True)
    os.chdir(nested)

    config = load_prompt_config()
    assert config.commit_prompt == "from repo root"


def test_configure_prompts_appends_file_from_subdirectory(
    git_repo: GitTestMixin,
) -> None:
    Path(".aiautocommit").write_text("Always mention JIRA tickets")

    nested = Path("src/pkg")
    nested.mkdir(parents=True)
    os.chdir(nested)

    config = load_prompt_config()
    assert "Always mention JIRA tickets" in config.commit_prompt
    assert "<project_instructions>" in config.commit_prompt
    assert "</project_instructions>" in config.commit_prompt


def test_configure_prompts_with_examples_numeric_order(
    git_repo: GitTestMixin,
) -> None:
    config_dir = Path("examples_config")
    config_dir.mkdir()
    (config_dir / "commit_prompt.txt").write_text("base prompt")
    examples_dir = config_dir / "examples"
    examples_dir.mkdir()
    (examples_dir / "example_1.md").write_text("example 1 content")
    (examples_dir / "example_2.md").write_text("example 2 content")
    (examples_dir / "example_10.md").write_text("example 10 content")

    config = load_prompt_config(config_dir=config_dir)

    assert "base prompt" in config.commit_prompt
    assert config.commit_prompt.index("example 1 content") < config.commit_prompt.index(
        "example 2 content"
    )
    assert config.commit_prompt.index("example 2 content") < config.commit_prompt.index(
        "example 10 content"
    )
    assert config.commit_prompt.index("<examples>") < config.commit_prompt.index(
        "example 1 content"
    )
    assert config.commit_prompt.index(
        "example 10 content"
    ) < config.commit_prompt.index("</examples>")


def test_configure_prompts_uses_worktree_root(
    git_repo: GitTestMixin, tmp_path: Path
) -> None:
    git_repo.create_file("README", "main")
    git_repo.git_add("README")
    git_repo.git_commit("init")

    Path(".aiautocommit").mkdir()
    (Path(".aiautocommit") / "commit_prompt.txt").write_text("main repo prompt")

    worktree = tmp_path / "worktree"
    subprocess.check_call(["git", "worktree", "add", str(worktree), "-b", "feature"])

    wt_config = worktree / ".aiautocommit"
    wt_config.mkdir()
    (wt_config / "commit_prompt.txt").write_text("worktree prompt")

    nested = worktree / "nested"
    nested.mkdir()
    os.chdir(nested)

    config = load_prompt_config()
    assert config.commit_prompt == "worktree prompt"


def test_configure_prompts_worktree_ignores_main_repo_config(
    git_repo: GitTestMixin, tmp_path: Path
) -> None:
    git_repo.create_file("README", "main")
    git_repo.git_add("README")
    git_repo.git_commit("init")

    Path(".aiautocommit").mkdir()
    (Path(".aiautocommit") / "commit_prompt.txt").write_text("main repo prompt")

    worktree = tmp_path / "worktree"
    subprocess.check_call(["git", "worktree", "add", str(worktree), "-b", "other"])

    os.chdir(worktree)

    config = load_prompt_config()
    assert "main repo prompt" not in config.commit_prompt


def test_config_search_paths_env_ordering(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    custom = tmp_path / "custom_env_dir"
    xdg = tmp_path / "xdg"
    with patch.dict(
        os.environ,
        {
            "AIAUTOCOMMIT_CONFIG": str(custom),
            "XDG_CONFIG_HOME": str(xdg),
        },
    ):
        paths = config_search_paths()

    assert paths.index(tmp_path / ".aiautocommit") < paths.index(custom)
    assert paths.index(custom) < paths.index(xdg / "aiautocommit")
