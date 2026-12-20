import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Literal, overload

from .log import log
from .timing import log_execution_time

# Git config overrides to ensure clean, parseable diff output regardless of
# user's local git configuration.
_GIT_SAFE_CONFIG = [
    "-c",
    "color.diff=false",
    "-c",
    "color.ui=false",
    "-c",
    "diff.noprefix=false",
    "-c",
    "diff.mnemonicPrefix=false",
    "-c",
    "diff.colorMoved=false",
    "-c",
    "core.pager=",
]

# --no-ext-diff disables GIT_EXTERNAL_DIFF and diff.external config, which
# would otherwise replace the output with an external tool's format.
GIT_SAFE_DIFF_FLAGS = ["--no-ext-diff"]


def safe_git_cmd() -> list[str]:
    """Return a base git command with user config overrides applied."""
    return ["git", *_GIT_SAFE_CONFIG]


def safe_git_diff_cmd() -> list[str]:
    """Return a base git diff --staged command with user config overrides applied."""
    return [*safe_git_cmd(), "diff", *GIT_SAFE_DIFF_FLAGS, "--staged"]


@overload
def run_command(
    args: Sequence[str],
    check: bool = False,
    capture_output: bool = True,
    text: Literal[True] = True,
    errors: str | None = None,
    timeout: float | None = None,
    env: dict[str, str] | None = None,
    cwd: str | Path | None = None,
    timing_label: str | None = None,
    input: str | None = None,
) -> subprocess.CompletedProcess[str]: ...


@overload
def run_command(
    args: Sequence[str],
    check: bool = False,
    capture_output: bool = True,
    *,
    text: Literal[False],
    errors: None = None,
    timeout: float | None = None,
    env: dict[str, str] | None = None,
    cwd: str | Path | None = None,
    timing_label: str | None = None,
    input: bytes | None = None,
) -> subprocess.CompletedProcess[bytes]: ...


def run_command(
    args: Sequence[str],
    check: bool = False,
    capture_output: bool = True,
    text: bool = True,
    errors: str | None = None,
    timeout: float | None = None,
    env: dict[str, str] | None = None,
    cwd: str | Path | None = None,
    timing_label: str | None = None,
    input: str | bytes | None = None,
) -> subprocess.CompletedProcess[str] | subprocess.CompletedProcess[bytes]:
    """
    Run a shell command using subprocess.run with logging.

    Args:
        args: List of command arguments
        check: If True, raise CalledProcessError if return code is non-zero
        capture_output: If True, capture stdout and stderr
        text: If True, decode stdout and stderr as text
        errors: Error handling mode when text=True
        timeout: Timeout in seconds
        env: Environment variables
        cwd: Current working directory
        timing_label: Optional label for the execution-time log
        input: Optional stdin payload

    Returns:
        CompletedProcess object
    """
    with log_execution_time(timing_label or f"Running command: {list(args)}"):
        try:
            if text:
                assert input is None or isinstance(input, str)
                return subprocess.run(
                    list(args),
                    check=check,
                    capture_output=capture_output,
                    text=True,
                    errors=errors,
                    timeout=timeout,
                    env=env,
                    cwd=cwd,
                    input=input,
                )
            assert input is None or isinstance(input, bytes)
            assert errors is None
            return subprocess.run(
                list(args),
                check=check,
                capture_output=capture_output,
                text=False,
                timeout=timeout,
                env=env,
                cwd=cwd,
                input=input,
            )
        except subprocess.CalledProcessError as e:
            stderr_value = (
                e.stderr.strip() if isinstance(e.stderr, str) and e.stderr else None
            )
            log.debug(
                "command failed",
                returncode=e.returncode,
                stderr=stderr_value,
            )
            raise


def get_git_dir() -> Path | None:
    """Return the git directory path for the current repo or worktree, or None."""
    try:
        result = run_command(["git", "rev-parse", "--git-dir"], check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None

    git_dir = result.stdout.strip()
    return Path(git_dir) if git_dir else None


def get_git_common_dir() -> Path | None:
    """Return the shared git common directory path, or None if not inside a git repo."""
    try:
        result = run_command(["git", "rev-parse", "--git-common-dir"], check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None

    common_dir = result.stdout.strip()
    return Path(common_dir) if common_dir else None


def get_git_toplevel() -> Path | None:
    """Return the current worktree root, or None if not inside a git repo.

    Uses `git rev-parse --show-toplevel`, which is worktree-aware: linked
    worktrees return the worktree checkout directory (the folder that
    contains the `.git` file), not the main repository.
    """
    try:
        result = run_command(["git", "rev-parse", "--show-toplevel"], check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None

    toplevel = result.stdout.strip()
    return Path(toplevel) if toplevel else None


def get_current_branch() -> str | None:
    """Get the name of the current git branch."""
    try:
        result = run_command(["git", "rev-parse", "--abbrev-ref", "HEAD"], check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None

    branch = result.stdout.strip()
    return branch or None


def get_default_branch() -> str | None:
    """Detect the repo's default branch via the remote HEAD ref."""
    result = run_command(
        ["git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
        check=False,
    )
    if result.returncode != 0:
        return None

    # Returns e.g. "origin/main" — strip the remote prefix
    ref = result.stdout.strip()
    return ref.split("/", 1)[-1] if "/" in ref else ref


def is_default_branch(branch: str | None) -> bool:
    if branch is None or not branch:
        return False

    default = get_default_branch()
    if default is not None and default:
        return branch == default

    return branch in ("main", "master", "trunk", "develop")


def render_tag(name: str, content: str | Sequence[str | None]) -> str:
    """Wrap prompt content in an XML-style tag.

    A string is inlined when it is a single line and expanded when it
    contains newlines. A list is always a block: items are joined with
    newlines and empty/None entries are dropped.
    """
    if isinstance(content, str):
        inner = content.strip()
        if "\n" in inner:
            return f"<{name}>\n{inner}\n</{name}>"
        return f"<{name}>{inner}</{name}>"

    inner = "\n".join(
        part.strip() for part in content if part is not None and part.strip()
    )
    return f"<{name}>\n{inner}\n</{name}>"
