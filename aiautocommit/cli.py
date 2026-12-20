import os
import shutil
import warnings
from pathlib import Path

import click

from .ai import generate_commit_message
from .config import (
    UserFacingError,
    get_model_name,
    load_prompt_config,
    local_repo_config_path,
    update_env_variables,
)
from .diff import (
    build_exclusion_pathspecs,
    check_lock_files,
    excluded_only_fallback_message,
    get_diff,
    get_staged_files,
    sort_git_diff,
)
from .git import (
    apply_commit_suffix,
    git_commit,
    is_aiautocommit_hook,
    is_reversion,
    should_skip_commit_source,
    strip_commit_suffix,
)
from .global_ignores import apply_global_ignores, format_ignore_plan
from .internet import is_local_model, wait_for_internet_connection
from .log import log, setup_logging
from .timing import log_execution_time
from .utils import GIT_SAFE_DIFF_FLAGS, run_command, safe_git_cmd
from .version import get_cli_version


def setup_runtime() -> None:
    """Initialize environment mapping, logging, and warning filters for CLI runs."""
    update_env_variables()
    setup_logging()
    # Suppress ResourceWarnings from HTTP client pools unless debugging is enabled
    if not bool(os.environ.get("AIAUTOCOMMIT_LOG_PATH")):
        warnings.filterwarnings("ignore", category=ResourceWarning)


def echo_cli_version(ctx: click.Context, param: click.Parameter, value: bool) -> None:
    if not value or ctx.resilient_parsing:
        return

    update_env_variables()
    prog_name = ctx.find_root().info_name or "aiautocommit"
    click.echo(f"{prog_name}, version {get_cli_version()}")
    click.echo(f"model: {get_model_name()}")
    ctx.exit()


@click.group(invoke_without_command=True)
@click.option(
    "--version",
    is_flag=True,
    expose_value=False,
    is_eager=True,
    callback=echo_cli_version,
    help="Show the version and configured model and exit.",
)
def main() -> None:
    """
    Generate a commit message for staged files and commit them.
    Git will prompt you to edit the generated commit message.
    """
    setup_runtime()
    ctx = click.get_current_context()
    if ctx.invoked_subcommand is None:
        ctx.invoke(commit)


@main.command()
@click.option(
    "-p",
    "--print-message",
    is_flag=True,
    default=False,
    help="print commit msg to stdout instead of performing commit",
)
@click.option(
    "-o",
    "--output-file",
    type=click.Path(writable=True),
    help="write commit message to specified file",
)
@click.option(
    "--commit-source",
    default=None,
    help="git prepare-commit-msg source ($2); exits 0 when set (e.g. message, merge, squash, commit)",
)
@click.option(
    "--config-dir",
    type=click.Path(exists=True, file_okay=False, dir_okay=True),
    help="specify custom config directory",
)
def commit(
    print_message: bool,
    output_file: str | None,
    commit_source: str | None,
    config_dir: str | None,
) -> None:
    """Generate commit message from git diff."""
    ctx = click.get_current_context()

    if should_skip_commit_source(commit_source, output_file):
        log.debug("skipping commit generation", commit_source=commit_source)
        ctx.exit(0)

    if is_reversion(output_file):
        ctx.exit(0)

    with log_execution_time("overall_execution"):
        config = load_prompt_config(config_dir)
        commit_message = ""

        try:
            staged_diff = get_diff(config.excluded_files, ignore_whitespace=False)

            if not staged_diff:
                staged_files = get_staged_files()
                if not staged_files:
                    if output_file is not None and output_file:
                        log.debug("no changes staged in hook mode, skipping")
                        ctx.exit(0)
                    click.echo(
                        "No changes staged. Use `git add` to stage files before invoking aiautocommit.",
                        err=True,
                    )
                    ctx.exit(1)

                lock_message = check_lock_files(staged_files, config.commit_suffix)
                if lock_message is not None and lock_message:
                    commit_message = lock_message
                    log.info("detected lock file change", message=commit_message)
                else:
                    commit_message = excluded_only_fallback_message(
                        staged_files, config.commit_suffix
                    )
                    log.info("detected excluded-only change", message=commit_message)
            else:
                diff = get_diff(config.excluded_files, ignore_whitespace=True)
                if not diff:
                    commit_message = apply_commit_suffix(
                        "style: whitespace change", config.commit_suffix
                    )
                else:
                    active_model = get_model_name()
                    offline = False
                    if not is_local_model(active_model):
                        try:
                            wait_for_internet_connection()
                        except OSError:
                            offline = True
                            log.warning(
                                "no internet connection, skipping ai completion"
                            )
                            commit_message = (
                                "# aiautocommit: no internet connection. "
                                "Falling back to manual message."
                            )

                    if not offline:
                        try:
                            commit_message = generate_commit_message(
                                diff, config, model_name=active_model
                            )
                        except UserFacingError as err:
                            if output_file is None or not output_file:
                                raise
                            log.warning(
                                "ai configuration error in hook mode",
                                error=err.message,
                            )
                            commit_message = f"# aiautocommit: {err.message}"
        except UnicodeDecodeError:
            click.echo("aiautocommit does not support binary files", err=True)
            commit_message = (
                "# aiautocommit does not support binary files. "
                "Please enter a commit message manually or unstage any binary files."
            )

        if output_file is not None and output_file:
            if commit_message:
                out_path = Path(output_file)
                original_content = (
                    out_path.read_text(encoding="utf-8") if out_path.exists() else ""
                )
                if original_content:
                    out_path.write_text(
                        f"{commit_message}\n\n{original_content}", encoding="utf-8"
                    )
                else:
                    out_path.write_text(commit_message, encoding="utf-8")
            ctx.exit(0)
        elif print_message:
            click.echo(commit_message)
            ctx.exit(0)
        else:
            ctx.exit(git_commit(commit_message))


