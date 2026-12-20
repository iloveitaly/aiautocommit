import logging
import os
import warnings
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from tests.utils import GitTestMixin


@pytest.fixture(autouse=True)
def clean_env(tmp_path: Path, request: pytest.FixtureRequest):
    """Isolate environment variables, XDG config, logger level, and warning filters."""
    old_env = os.environ.copy()
    old_level = logging.getLogger().level

    # integration tests need the caller's AIAUTOCOMMIT_* API key and config
    if request.node.get_closest_marker("integration") is None:
        for key in list(os.environ.keys()):
            if key.startswith("AIAUTOCOMMIT_"):
                del os.environ[key]

    # Prevent user-level ~/.config/aiautocommit from leaking into tests
    os.environ["XDG_CONFIG_HOME"] = str(tmp_path / "xdg_config")

    with warnings.catch_warnings():
        yield

    os.environ.clear()
    os.environ.update(old_env)
    logging.getLogger().setLevel(old_level)


@pytest.fixture(autouse=True)
def internet_connection_available():
    with patch("aiautocommit.cli.wait_for_internet_connection"):
        yield


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def git_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitTestMixin:
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    monkeypatch.chdir(repo_dir)
    mixin = GitTestMixin()
    mixin.init_repo()
    return mixin
