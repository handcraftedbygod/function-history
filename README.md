# function-history (`funchist`)

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![Typed: strict mypy](https://img.shields.io/badge/typing-strict%20mypy-blue)

**Walk git history for a single function and print its body at every commit that changed it — even after it gets renamed or moved to another file.**

`git log -L` tracks a line range in one file and breaks when a function moves or changes names. `funchist` parses Python with the AST (plus a lightweight JS/TS matcher), skips commits that did not touch the function, and follows renames and file moves by body similarity.

![Animated demo of funchist following greet across five commits, skipping an unchanged README commit and tracking its rename and move to welcome in greetings.py](docs/assets/demo.gif)

---

## Quickstart

Requires **Python 3.11+** and `git` on `PATH`. Zero Python runtime dependencies.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

# 1. Run the built-in demo (creates a fixture repo and follows greet -> welcome)
funchist demo --dir /tmp/funchist-demo-repo --html /tmp/funchist-timeline.html

# 2. Ask for the new name and recover the full earlier history
funchist /tmp/funchist-demo-repo welcome
```

---

## Usage

```bash
# Follow a function in any local git repository
funchist path/to/repo greet

# Export a self-contained HTML timeline and JSON output
funchist path/to/repo greet --html timeline.html --json timeline.json

# Target a class method, starting file, or specific revision
funchist path/to/repo Greeter.greet --file hello.py --rev HEAD
```

- `--file` only selects where to locate the function first; subsequent moves to other files are still followed.
- **Exit codes:** `0` when at least one changing commit is found, `1` when the function never appears, `2` when the target path is not a git repository.

---

## How it works

```
repo + function name
        │
     gitcmd.py         read-only git: rev-list, ls-tree, show
        │
     extract.py        Python AST extractor + lightweight JS/TS matcher
        │
     follow.py         same name first; otherwise one unambiguous body match
        │
     history.py        locate latest definition, walk backward to birth & forward to HEAD
        │
     cli.py            terminal output + optional HTML timeline and JSON
```

### Scope & limits

- Follows **first-parent** commits (side branches are not expanded).
- Rename/move tracking requires a similar body; a rename combined with a near-total rewrite can break the chain. Ambiguous ties stop rather than guess.
- Compares source text, so reformatting a function counts as a change.
- Python extraction requires parseable syntax per commit; binary/undecodable files are skipped. The repository is read, never executed.

---

## Development

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -t . -v
```

## License

MIT. See [LICENSE](LICENSE).
