"""Read-only git helpers. Commands are argument lists, never a shell string."""

from __future__ import annotations

import subprocess
from pathlib import Path

from funchist.models import CommitMeta


class GitError(ValueError):
    """Raised when the path is not a usable git repository."""


def resolve_repo(path: Path) -> Path:
    resolved = path.expanduser().resolve()
    if not resolved.exists():
        raise GitError(f"path does not exist: {path}")
    if not resolved.is_dir():
        raise GitError(f"path is not a directory: {path}")
    try:
        top = run_git(resolved, "rev-parse", "--show-toplevel").strip()
    except GitError as exc:
        raise GitError(f"not a git repository: {path}") from exc
    return Path(top)


def run_git(repo: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=False,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "git command failed"
        raise GitError(detail)
    return result.stdout


def list_commits(repo: Path, revision: str) -> list[CommitMeta]:
    """Return first-parent commits from oldest to newest."""

    raw = run_git(
        repo,
        "rev-list",
        "--first-parent",
        "--reverse",
        revision,
    )
    shas = [line.strip() for line in raw.splitlines() if line.strip()]
    return [read_commit(repo, sha) for sha in shas]


def read_commit(repo: Path, sha: str) -> CommitMeta:
    raw = run_git(
        repo,
        "show",
        "-s",
        "--format=%H%n%h%n%an%n%aI%n%s",
        sha,
    )
    lines = raw.splitlines()
    if len(lines) < 5:
        raise GitError(f"could not read commit {sha}")
    return CommitMeta(
        sha=lines[0],
        short_sha=lines[1],
        author=lines[2],
        authored_at=lines[3],
        subject=lines[4],
    )


def list_files(repo: Path, sha: str) -> list[str]:
    raw = run_git(repo, "ls-tree", "-r", "--name-only", sha)
    return [line for line in raw.splitlines() if line]


def read_blob(repo: Path, sha: str, path: str) -> str | None:
    result = subprocess.run(
        ["git", "-C", str(repo), "show", f"{sha}:{path}"],
        check=False,
        capture_output=True,
    )
    if result.returncode != 0:
        return None
    if b"\x00" in result.stdout:
        return None
    try:
        return result.stdout.decode("utf-8")
    except UnicodeDecodeError:
        return None
