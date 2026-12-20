"""CLI, HTML, demo, and extraction tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from funchist.cli import main
from funchist.extract import extract_functions
from funchist.history import trace_function
from funchist.render_html import render_html
from tests.fixture_repo import build_fixture_repo


class ExtractTests(unittest.TestCase):
    def test_python_method_qualname(self) -> None:
        source = (
            "class Greeter:\n"
            "    def greet(self, name):\n"
            "        return name\n"
        )
        found = extract_functions("hello.py", source, "Greeter.greet")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].qualname, "Greeter.greet")
        self.assertIn("return name", found[0].source)

    def test_javascript_function(self) -> None:
        source = "export function greet(name) {\n  return name;\n}\n"
        found = extract_functions("hello.js", source, "greet")
        self.assertEqual(len(found), 1)
        self.assertIn("return name;", found[0].source)


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = build_fixture_repo(Path(self._tmp.name) / "repo")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_html_and_json_follow_rename_and_move(self) -> None:
        html_path = Path(self._tmp.name) / "timeline.html"
        json_path = Path(self._tmp.name) / "timeline.json"
        code = main(
            [
                str(self.repo),
                "greet",
                "--html",
                str(html_path),
                "--json",
                str(json_path),
                "--quiet",
            ]
        )
        self.assertEqual(code, 0)
        html = html_path.read_text(encoding="utf-8")
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("Greet uses an f-string", html)
        self.assertIn("return f&#x27;hi {name}&#x27;", html)
        self.assertIn("Rename greet to welcome and move it", html)
        self.assertIn("greetings.py", html)
        self.assertIn("welcome", html)
        self.assertNotIn("Touch only the README", html)
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["function"], "greet")
        self.assertEqual(payload["names"], ["greet", "welcome"])
        self.assertEqual(payload["paths"], ["hello.py", "greetings.py"])
        self.assertEqual(payload["steps"][3]["change"], "renamed and moved")

    def test_html_escapes_markup(self) -> None:
        report = trace_function(self.repo, "greet")
        html = render_html(report)
        self.assertNotIn("<script>", html)
        source = "def greet(name):\n    return '<script>alert(1)</script>'\n"
        found = extract_functions("x.py", source, "greet")
        self.assertIn("<script>", found[0].source)

    def test_missing_repo_returns_2(self) -> None:
        code = main([str(Path(self._tmp.name) / "nope"), "greet", "--quiet"])
        self.assertEqual(code, 2)

    def test_missing_function_returns_1(self) -> None:
        buffer = StringIO()
        with patch("sys.stdout", buffer):
            code = main([str(self.repo), "missing_fn"])
        self.assertEqual(code, 1)
        self.assertIn("No commits changed this function.", buffer.getvalue())

    def test_help_mentions_demo(self) -> None:
        buffer = StringIO()
        with patch("sys.stdout", buffer):
            with self.assertRaises(SystemExit) as raised:
                main(["--help"])
        self.assertEqual(raised.exception.code, 0)
        self.assertIn("funchist demo --help", buffer.getvalue())
        self.assertIn("Class.method", buffer.getvalue())

    def test_demo_writes_html(self) -> None:
        demo_dir = Path(self._tmp.name) / "demo-repo"
        html_path = Path(self._tmp.name) / "demo.html"
        buffer = StringIO()
        with patch("sys.stdout", buffer):
            code = main(["demo", "--dir", str(demo_dir), "--html", str(html_path)])
        self.assertEqual(code, 0)
        self.assertTrue(html_path.is_file())
        output = buffer.getvalue()
        self.assertIn("renamed and moved", output)
        self.assertIn("greetings.py", output)


if __name__ == "__main__":
    unittest.main()
