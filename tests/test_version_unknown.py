import os
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from unittest.mock import patch

import pytest

from aiautocommit.cli import setup_runtime
from aiautocommit.config import UserFacingError, config_search_paths, get_prompt_cutoff
from aiautocommit.version import get_cli_version, get_installed_version


def test_version_unknown() -> None:
    with patch("importlib.metadata.version", side_effect=PackageNotFoundError):
        assert get_installed_version() == "unknown"
        assert get_cli_version() == "unknown"


def test_config_paths_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    with patch.dict(os.environ, {"AIAUTOCOMMIT_CONFIG": "/tmp/custom_config"}):
        paths = config_search_paths()
        assert Path("/tmp/custom_config") in paths


def test_resource_warning_suppression() -> None:
    with patch.dict(os.environ, {}, clear=True):
        with patch("aiautocommit.cli.warnings.filterwarnings") as mock_filterwarnings:
            setup_runtime()
            mock_filterwarnings.assert_called_once_with(
                "ignore", category=ResourceWarning
            )


def test_resource_warning_not_suppressed() -> None:
    with patch.dict(os.environ, {"AIAUTOCOMMIT_LOG_PATH": "/tmp/test.log"}):
        with patch("aiautocommit.cli.warnings.filterwarnings") as mock_filterwarnings:
            setup_runtime()
            assert not mock_filterwarnings.called


def test_log_path_env() -> None:
    with patch.dict(os.environ, {"AIAUTOCOMMIT_LOG_PATH": "/tmp/test.log"}):
        setup_runtime()
        assert os.environ["PYTHON_LOG_PATH"] == "/tmp/test.log"


def test_invalid_prompt_cutoff_raises_user_facing_error() -> None:
    with patch.dict(os.environ, {"AIAUTOCOMMIT_PROMPT_CUTOFF": "not-an-int"}):
        with pytest.raises(UserFacingError, match="AIAUTOCOMMIT_PROMPT_CUTOFF"):
            get_prompt_cutoff()

    with patch.dict(os.environ, {"AIAUTOCOMMIT_PROMPT_CUTOFF": "-5"}):
        with pytest.raises(UserFacingError, match="AIAUTOCOMMIT_PROMPT_CUTOFF"):
            get_prompt_cutoff()

    with patch.dict(os.environ, {"AIAUTOCOMMIT_PROMPT_CUTOFF": "*"}):
        assert get_prompt_cutoff() is None
