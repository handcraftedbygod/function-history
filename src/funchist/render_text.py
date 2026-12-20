"""Plain-text timeline."""

from __future__ import annotations

from funchist.models import HistoryReport


def render_text(report: HistoryReport) -> str:
    lines = [
        "Function history",
        f"Repo: {report.repo}",
        f"Asked for: {report.function}",
        f"Revision: {report.revision}",
    ]
    if report.file_filter:
        lines.append(f"Started in file: {report.file_filter}")
    if report.names:
        lines.append(f"Names followed: {' → '.join(report.names)}")
    if report.paths:
        lines.append(f"Files followed: {' → '.join(report.paths)}")
    lines.append(f"Steps: {len(report.steps)}")
    lines.append(f"Commits skipped (function unchanged): {report.skipped_commits}")
    lines.append("")

    if not report.steps:
        lines.append("No commits changed this function.")
        lines.append("")
    for index, step in enumerate(report.steps, start=1):
        lines.append(
            f"{index}. {step.commit.short_sha}  {step.commit.authored_at}  {step.change}"
        )
        lines.append(f"   {step.commit.subject}")
        lines.append(f"   {step.note}")
        if step.snapshot is None:
            lines.append("   (function not present)")
        else:
            snapshot = step.snapshot
            lines.append(
                f"   {snapshot.path}:{snapshot.lineno}-{snapshot.end_lineno}  {snapshot.qualname}"
            )
            for body_line in snapshot.source.splitlines():
                lines.append(f"   | {body_line}")
        lines.append("")

    if report.notes:
        lines.append("Notes")
        for note in report.notes:
            lines.append(f"  {note}")
        lines.append("")
    return "\n".join(lines)
