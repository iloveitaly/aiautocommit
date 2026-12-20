import logging
import os
from unittest.mock import patch

from aiautocommit import update_env_variables
from aiautocommit.log import ignore_log_level_env, setup_logging


def test_default_log_level() -> None:
    with patch.dict(os.environ, {}, clear=True):
        setup_logging()
        assert logging.getLogger().level == logging.WARNING
        assert os.environ.get("LOG_LEVEL") == "WARNING"


def test_plain_log_level_ignored() -> None:
    with patch.dict(
        os.environ,
        {"LOG_LEVEL": "DEBUG"},
        clear=True,
    ):
        setup_logging()
        assert logging.getLogger().level == logging.WARNING
        assert os.environ.get("LOG_LEVEL") == "WARNING"


def test_aiautocommit_log_level_respected() -> None:
    with patch.dict(
        os.environ,
        {"AIAUTOCOMMIT_LOG_LEVEL": "DEBUG"},
        clear=True,
    ):
        setup_logging()
        assert logging.getLogger().level == logging.DEBUG
        assert os.environ.get("LOG_LEVEL") == "DEBUG"


def test_aiautocommit_log_level_precedence_over_plain() -> None:
    with patch.dict(
        os.environ,
        {"LOG_LEVEL": "DEBUG", "AIAUTOCOMMIT_LOG_LEVEL": "WARNING"},
        clear=True,
    ):
        setup_logging()
        assert logging.getLogger().level == logging.WARNING
        assert os.environ.get("LOG_LEVEL") == "WARNING"


def test_update_env_variables_skips_log_level() -> None:
    with patch.dict(
        os.environ,
        {"AIAUTOCOMMIT_LOG_LEVEL": "DEBUG"},
        clear=True,
    ):
        update_env_variables()
        assert os.environ.get("LOG_LEVEL") is None


def test_ignore_log_level_env() -> None:
    with patch.dict(os.environ, {"LOG_LEVEL": "DEBUG"}, clear=True):
        ignore_log_level_env()
        assert os.environ.get("LOG_LEVEL") == "WARNING"

    with patch.dict(os.environ, {}, clear=True):
        ignore_log_level_env()
        assert os.environ.get("LOG_LEVEL") == "WARNING"

    with patch.dict(
        os.environ,
        {"LOG_LEVEL": "INFO", "AIAUTOCOMMIT_LOG_LEVEL": "DEBUG"},
        clear=True,
    ):
        ignore_log_level_env()
        assert os.environ.get("LOG_LEVEL") == "DEBUG"
