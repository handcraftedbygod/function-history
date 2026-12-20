"""Typed records for a function history walk."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FunctionSnapshot:
    """One extracted function at a specific commit."""

    path: str
    qualname: str
    name: str
    lineno: int
    end_lineno: int
    source: str


@dataclass(frozen=True)
class CommitMeta:
    """Commit identity used on the timeline."""

    sha: str
    short_sha: str
    author: str
    authored_at: str
    subject: str


@dataclass(frozen=True)
class HistoryStep:
    """A commit that changed the tracked function."""

    commit: CommitMeta
    snapshot: FunctionSnapshot | None
    change: str
    note: str
    previous_name: str | None
    previous_path: str | None


@dataclass(frozen=True)
class HistoryReport:
    """Full timeline for one function lineage in one repository."""

    repo: Path
    function: str
    revision: str
    file_filter: str | None
    steps: tuple[HistoryStep, ...]
    skipped_commits: int
    names: tuple[str, ...]
    paths: tuple[str, ...]
    notes: tuple[str, ...]
