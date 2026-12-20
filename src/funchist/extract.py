"""Extract functions from source text. Python uses the AST."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from funchist.models import FunctionSnapshot

PYTHON_SUFFIXES = frozenset({".py", ".pyi"})
JS_SUFFIXES = frozenset({".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"})

_JS_FUNCTION = re.compile(
    r"(?:^|\n)(?P<indent>[ \t]*)(?:export\s+)?(?:async\s+)?function\s+(?P<name>[A-Za-z_$][\w$]*)\s*\(",
)
_JS_ASSIGNED = re.compile(
    r"(?:^|\n)(?P<indent>[ \t]*)(?:export\s+)?(?:const|let|var)\s+(?P<name>[A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>",
)


def extract_functions(path: str, source: str, name: str) -> list[FunctionSnapshot]:
    return [
        item
        for item in extract_all_functions(path, source)
        if item.name == name or item.qualname == name
    ]


def extract_all_functions(path: str, source: str) -> list[FunctionSnapshot]:
    suffix = Path(path).suffix.lower()
    if suffix in PYTHON_SUFFIXES:
        return _extract_python(path, source)
    if suffix in JS_SUFFIXES:
        return _extract_javascript(path, source)
    if _looks_like_python(source):
        return _extract_python(path, source)
    return []


def snapshot_key(snapshot: FunctionSnapshot) -> tuple[str, str, str]:
    return (snapshot.path, snapshot.qualname, snapshot.source)


def anonymize_source(snapshot: FunctionSnapshot) -> str:
    """Return the function text with its own name replaced, for rename matching."""

    pattern = re.compile(rf"\b{re.escape(snapshot.name)}\b")
    return pattern.sub("_", snapshot.source, count=1)


def _looks_like_python(source: str) -> bool:
    return "def " in source


def _extract_python(path: str, source: str) -> list[FunctionSnapshot]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    found: list[FunctionSnapshot] = []

    def visit(node: ast.AST, parents: tuple[str, ...]) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            qualname = ".".join((*parents, node.name))
            segment = ast.get_source_segment(source, node)
            if segment is not None:
                found.append(
                    FunctionSnapshot(
                        path=path,
                        qualname=qualname,
                        name=node.name,
                        lineno=node.lineno,
                        end_lineno=node.end_lineno or node.lineno,
                        source=segment,
                    )
                )
            next_parents = (*parents, node.name)
            for child in node.body:
                visit(child, next_parents)
            return
        if isinstance(node, ast.ClassDef):
            next_parents = (*parents, node.name)
            for child in node.body:
                visit(child, next_parents)
            return
        for child in ast.iter_child_nodes(node):
            visit(child, parents)

    visit(tree, ())
    found.sort(key=lambda item: (item.path, item.lineno, item.qualname))
    return found


def _extract_javascript(path: str, source: str) -> list[FunctionSnapshot]:
    found: list[FunctionSnapshot] = []
    seen: set[tuple[str, int]] = set()
    for pattern in (_JS_FUNCTION, _JS_ASSIGNED):
        for match in pattern.finditer(source):
            name = match.group("name")
            start = match.start()
            if source[start] == "\n":
                start += 1
            body = _slice_js_function(source, start)
            if body is None:
                continue
            lineno = source.count("\n", 0, start) + 1
            key = (name, lineno)
            if key in seen:
                continue
            seen.add(key)
            found.append(
                FunctionSnapshot(
                    path=path,
                    qualname=name,
                    name=name,
                    lineno=lineno,
                    end_lineno=lineno + body.count("\n"),
                    source=body,
                )
            )
    found.sort(key=lambda item: (item.lineno, item.qualname))
    return found


def _slice_js_function(source: str, start: int) -> str | None:
    brace = source.find("{", start)
    arrow_line_end = source.find("\n", start)
    if brace == -1:
        if arrow_line_end == -1:
            return source[start:].rstrip()
        return source[start:arrow_line_end].rstrip()
    if arrow_line_end != -1 and brace > arrow_line_end and "=>" in source[start:arrow_line_end]:
        return source[start:arrow_line_end].rstrip()

    depth = 0
    for index in range(brace, len(source)):
        char = source[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[start : index + 1]
    return source[start:].rstrip()
