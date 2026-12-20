import os
from unittest.mock import MagicMock, patch

import pytest

from aiautocommit.internet import (
    is_internet_connected,
    is_local_model,
    wait_for_internet_connection,
)


@patch("aiautocommit.internet.socket.create_connection")
def test_is_internet_connected_success(mock_create_connection: MagicMock) -> None:
    mock_create_connection.return_value.__enter__.return_value = None
    assert is_internet_connected() is True


@patch("aiautocommit.internet.socket.create_connection")
def test_is_internet_connected_failure(mock_create_connection: MagicMock) -> None:
    mock_create_connection.side_effect = OSError("no connection")
    assert is_internet_connected() is False


@patch("aiautocommit.internet.is_internet_connected")
def test_wait_for_internet_connection_success(mock_connected: MagicMock) -> None:
    mock_connected.return_value = True
    wait_for_internet_connection()
    assert mock_connected.called


@patch("aiautocommit.internet.is_internet_connected")
@patch("aiautocommit.internet.MAX_WAIT_TIME", 0.05)
def test_wait_for_internet_connection_failure(mock_connected: MagicMock) -> None:
    mock_connected.return_value = False

    with pytest.raises(ConnectionError, match="no internet connection"):
        wait_for_internet_connection()


def test_is_local_model() -> None:
    assert is_local_model("ollama:llama3") is True
    assert is_local_model("google:gemini-helium") is False

    with patch.dict(os.environ, {"OPENAI_BASE_URL": "http://localhost:11434/v1"}):
        assert is_local_model("openai:qwen2.5") is True
