"""Fixture repository used by tests and the demo command."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

COMMITS: tuple[tuple[str, dict[str, str | None]], ...] = (
    (
        "Add greet",
        {
            "hello.py": (
                "def greet(name):\n"
                "    return 'hi ' + name\n"
                "\n"
                "\n"
                "def farewell(name):\n"
                "    return 'bye ' + name\n"
            ),
            "README.md": "fixture repo\n",
        },
    ),
    (
        "Touch only the README",
        {
            "README.md": "fixture repo\n\nDocs only. greet is unchanged.\n",
        },
    ),
    (
        "Greet uses an f-string",
        {
            "hello.py": (
                "def greet(name):\n"
                "    return f'hi {name}'\n"
                "\n"
                "\n"
                "def farewell(name):\n"
                "    return 'bye ' + name\n"
            ),
        },
    ),
    (
        "Greet strips the name",
        {
            "hello.py": (
                "def greet(name):\n"
                "    cleaned = name.strip()\n"
                "    return f'hi {cleaned}'\n"
                "\n"
                "\n"
                "def farewell(name):\n"
                "    return 'bye ' + name\n"
            ),
        },
    ),
    (
        "Rename greet to welcome and move it",
        {
            "hello.py": (
                "def farewell(name):\n"
                "    return 'bye ' + name\n"
            ),
            "greetings.py": (
                "def welcome(name):\n"
                "    cleaned = name.strip()\n"
                "    return f'hi {cleaned}'\n"
            ),
        },
    ),
    (
        "Welcome handles empty names",
        {
            "greetings.py": (
                "def welcome(name):\n"
                "    cleaned = name.strip() or 'friend'\n"
                "    return f'hi {cleaned}'\n"
            ),
        },
    ),
)


def build_fixture_repo(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-b", "main")
    _git(root, "config", "user.name", "Fixture Author")
    _git(root, "config", "user.email", "fixture@example.invalid")
    env = os.environ.copy()

    for index, (subject, files) in enumerate(COMMITS):
        date = f"2026-01-0{index + 1}T12:00:00+00:00"
        env["GIT_AUTHOR_DATE"] = date
        env["GIT_COMMITTER_DATE"] = date
        for relative, content in files.items():
            path = root / relative
            if content is None:
                if path.exists():
                    path.unlink()
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-m", subject, env=env)
    return root


def _git(repo: Path, *args: str, env: dict[str, str] | None = None) -> None:
    subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
