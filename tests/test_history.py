"""History walk tests against a fixture git repository."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from funchist.gitcmd import GitError
from funchist.history import trace_function
from tests.fixture_repo import build_fixture_repo


class HistoryFixtureTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = build_fixture_repo(Path(self._tmp.name) / "repo")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_greet_follows_rename_and_file_move(self) -> None:
        report = trace_function(self.repo, "greet")
        subjects = [step.commit.subject for step in report.steps]
        self.assertEqual(
            subjects,
            [
                "Add greet",
                "Greet uses an f-string",
                "Greet strips the name",
                "Rename greet to welcome and move it",
                "Welcome handles empty names",
            ],
        )
        self.assertNotIn("Touch only the README", subjects)
        self.assertGreaterEqual(report.skipped_commits, 1)
        self.assertEqual(report.steps[0].change, "added")
        self.assertIn("return 'hi ' + name", report.steps[0].snapshot.source if report.steps[0].snapshot else "")
        self.assertEqual(report.steps[3].change, "renamed and moved")
        moved = report.steps[3].snapshot
        self.assertIsNotNone(moved)
        assert moved is not None
        self.assertEqual(moved.name, "welcome")
        self.assertEqual(moved.path, "greetings.py")
        self.assertIn("cleaned = name.strip()", moved.source)
        last = report.steps[4].snapshot
        self.assertIsNotNone(last)
        assert last is not None
        self.assertIn("or 'friend'", last.source)
        self.assertEqual(report.names, ("greet", "welcome"))
        self.assertEqual(report.paths, ("hello.py", "greetings.py"))

    def test_welcome_recovers_earlier_greet_history(self) -> None:
        report = trace_function(self.repo, "welcome")
        subjects = [step.commit.subject for step in report.steps]
        self.assertEqual(subjects[0], "Add greet")
        self.assertEqual(subjects[-1], "Welcome handles empty names")
        self.assertIn("Rename greet to welcome and move it", subjects)
        self.assertEqual(report.names, ("greet", "welcome"))
        self.assertEqual(report.paths, ("hello.py", "greetings.py"))

    def test_file_filter_still_follows_the_move(self) -> None:
        report = trace_function(self.repo, "greet", file_filter="hello.py")
        self.assertEqual(report.paths, ("hello.py", "greetings.py"))
        self.assertEqual(report.steps[-1].snapshot.path if report.steps[-1].snapshot else "", "greetings.py")

    def test_farewell_changes_only_when_added(self) -> None:
        report = trace_function(self.repo, "farewell")
        self.assertEqual(len(report.steps), 1)
        self.assertEqual(report.steps[0].commit.subject, "Add greet")
        self.assertEqual(report.steps[0].change, "added")
        self.assertGreaterEqual(report.skipped_commits, 5)

    def test_missing_function_has_no_steps(self) -> None:
        report = trace_function(self.repo, "missing_fn")
        self.assertEqual(report.steps, ())

    def test_not_a_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(GitError):
                trace_function(Path(tmp), "greet")


if __name__ == "__main__":
    unittest.main()