@main.command()
@click.option(
    "--overwrite",
    is_flag=True,
    help="Overwrite existing prepare-commit-msg hook if it exists",
)
@click.option(
    "--skip-edit/--no-skip-edit",
    default=True,
    help="Set local core.editor to true so git commit does not open an editor after the hook",
)
def install(overwrite: bool, skip_edit: bool) -> None:
    """Install prepare-commit-msg script into git hooks directory."""
    git_result = run_command(
        ["git", "rev-parse", "--git-path", "hooks"],
        check=True,
    )

    target_hooks_dir = Path(git_result.stdout.strip())
    target_hooks_dir.mkdir(exist_ok=True, parents=True)

    hook_name = "prepare-commit-msg"
    hook_path = target_hooks_dir / hook_name
    hook_script = Path(__file__).parent / hook_name

    if hook_path.exists() and not overwrite:
        click.echo(
            "prepare-commit-msg hook already exists. Here's the contents we would have written:\n"
        )
        click.echo(hook_script.read_text(encoding="utf-8"))
        return

    hook_path.write_text(hook_script.read_text(encoding="utf-8"), encoding="utf-8")
    hook_path.chmod(0o755)
    click.echo("Installed prepare-commit-msg hook")

    if skip_edit:
        run_command(
            ["git", "config", "--local", "core.editor", "true"],
            check=True,
        )
        run_command(
            ["git", "config", "--local", "aiautocommit.managedEditor", "true"],
            check=True,
        )
        click.echo("Set local core.editor=true (git commit will skip the editor)")


