"""Version handling for aiautocommit."""

import importlib.metadata
from pathlib import Path


def is_local_source_checkout() -> bool:
    """Check if the code is running from a local source checkout."""
    package_dir = Path(__file__).resolve().parent
    # Flat layout (module-root = "") puts repo root at the parent of the package dir
    repo_root = package_dir.parent

    return (repo_root / ".git").exists() and (repo_root / "pyproject.toml").exists()


def get_installed_version() -> str:
    """Return the installed package version, or 'unknown' when not installed."""
    try:
        return importlib.metadata.version("aiautocommit")
    except importlib.metadata.PackageNotFoundError:
        return "unknown"


def get_cli_version() -> str:
    """Get the version string, appending .dev if running from a local checkout."""
    ver = get_installed_version()

    if ver == "unknown" or not is_local_source_checkout() or ver.endswith(".dev"):
        return ver

    return f"{ver}.dev"


__version__ = get_installed_version()
