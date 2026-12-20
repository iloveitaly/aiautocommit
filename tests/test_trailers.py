import subprocess
from unittest.mock import patch

from aiautocommit.ai import generate_commit_message
from aiautocommit.config import PromptConfig
from aiautocommit.git import apply_commit_suffix, is_git_trailer, strip_commit_suffix


def git_parse_trailers(message: str) -> list[str]:
    parsed = subprocess.check_output(
        ["git", "interpret-trailers", "--parse"],
        input=message,
        text=True,
    )
    return [line for line in parsed.splitlines() if line]


def test_is_git_trailer() -> None:
    assert is_git_trailer("Generated-by: aiautocommit")
    assert is_git_trailer("Dev-Note: LLM instructions have been updated")
    assert is_git_trailer("Co-authored-by: Name <a@b.c>")
    assert is_git_trailer("Signed-off-by: Me <me@x.com>")
    assert not is_git_trailer("- did a thing")
    assert not is_git_trailer("feat something")
    assert not is_git_trailer("custom suffix")


def test_apply_suffix_to_subject_only() -> None:
    result = apply_commit_suffix(
        "docs: update coding instructions", "Generated-by: aiautocommit"
    )
    assert result == ("docs: update coding instructions\n\nGenerated-by: aiautocommit")
    assert git_parse_trailers(result) == ["Generated-by: aiautocommit"]


def test_stack_llm_trailer_above_generated_by() -> None:
    message = (
        "docs: update coding instructions and guidelines\n"
        "\n"
        "Dev-Note: LLM instructions have been updated"
    )
    result = apply_commit_suffix(message, "Generated-by: aiautocommit")

    assert result == (
        "docs: update coding instructions and guidelines\n"
        "\n"
        "Dev-Note: LLM instructions have been updated\n"
        "Generated-by: aiautocommit"
    )
    assert git_parse_trailers(result) == [
        "Dev-Note: LLM instructions have been updated",
        "Generated-by: aiautocommit",
    ]


def test_trailing_blank_after_trailer_does_not_split_block() -> None:
    message = (
        "docs: update coding instructions and guidelines\n"
        "\n"
        "Dev-Note: LLM instructions have been updated\n"
        "\n"
    )
    result = apply_commit_suffix(message, "Generated-by: aiautocommit")

    assert "Dev-Note: LLM instructions have been updated\nGenerated-by" in result
    assert "\n\nGenerated-by" not in result
    assert git_parse_trailers(result) == [
        "Dev-Note: LLM instructions have been updated",
        "Generated-by: aiautocommit",
    ]


def test_body_then_trailer_block() -> None:
    message = (
        "feat: add retry to webhook delivery\n"
        "\n"
        "- partner API is flaky on timeouts\n"
        "\n"
        "Dev-Note: retries are required by the partner SLA\n"
        "Signed-off-by: Dev <dev@example.com>"
    )
    result = apply_commit_suffix(message, "Generated-by: aiautocommit")

    assert result == (
        "feat: add retry to webhook delivery\n"
        "\n"
        "- partner API is flaky on timeouts\n"
        "\n"
        "Dev-Note: retries are required by the partner SLA\n"
        "Signed-off-by: Dev <dev@example.com>\n"
        "Generated-by: aiautocommit"
    )
    assert git_parse_trailers(result) == [
        "Dev-Note: retries are required by the partner SLA",
        "Signed-off-by: Dev <dev@example.com>",
        "Generated-by: aiautocommit",
    ]


def test_does_not_duplicate_existing_generated_by() -> None:
    message = "docs: tweak comments\n\nGenerated-by: aiautocommit"
    result = apply_commit_suffix(message, "Generated-by: aiautocommit")
    assert result.count("Generated-by: aiautocommit") == 1


def test_multiline_suffix_trailers_are_stacked() -> None:
    suffix = "Co-authored-by: Bot <bot@example.com>\nGenerated-by: aiautocommit"
    result = apply_commit_suffix("fix: handle empty payload", suffix)
    assert result == (
        "fix: handle empty payload\n"
        "\n"
        "Co-authored-by: Bot <bot@example.com>\n"
        "Generated-by: aiautocommit"
    )


def test_non_trailer_suffix_is_appended_as_a_block() -> None:
    result = apply_commit_suffix("feat: test", "custom suffix")
    assert result == "feat: test\n\n\ncustom suffix"


def test_strip_commit_suffix() -> None:
    assert (
        strip_commit_suffix(
            "feat: add thing\n\nGenerated-by: aiautocommit\n",
            "Generated-by: aiautocommit",
        )
        == "feat: add thing"
    )
    assert strip_commit_suffix("feat: add thing\n", "") == "feat: add thing"


def test_generate_commit_message_stacks_trailers() -> None:
    llm = (
        "docs: update coding instructions and guidelines\n"
        "\n"
        "Dev-Note: LLM instructions have been updated"
    )
    config = PromptConfig(commit_suffix="Generated-by: aiautocommit")
    with patch("aiautocommit.ai.complete", return_value=llm):
        result = generate_commit_message("some diff", config)

    assert result.endswith(
        "Dev-Note: LLM instructions have been updated\nGenerated-by: aiautocommit"
    )
    assert git_parse_trailers(result) == [
        "Dev-Note: LLM instructions have been updated",
        "Generated-by: aiautocommit",
    ]
