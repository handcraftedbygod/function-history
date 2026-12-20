# funchist

`git log -L` follows a line range in one file. `funchist` follows one function. Give it a git repo and a function name. It walks first-parent history, keeps the commits that changed that function, and prints the function body at each of those steps. If the function is renamed or moved to another file, the timeline continues.

Python definitions are read with the AST. The HTML timeline is a single page: each card is one changing commit, with the body at that step.

## Setup

Python 3.11 or newer, and `git` on `PATH`. No Python runtime dependencies.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Demo

This is the command to run for a review. It builds the fixture repository, follows `greet` across a rename and a file move, and writes an HTML timeline.

```bash
rm -rf /tmp/funchist-demo-repo /tmp/funchist-timeline.html
PYTHONPATH=src python3 -m funchist demo --dir /tmp/funchist-demo-repo --html /tmp/funchist-timeline.html
```

A reviewer should see five steps:

1. **Add greet** - `greet` appears in `hello.py` as `return 'hi ' + name`.
2. **Greet uses an f-string** - the body becomes `return f'hi {name}'`.
3. **Greet strips the name** - the body stores `name.strip()` and returns that.
4. **Rename greet to welcome and move it** - the same body is now `welcome` in `greetings.py`. The card is labeled `renamed and moved`.
5. **Welcome handles empty names** - `welcome` uses `name.strip() or 'friend'`.

The README-only commit **Touch only the README** is omitted. The header lists names `greet → welcome` and files `hello.py → greetings.py`. Open `/tmp/funchist-timeline.html` to read the same five cards with each body.

Asking for the new name recovers the earlier history:

```bash
PYTHONPATH=src python3 -m funchist /tmp/funchist-demo-repo welcome --html /tmp/funchist-welcome.html
```

## Run on another repository

```bash
funchist path/to/repo greet
funchist path/to/repo greet --html timeline.html --json timeline.json
funchist path/to/repo Greeter.greet --file hello.py --rev HEAD
```

`--file` only chooses where to find the function first. Later moves are still followed.

Exit status is `0` when at least one changing commit is found, `1` when the function never appears, and `2` when the path is not a git repository.

## Tests

The suite builds the same fixture repository: `greet` is added, left alone by a README-only commit, edited twice, then renamed to `welcome` and moved to `greetings.py`.

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -t . -v
```

## Architecture

```
repo + function name
        |
     gitcmd.py         read-only git: rev-list, ls-tree, show
        |
     extract.py        Python AST, plus a small JavaScript matcher
        |
     follow.py         same name first; otherwise one clear body match
        |
     history.py        find the latest definition, walk backward and forward
        |
     cli.py            text on stdout; optional HTML timeline and JSON
```

`trace_function()` finds the latest commit that still has the requested name, then walks backward to the birth of that body and forward to `HEAD`. At each commit it prefers the same name. If that name is gone, it accepts one other function whose body is similar after the name itself is ignored. That is how a rename-plus-move stays on one timeline.

## Limits

- History follows first-parent commits. Side branches are not expanded.
- Rename and move matching needs a similar body. A rename that also rewrites most of the function can break the link.
- If two candidate functions look equally similar, the walk stops rather than guess.
- Python extraction needs a parseable file. A syntax error hides functions in that file for that commit.
- JavaScript and TypeScript matching is brace-based and does not understand every syntax form.
- The tool compares source text. A reformat of the function counts as a change.
- Binary files and undecodable blobs are skipped.
- The repository is read, not executed.

## License

MIT. See [LICENSE](LICENSE).
