"""Walk first-parent history and follow one function across renames and moves."""

from __future__ import annotations

from pathlib import Path

from funchist.extract import extract_all_functions, snapshot_key
from funchist.follow import find_continuation, pick_start
from funchist.gitcmd import GitError, list_commits, list_files, read_blob, resolve_repo
from funchist.models import CommitMeta, FunctionSnapshot, HistoryReport, HistoryStep


def trace_function(
    repo: Path | str,
    function: str,
    *,
    revision: str = "HEAD",
    file_filter: str | None = None,
) -> HistoryReport:
    if not function.strip():
        raise GitError("function name is empty")

    repo_path = Path(repo)
    root = resolve_repo(repo_path)
    commits = list_commits(root, revision)
    if not commits:
        raise GitError(f"no commits found for revision {revision}")

    cache: dict[str, list[FunctionSnapshot]] = {}
    lineage = _build_lineage(root, commits, function, file_filter, cache)
    steps, skipped = _steps_from_lineage(commits, lineage)

    names = tuple(
        dict.fromkeys(
            step.snapshot.qualname for step in steps if step.snapshot is not None
        )
    )
    paths = tuple(
        dict.fromkeys(step.snapshot.path for step in steps if step.snapshot is not None)
    )

    notes = [
        "History follows first-parent commits from oldest to newest.",
        "The function is followed across renames and file moves by matching its body.",
        "A commit is listed only when the followed function changed, moved, or was renamed.",
        "git log -L tracks a line range in one file and stops when that range or file identity breaks.",
    ]
    if not any(step.snapshot is not None for step in steps):
        notes.append(f"No definition of {function!r} was found in {revision}.")
    elif lineage and lineage[-1] is None:
        notes.append(f"The followed function is not present at {revision}.")

    return HistoryReport(
        repo=repo_path,
        function=function,
        revision=revision,
        file_filter=file_filter,
        steps=tuple(steps),
        skipped_commits=skipped,
        names=names,
        paths=paths,
        notes=tuple(notes),
    )


def _build_lineage(
    repo: Path,
    commits: list[CommitMeta],
    function: str,
    file_filter: str | None,
    cache: dict[str, list[FunctionSnapshot]],
) -> list[FunctionSnapshot | None]:
    latest_index: int | None = None
    start: FunctionSnapshot | None = None
    for index in range(len(commits) - 1, -1, -1):
        matches = _named_at(repo, commits[index].sha, function, file_filter, cache)
        chosen = pick_start(matches, file_filter)
        if chosen is not None:
            latest_index = index
            start = chosen
            break

    lineage: list[FunctionSnapshot | None] = [None] * len(commits)
    if latest_index is None or start is None:
        return lineage

    lineage[latest_index] = start

    current = start
    for index in range(latest_index - 1, -1, -1):
        found = find_continuation(current, _all_at(repo, commits[index].sha, cache))
        lineage[index] = found
        if found is None:
            break
        current = found

    current = start
    for index in range(latest_index + 1, len(commits)):
        found = find_continuation(current, _all_at(repo, commits[index].sha, cache))
        lineage[index] = found
        if found is None:
            break
        current = found

    return lineage


def _steps_from_lineage(
    commits: list[CommitMeta],
    lineage: list[FunctionSnapshot | None],
) -> tuple[list[HistoryStep], int]:
    steps: list[HistoryStep] = []
    skipped = 0
    previous: FunctionSnapshot | None = None
    started = False

    for commit, current in zip(commits, lineage, strict=True):
        if not started and current is None:
            skipped += 1
            continue
        if started and current is None and previous is None:
            skipped += 1
            continue
        if previous is not None and current is not None and snapshot_key(previous) == snapshot_key(current):
            skipped += 1
            previous = current
            started = True
            continue
        if previous is None and current is None:
            skipped += 1
            continue

        change, note = _describe_change(previous, current)
        steps.append(
            HistoryStep(
                commit=commit,
                snapshot=current,
                change=change,
                note=note,
                previous_name=None if previous is None else previous.qualname,
                previous_path=None if previous is None else previous.path,
            )
        )
        previous = current
        started = True

    return steps, skipped


def _describe_change(
    previous: FunctionSnapshot | None,
    current: FunctionSnapshot | None,
) -> tuple[str, str]:
    if previous is None and current is not None:
        return "added", f"{current.qualname} appears in {current.path}."
    if previous is not None and current is None:
        return "removed", f"{previous.qualname} is gone from {previous.path}."
    assert previous is not None and current is not None

    renamed = previous.name != current.name or previous.qualname != current.qualname
    moved = previous.path != current.path
    body_changed = previous.source != current.source

    if renamed and moved:
        return (
            "renamed and moved",
            f"{previous.qualname} in {previous.path} becomes {current.qualname} in {current.path}.",
        )
    if renamed:
        return "renamed", f"{previous.qualname} is renamed to {current.qualname}."
    if moved:
        return "moved", f"{current.qualname} moves from {previous.path} to {current.path}."
    if body_changed:
        return "changed", f"{current.qualname} body or signature changed."
    return "changed", f"{current.qualname} changed."


def _named_at(
    repo: Path,
    sha: str,
    function: str,
    file_filter: str | None,
    cache: dict[str, list[FunctionSnapshot]],
) -> list[FunctionSnapshot]:
    matches = [
        item
        for item in _all_at(repo, sha, cache)
        if item.name == function or item.qualname == function
    ]
    if file_filter is None:
        return matches
    return [item for item in matches if item.path == file_filter]


def _all_at(
    repo: Path,
    sha: str,
    cache: dict[str, list[FunctionSnapshot]],
) -> list[FunctionSnapshot]:
    cached = cache.get(sha)
    if cached is not None:
        return cached
    found: list[FunctionSnapshot] = []
    for path in list_files(repo, sha):
        source = read_blob(repo, sha, path)
        if source is None:
            continue
        found.extend(extract_all_functions(path, source))
    cache[sha] = found
    return found
