"""JSON view of a HistoryReport."""

from __future__ import annotations

from typing import Any

from funchist.models import FunctionSnapshot, HistoryReport, HistoryStep


def report_to_dict(report: HistoryReport) -> dict[str, Any]:
    return {
        "tool": "funchist",
        "repo": str(report.repo),
        "function": report.function,
        "revision": report.revision,
        "file_filter": report.file_filter,
        "skipped_commits": report.skipped_commits,
        "names": list(report.names),
        "paths": list(report.paths),
        "steps": [_step_dict(step) for step in report.steps],
        "notes": list(report.notes),
    }


def _step_dict(step: HistoryStep) -> dict[str, Any]:
    return {
        "sha": step.commit.sha,
        "short_sha": step.commit.short_sha,
        "author": step.commit.author,
        "authored_at": step.commit.authored_at,
        "subject": step.commit.subject,
        "change": step.change,
        "note": step.note,
        "previous_name": step.previous_name,
        "previous_path": step.previous_path,
        "snapshot": None if step.snapshot is None else _snapshot_dict(step.snapshot),
    }


def _snapshot_dict(snapshot: FunctionSnapshot) -> dict[str, Any]:
    return {
        "path": snapshot.path,
        "qualname": snapshot.qualname,
        "name": snapshot.name,
        "lineno": snapshot.lineno,
        "end_lineno": snapshot.end_lineno,
        "source": snapshot.source,
    }
