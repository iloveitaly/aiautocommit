from unittest.mock import patch

from aiautocommit.ai import generate_commit_message
from aiautocommit.config import PromptConfig


def test_generate_commit_message_empty_diff() -> None:
    assert generate_commit_message("", PromptConfig()) == ""


def test_generate_commit_message_empty_completion() -> None:
    with patch("aiautocommit.ai.complete", return_value=""):
        assert generate_commit_message("some diff", PromptConfig()) == ""


def test_generate_commit_message_quoted_empty() -> None:
    with patch("aiautocommit.ai.complete", return_value='""'):
        assert generate_commit_message("some diff", PromptConfig()) == ""


def test_generate_commit_message_with_suffix() -> None:
    config = PromptConfig(commit_suffix=" [suffix]")
    with patch("aiautocommit.ai.complete", return_value="feat: test"):
        assert (
            generate_commit_message("some diff", config) == "feat: test\n\n\n[suffix]"
        )


def test_generate_commit_message_injects_xml_repo_information() -> None:
    captured: dict[str, str] = {}

    def fake_complete(prompt: str, diff: str, **_kwargs: object) -> str:
        captured["prompt"] = prompt
        captured["diff"] = diff
        return "feat: test"

    config = PromptConfig(
        commit_prompt="base prompt\n\n<examples>\nexample\n</examples>",
        commit_suffix="",
    )

    with (
        patch("aiautocommit.ai.complete", side_effect=fake_complete),
        patch("aiautocommit.ai.get_current_branch", return_value="feature/xml-tags"),
        patch("aiautocommit.ai.get_pull_request_context", return_value=None),
    ):
        generate_commit_message("some diff", config)

    prompt = captured["prompt"]
    assert captured["diff"] == "some diff"
    assert prompt.startswith("base prompt")
    assert "<examples>" in prompt
    assert prompt.index("</examples>") < prompt.index("<repo_information>")
    assert "<branch>feature/xml-tags</branch>" in prompt
    assert "## Repo Information" not in prompt


def test_generate_commit_message_appends_repo_information_without_examples() -> None:
    captured: dict[str, str] = {}

    def fake_complete(prompt: str, diff: str, **_kwargs: object) -> str:
        captured["prompt"] = prompt
        captured["diff"] = diff
        return "feat: test"

    config = PromptConfig(commit_prompt="base prompt only", commit_suffix="")

    with (
        patch("aiautocommit.ai.complete", side_effect=fake_complete),
        patch("aiautocommit.ai.get_current_branch", return_value="main"),
        patch(
            "aiautocommit.ai.get_pull_request_context",
            return_value="<pull_request_title>PR #1: title</pull_request_title>\n",
        ),
    ):
        generate_commit_message("some diff", config)

    prompt = captured["prompt"]
    assert captured["diff"] == "some diff"
    assert prompt.startswith("base prompt only")
    assert "<branch>main</branch>" in prompt
    assert "<pull_request_title>PR #1: title</pull_request_title>" in prompt
    assert prompt.index("</repo_information>") > prompt.index(
        "<pull_request_title>PR #1: title</pull_request_title>"
    )
    assert "## Repo Information" not in prompt
