"""Match a function across commits, including renames and file moves."""

from __future__ import annotations

from difflib import SequenceMatcher

from funchist.extract import anonymize_source
from funchist.models import FunctionSnapshot

SIMILARITY_MIN = 0.78
SIMILARITY_GAP = 0.08


def similarity(left: FunctionSnapshot, right: FunctionSnapshot) -> float:
    return SequenceMatcher(None, anonymize_source(left), anonymize_source(right)).ratio()


def find_continuation(
    previous: FunctionSnapshot,
    candidates: list[FunctionSnapshot],
) -> FunctionSnapshot | None:
    """Find *previous* in a later or earlier commit.

    Prefer the same name. If that name is gone, accept one clear body match
    under a new name or path.
    """

    if not candidates:
        return None

    same_qualname = [
        item
        for item in candidates
        if item.qualname == previous.qualname or item.name == previous.name
    ]
    if same_qualname:
        same_path = [item for item in same_qualname if item.path == previous.path]
        pool = same_path or same_qualname
        if len(pool) == 1:
            return pool[0]
        return max(pool, key=lambda item: similarity(previous, item))

    scored = sorted(
        ((similarity(previous, item), item) for item in candidates),
        key=lambda pair: pair[0],
        reverse=True,
    )
    best_score, best = scored[0]
    if best_score < SIMILARITY_MIN:
        return None
    if len(scored) > 1 and best_score - scored[1][0] < SIMILARITY_GAP:
        return None
    return best


def pick_start(
    matches: list[FunctionSnapshot],
    file_filter: str | None,
) -> FunctionSnapshot | None:
    pool = matches
    if file_filter is not None:
        pool = [item for item in matches if item.path == file_filter]
    if not pool:
        return None
    pool = sorted(pool, key=lambda item: (item.path, item.lineno, item.qualname))
    return pool[0]
