import json
import os
import re
import shutil
import subprocess
import time

from .log import log
from .utils import get_git_common_dir, is_default_branch, render_tag, run_command

# Cache durations in seconds
PR_CONTENT_CACHE_TTL = 7_200
NEGATIVE_CACHE_TTL = 3_600
GH_TIMEOUT_SECONDS = 10.0

_CLOSED_PR_STATES = frozenset({"CLOSED", "MERGED"})
_NOT_FOUND_MARKERS = ("no pull requests found", "could not resolve to a pullrequest")


def get_pr_number_from_git_config(branch: str) -> str | None:
    """Check git config for a stored PR number."""
    try:
        result = run_command(
            ["git", "config", "--get", f"branch.{branch}.pr-number"],
            check=True,
        )
        if value := result.stdout.strip():
            return value
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    # Check upstream tracking ref for a PR number
    try:
        result = run_command(
            ["git", "config", "--get", f"branch.{branch}.merge"],
            check=True,
        )
        ref = result.stdout.strip()
        # GitHub uses refs/pull/123/head or similar
        match = re.search(r"refs/pull/(\d+)/head", ref)
        if match:
            group = match.group(1)
            assert isinstance(group, str)
            return group
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    return None


def _fetch_gh_pr(target: str) -> subprocess.CompletedProcess[str] | None:
    try:
        return run_command(
            [
                "gh",
                "pr",
                "view",
                target,
                "--json",
                "number,title,body,state",
            ],
            check=False,
            timeout=GH_TIMEOUT_SECONDS,
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        log.debug("gh pr view failed", target=target, error=str(exc))
        return None


def _is_not_found_stderr(stderr: str | None) -> bool:
    lowered = (stderr or "").lower()
    return any(marker in lowered for marker in _NOT_FOUND_MARKERS)


def _format_pr_markdown(number: str, title: str, body: str) -> str:
    parts = [render_tag("pull_request_title", f"PR #{number}: {title}")]
    if body:
        parts.append(render_tag("pull_request_description", body))
    return "\n".join(parts) + "\n"


def get_pull_request_context(branch: str) -> str | None:
    """Fetch the pull request context for the given branch.

    Requires AIAUTOCOMMIT_INCLUDE_PR_CONTEXT environment variable to be truthy.
    """
    if os.environ.get("AIAUTOCOMMIT_INCLUDE_PR_CONTEXT", "false").lower() not in (
        "1",
        "true",
        "t",
    ):
        return None

    if not branch:
        return None

    if is_default_branch(branch):
        log.debug("skipping pr context fetch on default branch", branch=branch)
        return None

    git_dir = get_git_common_dir()
    if not git_dir:
        return None

    cache_dir = git_dir / "aiautocommit"
    cache_dir.mkdir(parents=True, exist_ok=True)

    pr_number = get_pr_number_from_git_config(branch)
    from_git_config = pr_number is not None
    if pr_number is not None and pr_number:
        log.debug("found pr number in git config", pr_number=pr_number, branch=branch)

    safe_branch = re.sub(r"[^a-zA-Z0-9_.-]", "_", branch)
    not_found_cache = cache_dir / f"not_found_{safe_branch}_pull_request.md"

    if (pr_number is None or not pr_number) and not_found_cache.exists():
        if time.time() - not_found_cache.stat().st_mtime < NEGATIVE_CACHE_TTL:
            log.debug("hit negative pr cache", branch=branch)
            return None
        not_found_cache.unlink(missing_ok=True)

    stale_cached_content: str | None = None
    if pr_number is not None and pr_number:
        cache_file = cache_dir / f"{pr_number}_pull_request.md"
        if cache_file.exists():
            if time.time() - cache_file.stat().st_mtime < PR_CONTENT_CACHE_TTL:
                log.debug("hit pr cache", pr_number=pr_number)
                return cache_file.read_text(encoding="utf-8")
            stale_cached_content = cache_file.read_text(encoding="utf-8")

    if shutil.which("gh") is None:
        log.error(
            "gh cli not found while AIAUTOCOMMIT_INCLUDE_PR_CONTEXT is enabled",
        )
        return stale_cached_content

    target = pr_number if pr_number is not None and pr_number else branch
    log.debug("querying github pr info", target=target)
    result = _fetch_gh_pr(target)

    if result is None:
        return stale_cached_content

    if result.returncode != 0:
        if _is_not_found_stderr(result.stderr):
            not_found_cache.write_text("<!-- error: not_found -->\n", encoding="utf-8")
        else:
            log.debug(
                "transient gh failure",
                returncode=result.returncode,
                stderr=(result.stderr or "").strip(),
            )
        return stale_cached_content

    try:
        pr_data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        log.debug("invalid gh json response", error=str(exc))
        return stale_cached_content

    state = (pr_data.get("state") or "").upper()
    if state in _CLOSED_PR_STATES:
        if from_git_config and pr_number:
            # Stored branch.<branch>.pr-number may belong to an older merged/closed PR
            run_command(
                ["git", "config", "--local", "--unset", f"branch.{branch}.pr-number"],
                check=False,
            )
            (cache_dir / f"{pr_number}_pull_request.md").unlink(missing_ok=True)
            stale_cached_content = None
            pr_number = None

            retry_result = _fetch_gh_pr(branch)
            if retry_result is None or retry_result.returncode != 0:
                if retry_result is not None and _is_not_found_stderr(
                    retry_result.stderr
                ):
                    not_found_cache.write_text(
                        "<!-- error: not_found -->\n", encoding="utf-8"
                    )
                return None

            try:
                pr_data = json.loads(retry_result.stdout)
            except json.JSONDecodeError:
                return None

            if (pr_data.get("state") or "").upper() in _CLOSED_PR_STATES:
                not_found_cache.write_text(
                    "<!-- error: not_found -->\n", encoding="utf-8"
                )
                return None
        else:
            not_found_cache.write_text("<!-- error: not_found -->\n", encoding="utf-8")
            return None

    raw_number = pr_data.get("number")
    number = str(raw_number) if raw_number is not None else ""
    title = (pr_data.get("title") or "").strip()
    body = (pr_data.get("body") or "").strip()

    if not number:
        return stale_cached_content

    if pr_number is None or not pr_number:
        run_command(
            ["git", "config", "--local", f"branch.{branch}.pr-number", number],
            check=False,
        )

    md_content = _format_pr_markdown(number, title, body)
    cache_file = cache_dir / f"{number}_pull_request.md"
    cache_file.write_text(md_content, encoding="utf-8")
    return md_content
