from collections.abc import Sequence
from pathlib import Path

from .config import LOCK_FILE_MESSAGES
from .git import apply_commit_suffix
from .log import log
from .utils import run_command, safe_git_diff_cmd


def build_exclusion_pathspecs(excluded_files: Sequence[str]) -> list[str]:
    """Convert exclusion patterns into git pathspecs separated by `--`."""
    specs: list[str] = []
    for raw_pattern in excluded_files:
        pattern = raw_pattern.strip()
        if not pattern:
            continue

        normalized = pattern.removeprefix("./").lstrip("/")
        if "/" in normalized:
            specs.append(f":(exclude,glob){normalized}")
        else:
            specs.append(f":(exclude,glob)**/{normalized}")

    if not specs:
        return []

    return ["--", *specs]


def get_diff_size(section: list[str]) -> int:
    """Calculate the number of changed lines in a diff section."""
    try:
        i = next(j for j, line in enumerate(section) if line.startswith("@@"))
        return sum(
            1 for line in section[i:] if line.startswith("+") or line.startswith("-")
        )
    except StopIteration:
        return 0


def sort_git_diff(diff_str: str) -> str:
    """Sort git diff string by number of changed lines, smallest first."""
    if not diff_str:
        return diff_str

    lines: list[str] = diff_str.splitlines()
    sections: list[list[str]] = []
    current_section: list[str] = []

    for line in lines:
        if line.startswith("diff --git"):
            if current_section:
                sections.append(current_section)
            current_section = [line]
        else:
            current_section.append(line)
    if current_section:
        sections.append(current_section)

    sorted_sections: list[list[str]] = sorted(sections, key=get_diff_size)
    return "\n".join("\n".join(section) for section in sorted_sections)


def _decode_diff_bytes(raw: bytes) -> str:
    """Decode raw `git diff` bytes per file section so one non-UTF-8 file doesn't discard others."""
    if not raw.strip():
        return ""

    parts = raw.split(b"\ndiff --git ")
    chunks = (
        [parts[0]]
        if len(parts) == 1
        else [parts[0], *[b"diff --git " + part for part in parts[1:]]]
    )

    decoded_chunks: list[str] = []
    valid_count = 0
    first_error: UnicodeDecodeError | None = None

    for chunk in chunks:
        try:
            decoded_chunks.append(chunk.decode("utf-8"))
            valid_count += 1
        except UnicodeDecodeError as exc:
            if first_error is None:
                first_error = exc
            header = chunk.split(b"\n", 1)[0].decode("utf-8", errors="replace")
            decoded_chunks.append(f"{header}\n[binary or non-UTF-8 file omitted]")

    if valid_count == 0 and first_error is not None:
        raise first_error

    return "\n".join(decoded_chunks)


def get_diff(
    excluded_files: Sequence[str] = (),
    *,
    ignore_whitespace: bool = True,
) -> str:
    """Return the staged git diff sorted by smallest file section first."""
    arguments = safe_git_diff_cmd()

    if ignore_whitespace:
        arguments += [
            "--ignore-space-change",
            "--ignore-blank-lines",
        ]

    arguments += build_exclusion_pathspecs(excluded_files)

    diff_process = run_command(
        arguments,
        check=True,
        text=False,
        timing_label=f"Running git diff command: {arguments}",
    )
    normalized_diff = _decode_diff_bytes(diff_process.stdout).strip()
    sorted_diff = sort_git_diff(normalized_diff)

    log.debug("discovered diff", diff=sorted_diff)
    return sorted_diff


def get_staged_files() -> list[str]:
    """Get a list of all staged files."""
    result = run_command([*safe_git_diff_cmd(), "--name-only"])
    return [line for line in result.stdout.strip().splitlines() if line.strip()]


def check_lock_files(
    staged_files: Sequence[str] | None = None,
    commit_suffix: str = "",
) -> str | None:
    """Check if only lock files are changed and return a standard commit message if so."""
    files = list(staged_files) if staged_files is not None else get_staged_files()
    if not files:
        return None

    messages: list[str] = []
    for file_path in files:
        filename = Path(file_path).name

        if filename in LOCK_FILE_MESSAGES:
            messages.append(LOCK_FILE_MESSAGES[filename])
        elif filename.startswith("mise") and filename.endswith("lock"):
            messages.append(f"chore(deps): update {filename}")
        else:
            return None

    if not messages:
        return None

    unique_messages = set(messages)
    if len(unique_messages) == 1:
        return apply_commit_suffix(unique_messages.pop(), commit_suffix)

    return apply_commit_suffix("chore(deps): update lock files", commit_suffix)


def excluded_only_fallback_message(
    staged_files: Sequence[str],
    commit_suffix: str = "",
) -> str:
    """Build a fallback commit message when all staged files match exclusion rules."""
    if len(staged_files) == 1:
        base = f"chore: update {Path(staged_files[0]).name}"
    else:
        base = "chore: update excluded files"
    return apply_commit_suffix(base, commit_suffix)
