import subprocess
from pathlib import Path


class GitTestMixin:
    """Mixin to provide git helper methods for tests."""

    def init_repo(self) -> None:
        """Initialize a fresh git repository with user config."""
        subprocess.check_call(["git", "init"])
        subprocess.check_call(["git", "config", "user.email", "test@example.com"])
        subprocess.check_call(["git", "config", "user.name", "Test User"])
        subprocess.check_call(["git", "config", "init.defaultBranch", "master"])

    def create_file(self, filename: str | Path, content: str) -> None:
        """Create a file with specific content."""
        path = Path(filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def git_add(self, filename: str | Path) -> None:
        """Stage a file."""
        subprocess.check_call(["git", "add", str(filename)])

    def git_commit(self, message: str) -> None:
        """Commit staged changes."""
        subprocess.check_call(["git", "commit", "-m", message])

    def cleanup_commit_editmsg(self) -> None:
        """Remove COMMIT_EDITMSG to avoid stale detection."""
        Path(".git/COMMIT_EDITMSG").unlink(missing_ok=True)