@main.command()
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="Remove prepare-commit-msg hook even if it was not installed by aiautocommit",
)
def uninstall(force: bool) -> None:
    """Remove prepare-commit-msg script from git hooks directory."""
    git_result = run_command(
        ["git", "rev-parse", "--git-path", "hooks"],
        check=True,
    )

    target_hooks_dir = Path(git_result.stdout.strip())
    hook_path = target_hooks_dir / "prepare-commit-msg"

    if hook_path.exists():
        if not is_aiautocommit_hook(hook_path) and not force:
            click.echo(
                "prepare-commit-msg hook was not installed by aiautocommit (use --force to remove)",
                err=True,
            )
            click.get_current_context().exit(1)
        hook_path.unlink()
        click.echo("Removed prepare-commit-msg hook")
    else:
        click.echo("prepare-commit-msg hook not found")

    managed_res = run_command(
        ["git", "config", "--local", "--get", "aiautocommit.managedEditor"],
        check=False,
    )
    editor_res = run_command(
        ["git", "config", "--local", "--get", "core.editor"],
        check=False,
    )
    is_managed = managed_res.returncode == 0 and managed_res.stdout.strip() == "true"
    is_true_editor = editor_res.returncode == 0 and editor_res.stdout.strip() == "true"

    if is_managed or is_true_editor:
        if is_true_editor:
            run_command(
                ["git", "config", "--local", "--unset", "core.editor"],
                check=False,
            )
        if is_managed:
            run_command(
                ["git", "config", "--local", "--unset", "aiautocommit.managedEditor"],
                check=False,
            )
        click.echo("Unset local core.editor")


def _prompt_source_dir() -> Path:
    return Path(__file__).parent / "prompt"


@main.command()
def dump_prompts() -> None:
    """Dump default prompts into `.aiautocommit/` at the git worktree root (or CWD if not in a git repo)."""
    config_dir = local_repo_config_path()
    config_dir.mkdir(exist_ok=True)
    source_prompt_dir = _prompt_source_dir()

    if not source_prompt_dir.exists():
        click.echo("Source prompt directory does not exist; nothing to copy.")
        return

    for item in source_prompt_dir.iterdir():
        target = config_dir / item.name
        if target.exists():
            click.echo(f"{target} already exists. Skipping copy of {item.name}.")
            continue
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy(item, target)

    click.echo(f"Copied contents of {source_prompt_dir} to {config_dir}")


@main.command("global-ignores")
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="print planned home-level ignore updates without writing files",
)
def write_global_ignores(dry_run: bool) -> None:
    """
    Ignore commands.md and instructions.md in home-level AI harness ignore files.

    Writes gitignore-style patterns to ~/.cursorignore and the equivalent files
    for other supported harnesses (Claude, Gemini, GitHub Copilot, OpenCode,
    Antigravity, JetBrains, Windsurf).
    """
    planned = apply_global_ignores(dry_run=dry_run)
    click.echo(format_ignore_plan(planned, dry_run=dry_run))


@main.command()
def output_prompt() -> None:
    """Dump compiled prompt, helpful for debugging."""
    config = load_prompt_config()
    click.echo(config.commit_prompt)


@main.command()
def output_exclusions() -> None:
    """Dump file exclusions, helpful for debugging."""
    config = load_prompt_config()
    click.echo("\n".join(config.excluded_files))


@main.command()
@click.argument("sha")
@click.argument("message")
def debug_prompt(sha: str, message: str) -> None:
    """
    Generate a ChatGPT-ready block for iterating on the prompt.

    SHA is the commit to debug. MESSAGE describes what was wrong with the
    generated commit message (e.g. "the subject line was too vague"). The
    output includes the diff, the generated commit message, and the full
    system prompt — paste it into ChatGPT to get improvement suggestions.
    """
    config = load_prompt_config()

    diff_cmd = [
        *safe_git_cmd(),
        "show",
        *GIT_SAFE_DIFF_FLAGS,
        sha,
        "--pretty=",
        *build_exclusion_pathspecs(config.excluded_files),
    ]
    diff_output = sort_git_diff(run_command(diff_cmd).stdout.strip())

    commit_msg_cmd = ["git", "log", "--format=%B", "-n", "1", sha]
    commit_message = strip_commit_suffix(
        run_command(commit_msg_cmd).stdout,
        config.commit_suffix,
    )

    click.echo(f"""
Your job is to help me improve a prompt that is being sent to an LLM in order to write a git commit message.

{message}

Explain why and suggest an improved prompt (without examples) in a markdown block. Keep your response concise.

Here is the diff:

```
{diff_output}
```

Here was the commit message that was generated:

```
{commit_message}
```

It was written using the following LLM prompt:

---

{config.commit_prompt}
""")
