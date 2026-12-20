import os
import re
from collections.abc import Sequence
from pathlib import Path
from typing import IO, override

import click
from pydantic import BaseModel, ConfigDict

from .log import log
from .utils import get_git_toplevel, render_tag

DEFAULT_MODEL_NAME = "google:gemini-helium"
DEFAULT_PROMPT_CUTOFF = 40_000

LOCAL_REPO_AUTOCOMMIT_DIR_NAME = ".aiautocommit"
COMMIT_PROMPT_FILE = "commit_prompt.txt"
EXCLUSIONS_FILE = "excluded_files.txt"
COMMIT_SUFFIX_FILE = "commit_suffix.txt"

_INTERNAL_ENV_KEYS = frozenset(
    {
        "AI_KEY",
        "MODEL",
        "CONFIG",
        "LOG_LEVEL",
        "LOG_PATH",
        "PROMPT_CUTOFF",
        "INCLUDE_PR_CONTEXT",
    }
)

_EXAMPLE_FILE_PATTERN = re.compile(r"^example_(\d+)\.md$")

LOCK_FILE_MESSAGES: dict[str, str] = {
    "uv.lock": "chore(deps): update uv.lock",
    "poetry.lock": "chore(deps): update poetry.lock",
    "Pipfile.lock": "chore(deps): update Pipfile.lock",
    "pdm.lock": "chore(deps): update pdm.lock",
    "package-lock.json": "chore(deps): update package-lock.json",
    "yarn.lock": "chore(deps): update yarn.lock",
    "pnpm-lock.yaml": "chore(deps): update pnpm-lock.yaml",
    "bun.lockb": "chore(deps): update bun.lockb",
    "bun.lock": "chore(deps): update bun.lock",
    "Gemfile.lock": "chore(deps): update Gemfile.lock",
    "composer.lock": "chore(deps): update composer.lock",
    "mix.lock": "chore(deps): update mix.lock",
    "mise.lock": "chore(deps): update mise.lock",
    "Cargo.lock": "chore(deps): update Cargo.lock",
    "go.sum": "chore(deps): update go.sum",
    "flake.lock": "chore(deps): update flake.lock",
    ".terraform.lock.hcl": "chore(deps): update .terraform.lock.hcl",
}

_PROVIDER_ENV_KEYS: dict[str, tuple[str, ...]] = {
    "openai": ("OPENAI_API_KEY",),
    "anthropic": ("ANTHROPIC_API_KEY",),
    "google": ("GOOGLE_API_KEY", "GEMINI_API_KEY"),
    "google-gla": ("GOOGLE_API_KEY", "GEMINI_API_KEY"),
    "google-vertex": ("GOOGLE_API_KEY", "GEMINI_API_KEY"),
    "gemini": ("GOOGLE_API_KEY", "GEMINI_API_KEY"),
    "azure": ("AZURE_OPENAI_API_KEY",),
    "groq": ("GROQ_API_KEY",),
    "mistral": ("MISTRAL_API_KEY",),
    "cohere": ("CO_API_KEY",),
    "deepseek": ("DEEPSEEK_API_KEY",),
    "openrouter": ("OPENROUTER_API_KEY",),
    "xai": ("XAI_API_KEY",),
    "cerebras": ("CEREBRAS_API_KEY",),
    "fireworks": ("FIREWORKS_API_KEY",),
    "together": ("TOGETHER_API_KEY",),
}


class UserFacingError(click.ClickException):
    """Configuration/usage error shown as a single red line (no traceback)."""

    @override
    def show(self, file: IO[str] | IO[bytes] | None = None) -> None:
        click.secho(self.format_message(), fg="red", err=True)


class PromptConfig(BaseModel):
    """Resolved prompt, exclusion patterns, and commit suffix configuration."""

    model_config = ConfigDict(frozen=True)

    commit_prompt: str = ""
    commit_suffix: str = ""
    excluded_files: list[str] = []


def get_model_name() -> str:
    """Return the configured provider:model string."""
    return os.environ.get("AIAUTOCOMMIT_MODEL") or DEFAULT_MODEL_NAME


def map_ai_key(ai_key: str, model_name: str) -> None:
    """Map AIAUTOCOMMIT_AI_KEY to the provider-specific environment variable name.

    Specific keys already present in the environment take precedence.
    """
    provider = model_name.split(":", 1)[0]
    target_keys = _PROVIDER_ENV_KEYS.get(provider)
    if target_keys is None:
        return

    if any(key in os.environ for key in target_keys):
        return

    os.environ[target_keys[0]] = ai_key


def update_env_variables() -> None:
    """Copy AIAUTOCOMMIT_-prefixed provider variables into standard environment names."""
    prefix = "AIAUTOCOMMIT_"
    for key in list(os.environ.keys()):
        if not key.startswith(prefix):
            continue

        base_key = key[len(prefix) :]
        if not base_key or base_key in _INTERNAL_ENV_KEYS:
            continue

        os.environ[base_key] = os.environ[key]

    ai_key = os.environ.get("AIAUTOCOMMIT_AI_KEY")
    if ai_key is not None and ai_key:
        map_ai_key(ai_key, get_model_name())


