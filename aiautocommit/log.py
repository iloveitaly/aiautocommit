import logging
import os
import sys

import structlog
from structlog_config import LoggerWithContext, configure_logger

DEFAULT_LOG_LEVEL = "WARNING"


def ignore_log_level_env() -> None:
    """
    Ensure structlog-config only respects AIAUTOCOMMIT_LOG_LEVEL, not a generic LOG_LEVEL.
    Defaults to WARNING when AIAUTOCOMMIT_LOG_LEVEL is not set.
    """
    level = os.environ.get("AIAUTOCOMMIT_LOG_LEVEL")
    if level is not None and level:
        os.environ["LOG_LEVEL"] = level
    else:
        os.environ["LOG_LEVEL"] = DEFAULT_LOG_LEVEL


def setup_logging() -> LoggerWithContext:
    # Map AIAUTOCOMMIT_LOG_PATH to PYTHON_LOG_PATH for structlog-config
    log_path = os.environ.get("AIAUTOCOMMIT_LOG_PATH")
    if log_path is not None and log_path:
        os.environ["PYTHON_LOG_PATH"] = log_path

    # Suppress verbose INFO and AFC advisory WARNING logs from google_genai
    logging.getLogger("google_genai.models").setLevel(logging.ERROR)

    # Suppress noisy HTTP request logging:
    # - httpx is an optional extra in google-genai 3.x (or pulled in via logfire[httpx])
    # - httpx2 is used by google-genai 3.x, pydantic-ai-slim, openai, anthropic, and genai-prices
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpx2").setLevel(logging.WARNING)

    ignore_log_level_env()

    configured = configure_logger(
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr)
    )
    return configured


log = structlog.get_logger()
