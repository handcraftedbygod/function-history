"""Build the fixture repository and print the greet timeline."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from typing import Sequence

from funchist.demo_fixture import build_fixture_repo
from funchist.history import trace_function
from funchist.render_html import render_html
from funchist.render_text import render_text


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="funchist demo",
        description="Build the fixture repo and show greet across a rename and a file move.",
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=Path("/tmp/funchist-demo-repo"),
        help="Directory for the fixture repo (default: /tmp/funchist-demo-repo)",
    )
    parser.add_argument(
        "--html",
        type=Path,
        default=Path("/tmp/funchist-timeline.html"),
        help="HTML timeline path (default: /tmp/funchist-timeline.html)",
    )
    parser.add_argument(
        "--function",
        default="greet",
        help="Function name to follow (default: greet)",
    )
    args = parser.parse_args(argv)

    if args.dir.exists():
        if _is_previous_fixture(args.dir):
            shutil.rmtree(args.dir)
        else:
            parser.error(
                f"demo directory already exists and is not a previous fixture: {args.dir}"
            )

    repo = build_fixture_repo(args.dir)
    report = trace_function(repo, args.function)
    args.html.parent.mkdir(parents=True, exist_ok=True)
    args.html.write_text(render_html(report), encoding="utf-8")
    sys.stdout.write(render_text(report))
    sys.stdout.write(f"HTML timeline: {args.html.resolve()}\n")
    sys.stdout.write(f"Fixture repo: {repo.resolve()}\n")
    return 0 if report.steps else 1


def _is_previous_fixture(path: Path) -> bool:
    return (path / ".git").is_dir() and (path / "hello.py").is_file()


if __name__ == "__main__":
    raise SystemExit(main())