def get_prompt_cutoff() -> int | None:
    """Parse AIAUTOCOMMIT_PROMPT_CUTOFF, returning None for '*' or positive int otherwise."""
    raw = os.environ.get("AIAUTOCOMMIT_PROMPT_CUTOFF")
    if raw is None:
        return DEFAULT_PROMPT_CUTOFF

    stripped = raw.strip()
    if stripped == "*":
        return None

    try:
        value = int(stripped)
    except ValueError:
        raise UserFacingError(
            f"Invalid AIAUTOCOMMIT_PROMPT_CUTOFF={raw!r}; expected a positive integer or '*'"
        ) from None

    if value <= 0:
        raise UserFacingError(
            f"Invalid AIAUTOCOMMIT_PROMPT_CUTOFF={raw!r}; expected a positive integer or '*'"
        )

    return value


def local_repo_config_path() -> Path:
    """Return `.aiautocommit` in the current git worktree root.

    Falls back to the current working directory when not inside a git repo.
    Linked worktrees use the worktree checkout directory, not the main repo.
    """
    root = get_git_toplevel() or Path.cwd()
    return root / LOCAL_REPO_AUTOCOMMIT_DIR_NAME


def config_search_paths(config_dir: Path | str | None = None) -> list[Path]:
    """Return config directories in priority order without mutating module state."""
    paths: list[Path] = []
    if config_dir is not None:
        paths.append(Path(config_dir))

    paths.append(local_repo_config_path())

    custom_config_path = os.environ.get("AIAUTOCOMMIT_CONFIG")
    if custom_config_path is not None and custom_config_path:
        paths.append(Path(custom_config_path))

    xdg_home = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser()
    paths.append(xdg_home / "aiautocommit")
    paths.append(Path(__file__).parent / "prompt")
    return paths


def _collect_example_files(examples_dir: Path) -> list[Path]:
    if not examples_dir.is_dir():
        return []

    matched: list[tuple[int, Path]] = []
    for file in examples_dir.iterdir():
        if not file.is_file():
            continue
        match = _EXAMPLE_FILE_PATTERN.match(file.name)
        if match:
            matched.append((int(match.group(1)), file))

    matched.sort(key=lambda item: item[0])
    return [file for _, file in matched]


def load_prompt_config(
    config_dir: Path | str | None = None,
    search_paths: Sequence[Path] | None = None,
) -> PromptConfig:
    """Resolve prompt, exclusions, and commit suffix with per-file fallback."""
    candidates = (
        list(search_paths)
        if search_paths is not None
        else config_search_paths(config_dir)
    )
    dirs = [path for path in candidates if path.is_dir()]
    if not dirs:
        log.debug("no config directory found")
        return PromptConfig()

    commit_prompt = ""
    prompt_dir = next(
        (d for d in dirs if (d / COMMIT_PROMPT_FILE).is_file()),
        None,
    )
    if prompt_dir is not None:
        log.debug("loading commit prompt", config_dir=prompt_dir)
        commit_prompt = (
            (prompt_dir / COMMIT_PROMPT_FILE).read_text(encoding="utf-8").strip()
        )

        # A plain .aiautocommit file extends the resolved prompt before examples
        if config_dir is None and search_paths is None:
            local_append_file = local_repo_config_path()
            if local_append_file.is_file():
                log.debug(
                    "appending local project instructions", path=local_append_file
                )
                extra = local_append_file.read_text(encoding="utf-8")
                commit_prompt += "\n\n" + render_tag("project_instructions", extra)

        examples_dir = prompt_dir / "examples"
        example_files = _collect_example_files(examples_dir)
        if example_files:
            example_texts = [file.read_text(encoding="utf-8") for file in example_files]
            commit_prompt += "\n\n" + render_tag("examples", example_texts)

    excluded_files: list[str] = []
    exclusions_dir = next(
        (d for d in dirs if (d / EXCLUSIONS_FILE).is_file()),
        None,
    )
    if exclusions_dir is not None:
        log.debug("loading exclusions", config_dir=exclusions_dir)
        raw_lines = (
            (exclusions_dir / EXCLUSIONS_FILE).read_text(encoding="utf-8").splitlines()
        )
        excluded_files = [
            stripped
            for line in raw_lines
            if (stripped := line.strip()) and not stripped.startswith("#")
        ]

    commit_suffix = ""
    suffix_dir = next(
        (d for d in dirs if (d / COMMIT_SUFFIX_FILE).is_file()),
        None,
    )
    if suffix_dir is not None:
        log.debug("loading commit suffix", config_dir=suffix_dir)
        commit_suffix = (
            (suffix_dir / COMMIT_SUFFIX_FILE).read_text(encoding="utf-8").strip()
        )

    return PromptConfig(
        commit_prompt=commit_prompt,
        commit_suffix=commit_suffix,
        excluded_files=excluded_files,
    )
