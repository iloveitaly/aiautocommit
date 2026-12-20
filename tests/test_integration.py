import os
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from aiautocommit import DEFAULT_MODEL_NAME, main

from tests.utils import GitTestMixin


@pytest.mark.integration
class TestIntegration(GitTestMixin):
    @pytest.fixture(autouse=True)
    def setup(self) -> None:
        self.runner = CliRunner()
        self.model_name = os.environ.get("AIAUTOCOMMIT_MODEL", DEFAULT_MODEL_NAME)

        if any(
            os.environ.get(key)
            for key in (
                "OPENAI_API_KEY",
                "GEMINI_API_KEY",
                "GOOGLE_API_KEY",
                "ANTHROPIC_API_KEY",
                "AIAUTOCOMMIT_AI_KEY",
            )
        ):
            return

        if bool(os.environ.get("AZURE_OPENAI_API_KEY")) and bool(
            os.environ.get("AZURE_OPENAI_ENDPOINT")
        ):
            if not self.model_name.startswith("azure:"):
                pytest.skip(
                    "Azure keys present but AIAUTOCOMMIT_MODEL not set to 'azure:<deployment>'. Skipping integration test."
                )
        else:
            pytest.skip("No valid API key set, skipping integration test")

    def test_full_generation_cycle(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """
        Test the full cycle with a real LLM call.
        This verifies that pydantic-ai is correctly configured and can talk to the configured AI provider.
        """
        monkeypatch.chdir(tmp_path)
        with patch.dict(os.environ, {"AIAUTOCOMMIT_MODEL": self.model_name}):
            self.init_repo()

            self.create_file("main.py", "print('hello world')\n")
            self.git_add("main.py")
            self.git_commit("initial commit")

            self.create_file("main.py", "print('hello universe')\n")
            self.git_add("main.py")

            result = self.runner.invoke(
                main,
                ["commit", "--print-message"],
                env={"AIAUTOCOMMIT_LOG_LEVEL": "DEBUG", **os.environ},
            )

            assert result.exit_code == 0
            message = result.output.strip()
            assert message
            assert not message.startswith("# aiautocommit:")
            assert message != "style: whitespace change"
