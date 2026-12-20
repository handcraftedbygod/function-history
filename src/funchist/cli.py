"""Command-line interface for funchist."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from funchist import __version__
from funchist.demo import main as demo_main
from funchist.gitcmd import GitError
from funchist.history import trace_function
from funchist.render_html import render_html
from funchist.render_text import render_text
from funchist.serialize import report_to_dict


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="funchist",
        description=(
            "Walk a git repository and show one function's body at each commit "
            "that changed it, following renames and file moves."
        ),
    )
    parser.add_argument("repo", type=Path, help="Path to a local git repository")
    parser.add_argument("function", help="Function name, or Class.method for a method")
    parser.add_argument(
        "--file",
        dest="file_filter",
        help="Find the function in this path first; later moves are still followed",
    )
    parser.add_argument(
        "--rev",
        default="HEAD",
        help="Revision to walk (default: HEAD)",
    )
    parser.add_argument("--html", type=Path, metavar="PATH", help="Write an HTML timeline")
    parser.add_argument("--json", type=Path, metavar="PATH", help="Write a JSON report")
    parser.add_argument("--quiet", action="store_true", help="Do not print the text report")
    parser.add_argument("--version", action="version", version=f"funchist {__version__}")
    parser.epilog = "Demo: funchist demo --help"
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    if args_list[:1] == ["demo"]:
        return demo_main(args_list[1:])

    parser = build_parser()
    args = parser.parse_args(args_list)

    try:
        report = trace_function(
            args.repo,
            args.function,
            revision=args.rev,
            file_filter=args.file_filter,
        )
    except GitError as exc:
        print(f"funchist: {exc}", file=sys.stderr)
        return 2

    if not report.steps:
        if args.html is not None:
            _write(args.html, render_html(report))
        if args.json is not None:
            _write(args.json, json.dumps(report_to_dict(report), indent=2) + "\n")
        if not args.quiet:
            sys.stdout.write(render_text(report))
        return 1

    if args.html is not None:
        _write(args.html, render_html(report))
    if args.json is not None:
        _write(args.json, json.dumps(report_to_dict(report), indent=2) + "\n")
    if not args.quiet:
        sys.stdout.write(render_text(report))
    return 0


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
