import os
import re
import tempfile
from pathlib import Path

from .utils import get_git_dir, run_command, safe_git_cmd

HOOK_MANAGED_MARKER = "# managed-by: aiautocommit"

# Git trailer tokens are alphanumeric plus hyphen, then `:` or `=`
_TRAILER_LINE = re.compile(r"^[0-9A-Za-z][0-9A-Za-z-]*[:=](\s.*)?$")

_UNEXPANDED_HOOK_PLACEHOLDER = re.compile(
    r"""
    ^
    \{\d+\}  # literal {1}, {2}, etc. left unexpanded by hook runners like lefthook
    $
    """,
    re.VERBOSE,
)

_REVERSION_MARKERS = (
    "REVERT_HEAD",
    "MERGE_MSG",
    "CHERRY_PICK_HEAD",
    "rebase-merge",
    "rebase-apply",
)


def is_git_trailer(line: str) -> bool:
    """Return True if a single line matches git trailer `Token: value` syntax."""
    return bool(_TRAILER_LINE.match(line))


def apply_commit_suffix(message: str, suffix: str) -> str:
    """Append commit_suffix using `git interpret-trailers`.

    GitHub historically needed two blank lines before a trailer block
    (https://github.com/orgs/community/discussions/143092). Non-trailer
    suffixes keep that spacing. Trailer suffixes go through git so they
    stack onto any trailers already in the message.
    """
    stripped_suffix = suffix.strip()
    if not stripped_suffix:
        return message

    trailer_args: list[str] = []
    for line in stripped_suffix.splitlines():
        line = line.strip()
        if not line:
            continue
        if not is_git_trailer(line):
            return message.rstrip() + "\n\n\n" + stripped_suffix
        trailer_args.extend(["--trailer", line])

    # A trailing newline is required so git inserts a blank line before a
    # new trailer block instead of gluing it to the subject.
    result = run_command(
        [
            *safe_git_cmd(),
            "interpret-trailers",
            "--if-exists",
            "addIfDifferent",
            *trailer_args,
        ],
        input=message.rstrip() + "\n",
        check=True,
        timing_label="git interpret-trailers",
    )
    return result.stdout.rstrip("\n")


def strip_commit_suffix(message: str, suffix: str) -> str:
    """Remove a previously applied commit suffix for prompt debugging."""
    stripped_message = message.strip()
    stripped_suffix = suffix.strip()
    if not stripped_suffix:
        return stripped_message

    suffix_lines = [
        line.strip() for line in stripped_suffix.splitlines() if line.strip()
    ]
    if suffix_lines and all(is_git_trailer(line) for line in suffix_lines):
        suffix_set = set(suffix_lines)
        lines = stripped_message.splitlines()
        while lines and (lines[-1].strip() in suffix_set or not lines[-1].strip()):
            lines.pop()
        return "\n".join(lines).strip()

    if stripped_message.endswith(stripped_suffix):
        return stripped_message[: -len(stripped_suffix)].strip()

    return stripped_message


def should_skip_commit_source(
    commit_source: str | None,
    commit_msg_path: str | Path | None = None,
) -> bool:
    """Return True when git's prepare-commit-msg source indicates a message was already supplied."""
    if commit_source is None or not commit_source:
        return False

    stripped = commit_source.strip()
    if not stripped or _UNEXPANDED_HOOK_PLACEHOLDER.match(stripped):
        return False

    if stripped == "template" and commit_msg_path is not None:
        path = Path(commit_msg_path)
        if not path.is_file():
            return False
        content = path.read_text(encoding="utf-8", errors="ignore")
        # A comment-only commit.template should still let aiautocommit generate a message.
        return any(
            line.strip() and not line.lstrip().startswith("#")
            for line in content.splitlines()
        )

    return True


def _first_content_line(text: str) -> str | None:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            return stripped
    return None


def is_reversion(commit_msg_path: str | Path | None = None) -> bool:
    """Return True during reverts, merges, cherry-picks, rebases, fixups, squashes, or amends."""
    git_dir = get_git_dir()
    if not git_dir:
        return False

    if any((git_dir / marker).exists() for marker in _REVERSION_MARKERS):
        return True

    # Require an explicit path so stale COMMIT_EDITMSG is never read accidentally.
    if commit_msg_path is None or not commit_msg_path:
        return False

    commit_editmsg = Path(commit_msg_path)
    if not commit_editmsg.is_file():
        return False

    content = commit_editmsg.read_text(encoding="utf-8", errors="ignore")
    current_first_line = _first_content_line(content)
    if current_first_line is None or not current_first_line:
        return False

    if current_first_line.startswith(("fixup!", "squash!")):
        return True

    result = run_command(["git", "log", "-1", "--pretty=%B"], check=False)
    if result.returncode != 0:
        return False

    head_first_line = _first_content_line(result.stdout)
    return head_first_line is not None and current_first_line == head_first_line


def is_local_editor_disabled() -> bool:
    """Return True when local git config sets core.editor=true."""
    result = run_command(
        ["git", "config", "--local", "--get", "core.editor"], check=False
    )
    return result.returncode == 0 and result.stdout.strip() == "true"


def resolve_fallback_editor() -> str:
    """Pick an interactive editor when falling back to manual commit messages."""
    for env_var in ("VISUAL", "EDITOR"):
        editor = os.environ.get(env_var)
        if editor is not None and editor:
            return editor

    global_editor = run_command(
        ["git", "config", "--global", "--get", "core.editor"],
        check=False,
    )
    if global_editor.returncode == 0 and global_editor.stdout.strip():
        candidate = global_editor.stdout.strip()
        if candidate != "true":
            return candidate

    return "vi"


def is_aiautocommit_hook(hook_path: Path) -> bool:
    """Return True if the hook file appears to be managed by aiautocommit."""
    content = hook_path.read_text(encoding="utf-8", errors="ignore")
    return HOOK_MANAGED_MARKER in content or "aiautocommit" in content


def git_commit(message: str) -> int:
    """Run `git commit --edit` with the generated message or fallback template."""
    args = ["git", "commit"]
    temp_path: Path | None = None
    needs_manual_editor = not message or message.startswith("#")

    if message:
        if message.startswith("#"):
            # Use --template so git still appends status and verbose diff comments
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                delete=False,
            ) as tmp:
                tmp.write(f"{message}\n\n")
                temp_path = Path(tmp.name)
            args += ["--template", str(temp_path)]
        else:
            args += ["--message", message]

    args.append("--edit")

    env: dict[str, str] | None = None
    if needs_manual_editor and is_local_editor_disabled():
        env = {**os.environ, "GIT_EDITOR": resolve_fallback_editor()}

    try:
        return run_command(
            args,
            capture_output=False,
            env=env,
        ).returncode
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
