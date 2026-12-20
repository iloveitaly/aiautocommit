from pathlib import Path

from aiautocommit.config import load_prompt_config
from aiautocommit.diff import (
    _decode_diff_bytes,
    build_exclusion_pathspecs,
    get_diff,
    get_diff_size,
    sort_git_diff,
)

from tests.utils import GitTestMixin


def test_get_diff_exclusion_glob(git_repo: GitTestMixin) -> None:
    config_dir = Path("custom_config")
    config_dir.mkdir()
    (config_dir / "excluded_files.txt").write_text("mise*lock")
    (config_dir / "commit_prompt.txt").write_text("prompt")
    config = load_prompt_config(config_dir=config_dir)

    git_repo.create_file("mise.dev.lock", "changed content")
    git_repo.git_add("mise.dev.lock")

    git_repo.create_file("main.py", "print('hello')")
    git_repo.git_add("main.py")

    diff = get_diff(config.excluded_files)

    assert "main.py" in diff
    assert "mise.dev.lock" not in diff


def test_exclusion_pathspec_does_not_match_suffix_substring(
    git_repo: GitTestMixin,
) -> None:
    git_repo.create_file("uv.lock", "lock content\n")
    git_repo.create_file("luv.lock", "real code\n")
    git_repo.git_add("uv.lock")
    git_repo.git_add("luv.lock")

    diff = get_diff(["uv.lock"])
    assert "a/uv.lock" not in diff
    assert "a/luv.lock" in diff


def test_build_exclusion_pathspecs() -> None:
    assert build_exclusion_pathspecs([]) == []
    assert build_exclusion_pathspecs(["uv.lock", "dir/foo.txt"]) == [
        "--",
        ":(exclude,glob)**/uv.lock",
        ":(exclude,glob)dir/foo.txt",
    ]


def test_decode_diff_bytes_keeps_utf8_when_mixed_with_binary_bytes() -> None:
    raw = (
        b"diff --git a/good.py b/good.py\n"
        b"@@ -1 +1 @@\n+print('ok')\n"
        b"diff --git a/bad.bin b/bad.bin\n"
        b"@@ -0,0 +1 @@\n+\x80\x81\x82\n"
    )
    decoded = _decode_diff_bytes(raw)
    assert "print('ok')" in decoded
    assert "diff --git a/bad.bin b/bad.bin" in decoded
    assert "[binary or non-UTF-8 file omitted]" in decoded


def test_get_diff_size() -> None:
    section = ["@@ -1,1 +1,1 @@", "-old", "+new", " unchanged"]
    assert get_diff_size(section) == 2


def test_get_diff_size_malformed() -> None:
    assert get_diff_size(["not a diff line"]) == 0


def test_sort_git_diff() -> None:
    complex_diff = (
        "diff --git a/large.py b/large.py\n"
        "@@ -1,1 +1,1 @@\n"
        "-1\n-2\n-3\n+4\n+5\n+6\n"
        "diff --git a/small.py b/small.py\n"
        "@@ -1,1 +1,1 @@\n"
        "-1\n+2\n"
    )
    sorted_diff = sort_git_diff(complex_diff)
    assert sorted_diff.index("small.py") < sorted_diff.index("large.py")


def test_sort_git_diff_empty() -> None:
    assert sort_git_diff("") == ""


def test_sort_git_diff_trailing_section() -> None:
    diff = "diff --git a/a.py b/a.py\n+content"
    assert "diff --git" in sort_git_diff(diff)


def test_sort_git_diff_no_current_section() -> None:
    assert sort_git_diff("something else") == "something else"
