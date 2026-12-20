import os
import socket
import time
from urllib.parse import urlparse

MAX_WAIT_TIME = 2.0
SOCKET_TIMEOUT = 1.0
CHECK_HOST = "google.com"
CHECK_PORT = 443

_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


def is_local_model(model_name: str) -> bool:
    """Return True if the configured model points to a local inference endpoint."""
    provider = model_name.split(":", 1)[0]
    if provider == "ollama":
        return True

    for env_var in ("OPENAI_BASE_URL", "OLLAMA_BASE_URL"):
        raw_url = os.environ.get(env_var)
        if raw_url is None or not raw_url:
            continue
        parsed = urlparse(raw_url)
        if parsed.hostname in _LOCAL_HOSTS:
            return True

    return False


def is_internet_connected(timeout: float = SOCKET_TIMEOUT) -> bool:
    """Return True if a TCP connection to the connectivity check endpoint succeeds."""
    try:
        with socket.create_connection((CHECK_HOST, CHECK_PORT), timeout=timeout):
            return True
    except OSError:
        return False


def wait_for_internet_connection() -> None:
    """Poll for internet connectivity with exponential backoff up to MAX_WAIT_TIME."""
    deadline = time.perf_counter() + float(MAX_WAIT_TIME)
    delay = 0.1

    while True:
        remaining = deadline - time.perf_counter()
        attempt_timeout = min(SOCKET_TIMEOUT, max(0.05, remaining))

        if is_internet_connected(timeout=attempt_timeout):
            return

        remaining = deadline - time.perf_counter()
        if remaining <= 0:
            raise ConnectionError("no internet connection")

        time.sleep(min(delay, remaining))
        delay *= 2
