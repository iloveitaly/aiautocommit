import os
from unittest.mock import patch

from aiautocommit.config import update_env_variables


def test_universal_ai_key_mapping() -> None:
    test_cases = [
        ("openai:gpt-4", "OPENAI_API_KEY"),
        ("anthropic:claude-3", "ANTHROPIC_API_KEY"),
        ("gemini:gemini-1.5-pro", "GOOGLE_API_KEY"),
        ("google:gemini-3-flash", "GOOGLE_API_KEY"),
        ("google-gla:gemini-3-flash", "GOOGLE_API_KEY"),
        ("google-vertex:gemini-3-flash", "GOOGLE_API_KEY"),
        ("azure:gpt-4", "AZURE_OPENAI_API_KEY"),
        ("groq:llama3", "GROQ_API_KEY"),
        ("openrouter:anthropic/claude-sonnet-4", "OPENROUTER_API_KEY"),
        ("deepseek:deepseek-chat", "DEEPSEEK_API_KEY"),
        ("xai:grok-3", "XAI_API_KEY"),
    ]

    for model, target_var in test_cases:
        with patch.dict(
            os.environ,
            {"AIAUTOCOMMIT_AI_KEY": "test-key-123", "AIAUTOCOMMIT_MODEL": model},
            clear=True,
        ):
            update_env_variables()
            assert os.environ.get(target_var) == "test-key-123", (
                f"Failed for model {model}"
            )


def test_ai_key_precedence() -> None:
    with patch.dict(
        os.environ,
        {
            "AIAUTOCOMMIT_AI_KEY": "universal-key",
            "AIAUTOCOMMIT_OPENAI_API_KEY": "specific-key",
            "AIAUTOCOMMIT_MODEL": "openai:gpt-4",
        },
        clear=True,
    ):
        update_env_variables()
        assert os.environ.get("OPENAI_API_KEY") == "specific-key"


def test_standard_key_precedence() -> None:
    with patch.dict(
        os.environ,
        {
            "AIAUTOCOMMIT_AI_KEY": "universal-key",
            "OPENAI_API_KEY": "existing-key",
            "AIAUTOCOMMIT_MODEL": "openai:gpt-4",
        },
        clear=True,
    ):
        update_env_variables()
        assert os.environ.get("OPENAI_API_KEY") == "existing-key"


def test_google_ai_key_respects_existing_gemini_api_key() -> None:
    with patch.dict(
        os.environ,
        {
            "AIAUTOCOMMIT_AI_KEY": "universal-key",
            "GEMINI_API_KEY": "existing-gemini-key",
            "AIAUTOCOMMIT_MODEL": "google:gemini-helium",
        },
        clear=True,
    ):
        update_env_variables()
        assert "GOOGLE_API_KEY" not in os.environ
        assert os.environ["GEMINI_API_KEY"] == "existing-gemini-key"


def test_update_env_variables_does_not_leak_internal_settings() -> None:
    with patch.dict(
        os.environ,
        {
            "AIAUTOCOMMIT_MODEL": "openai:gpt-4o",
            "AIAUTOCOMMIT_AI_KEY": "secret-key",
            "AIAUTOCOMMIT_CONFIG": "/tmp/custom",
            "AIAUTOCOMMIT_LOG_LEVEL": "DEBUG",
            "AIAUTOCOMMIT_LOG_PATH": "/tmp/log.txt",
            "AIAUTOCOMMIT_PROMPT_CUTOFF": "5000",
            "AIAUTOCOMMIT_INCLUDE_PR_CONTEXT": "true",
            "AIAUTOCOMMIT_OPENAI_BASE_URL": "https://api.example.com/v1",
        },
        clear=True,
    ):
        update_env_variables()
        for leaked in (
            "MODEL",
            "AI_KEY",
            "CONFIG",
            "LOG_LEVEL",
            "LOG_PATH",
            "PROMPT_CUTOFF",
            "INCLUDE_PR_CONTEXT",
        ):
            assert leaked not in os.environ
        assert os.environ["OPENAI_BASE_URL"] == "https://api.example.com/v1"
        assert os.environ["OPENAI_API_KEY"] == "secret-key"
