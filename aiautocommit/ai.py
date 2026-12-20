import json
import os

from pydantic_ai import Agent, ModelSettings
from pydantic_ai.exceptions import ModelAPIError, ModelHTTPError, UserError
from pydantic_ai.models.google import GoogleModel

from .config import (
    PromptConfig,
    UserFacingError,
    get_model_name,
    get_prompt_cutoff,
    load_prompt_config,
)
from .git import apply_commit_suffix
from .log import log
from .pull_request import get_pull_request_context
from .timing import log_execution_time
from .utils import get_current_branch, render_tag

# env var disables the banner without mutating pydantic_ai.BANNER_ENABLED (typed Literal[True])
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")


class _Unset:
    pass


_UNSET = _Unset()


def format_error_json(body: object) -> str | None:
    """Format an error response body or object into a pretty-printed JSON string."""
    if body is None:
        return None
    if isinstance(body, (dict, list)):
        try:
            return json.dumps(body, indent=2, default=str)
        except (TypeError, ValueError):
            return str(body)
    if isinstance(body, (str, bytes)):
        text = body if isinstance(body, str) else body.decode("utf-8", errors="replace")
        try:
            parsed = json.loads(text)
            return json.dumps(parsed, indent=2, default=str)
        except (json.JSONDecodeError, TypeError, ValueError):
            return text
    return str(body)


def build_repo_information(branch: str, pr_context: str | None) -> str:
    """Render repository branch and optional PR context as an XML tag."""
    return render_tag(
        "repo_information",
        [render_tag("branch", branch), pr_context],
    )


def truncate_diff(diff: str, cutoff: int | None) -> str:
    """Truncate oversized diffs cleanly at a newline boundary with an explicit marker."""
    if cutoff is None or len(diff) <= cutoff:
        return diff

    log.info(
        "prompt length exceeds cutoff, truncating",
        diff_length=len(diff),
        cutoff=cutoff,
    )
    head = diff[:cutoff]
    last_newline = head.rfind("\n")
    if last_newline >= cutoff // 2:
        head = head[:last_newline]

    return f"{head}\n\n[diff truncated]"


@log_execution_time("ai_generation")
def complete(
    prompt: str,
    diff: str,
    *,
    model_name: str | None = None,
    prompt_cutoff: int | None | _Unset = _UNSET,
) -> str:
    """Send the system prompt and diff to the configured AI model."""
    active_model = model_name or get_model_name()
    cutoff = get_prompt_cutoff() if isinstance(prompt_cutoff, _Unset) else prompt_cutoff
    truncated_diff = truncate_diff(diff, cutoff)

    try:
        agent = Agent(active_model, system_prompt=prompt)

        model_settings: ModelSettings | None = None
        if isinstance(agent.model, GoogleModel):
            # Gemini 3.7+ rejects thinking_level=minimal; low is the cheapest accepted level
            model_settings = ModelSettings(thinking="low")

        result = agent.run_sync(truncated_diff, model_settings=model_settings)
    except UserError as e:
        raise UserFacingError(e.message) from None
    except ModelHTTPError as e:
        error_details = format_error_json(e.body)
        if error_details is not None and error_details:
            log.warning(
                "ai model request failed",
                status_code=e.status_code,
                model_name=e.model_name,
                error_details=error_details,
            )
        else:
            log.warning(
                "ai model unavailable",
                status_code=e.status_code,
                model_name=e.model_name,
            )
        return "# aiautocommit: AI model unavailable. Falling back to manual message."
    except ModelAPIError as e:
        error_details = format_error_json(getattr(e, "body", None))
        if error_details is not None and error_details:
            log.warning(
                "ai api error",
                model_name=e.model_name,
                error_details=error_details,
            )
        else:
            log.warning("ai api error", model_name=e.model_name, error=str(e))
        return "# aiautocommit: AI model unavailable. Falling back to manual message."

    completion = result.output
    # test mocks may set result.output to None even though Agent defaults to str output
    if completion is None:  # ty: ignore[redundant-condition-strict]
        return ""
    return completion.strip()


def generate_commit_message(
    diff: str,
    config: PromptConfig | None = None,
    *,
    model_name: str | None = None,
) -> str:
    """Generate a commit message for a staged diff and append any configured suffix."""
    if not diff:
        log.debug("no commit message generated for empty diff")
        return ""

    resolved_config = config if config is not None else load_prompt_config()
    prompt = resolved_config.commit_prompt

    branch = get_current_branch()
    if branch is not None:
        repo_info = build_repo_information(branch, get_pull_request_context(branch))
        prompt = f"{prompt}\n\n{repo_info}" if prompt else repo_info

    message = complete(prompt, diff, model_name=model_name)
    stripped = message.strip()
    if not stripped or stripped == '""':
        return ""
    if stripped.startswith("#"):
        return message
    return apply_commit_suffix(message, resolved_config.commit_suffix)
