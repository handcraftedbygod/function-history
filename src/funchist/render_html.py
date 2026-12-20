"""Self-contained HTML timeline meant to be read in about a minute."""

from __future__ import annotations

import html

from funchist.models import HistoryReport, HistoryStep


def render_html(report: HistoryReport) -> str:
    title = f"Function history: {report.function}"
    summary = _summary(report)
    steps_html = (
        "\n      ".join(
            _step_html(index, len(report.steps), step)
            for index, step in enumerate(report.steps, start=1)
        )
        if report.steps
        else '<p class="empty">No commits changed this function.</p>'
    )
    notes = "\n      ".join(f"<li>{html.escape(note)}</li>" for note in report.notes)
    if notes:
        notes = "      " + notes
    names = " → ".join(report.names) if report.names else "none"
    paths = " → ".join(report.paths) if report.paths else "none"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <style>
    :root {{
      --bg: #f4f1ea;
      --ink: #1d1b18;
      --muted: #5e5a53;
      --line: #d5cfc3;
      --card: #fffdf8;
      --accent: #2c4a6e;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font: 16px/1.5 "Iowan Old Style", Palatino, serif;
      color: var(--ink);
      background: var(--bg);
    }}
    main {{
      max-width: 880px;
      margin: 0 auto;
      padding: 2.4rem 1.2rem 4rem;
    }}
    h1 {{ margin: 0 0 0.3rem; font-size: 1.8rem; }}
    h2 {{ font-size: 1.1rem; margin: 1.8rem 0 0.5rem; }}
    .lede, .meta, .note {{ color: var(--muted); }}
    .summary {{
      background: var(--card);
      border: 1px solid var(--line);
      padding: 0.9rem 1rem;
      margin: 1rem 0 1.4rem;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 0 0 1.5rem;
      font-family: ui-monospace, Menlo, Consolas, monospace;
      font-size: 0.84rem;
    }}
    th, td {{
      text-align: left;
      border-bottom: 1px solid var(--line);
      padding: 0.35rem 0.3rem;
    }}
    th {{ color: var(--muted); width: 12rem; }}
    ol.timeline {{
      list-style: none;
      margin: 0;
      padding: 0 0 0 1.1rem;
      border-left: 2px solid var(--line);
    }}
    ol.timeline li {{
      position: relative;
      margin: 0 0 1.3rem;
      padding: 0 0 0 1.1rem;
    }}
    ol.timeline li::before {{
      content: "";
      position: absolute;
      left: -1.42rem;
      top: 0.45rem;
      width: 0.7rem;
      height: 0.7rem;
      border-radius: 50%;
      background: var(--accent);
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--line);
      padding: 0.9rem 1rem;
    }}
    .sha {{
      font-family: ui-monospace, Menlo, Consolas, monospace;
      color: var(--accent);
    }}
    .change {{
      text-transform: uppercase;
      letter-spacing: 0.04em;
      font-size: 0.75rem;
      color: var(--muted);
    }}
    .stepno {{ color: var(--muted); font-size: 0.85rem; }}
    pre {{
      overflow: auto;
      background: #efeae1;
      border: 1px solid var(--line);
      padding: 0.75rem 0.9rem;
      font-size: 0.8rem;
    }}
    .empty {{ color: var(--muted); font-style: italic; }}
    footer {{ margin-top: 2rem; color: var(--muted); font-size: 0.9rem; }}
  </style>
</head>
<body>
  <main>
    <h1>{html.escape(title)}</h1>
    <p class="lede">Read top to bottom. Each card is one commit that changed this function, with the body at that step. Unrelated commits are omitted.</p>
    <div class="summary"><p>{html.escape(summary)}</p></div>
    <table>
      <tbody>
        <tr><th>Asked for</th><td>{html.escape(report.function)}</td></tr>
        <tr><th>Names followed</th><td>{html.escape(names)}</td></tr>
        <tr><th>Files followed</th><td>{html.escape(paths)}</td></tr>
        <tr><th>Revision</th><td>{html.escape(report.revision)}</td></tr>
        <tr><th>Steps</th><td>{len(report.steps)}</td></tr>
        <tr><th>Unchanged commits skipped</th><td>{report.skipped_commits}</td></tr>
      </tbody>
    </table>
    <ol class="timeline">
      {steps_html}
    </ol>
    <h2>Notes</h2>
    <ul class="note">{notes}</ul>
    <footer>
      funchist reads git history and source text. It does not run the repository or the function.
    </footer>
  </main>
</body>
</html>
"""


def _summary(report: HistoryReport) -> str:
    if not report.steps:
        return f"No history was found for {report.function}."
    parts = [f"{len(report.steps)} commit(s) changed this function."]
    if len(report.names) > 1:
        parts.append("Names: " + " → ".join(report.names) + ".")
    if len(report.paths) > 1:
        parts.append("Files: " + " → ".join(report.paths) + ".")
    parts.append(f"{report.skipped_commits} commit(s) left it unchanged.")
    return " ".join(parts)


def _step_html(index: int, total: int, step: HistoryStep) -> str:
    if step.snapshot is None:
        body = '<p class="empty">Function not present at this commit.</p>'
        identity = ""
    else:
        snapshot = step.snapshot
        identity = (
            f"{snapshot.qualname} · {snapshot.path}:"
            f"{snapshot.lineno}-{snapshot.end_lineno}"
        )
        body = f"<pre>{html.escape(snapshot.source)}</pre>"
    identity_html = (
        f'          <p class="meta">{html.escape(identity)}</p>\n' if identity else ""
    )
    return (
        "<li>\n"
        '        <div class="card">\n'
        f'          <div class="stepno">Step {index} of {total}</div>\n'
        f'          <div class="change">{html.escape(step.change)}</div>\n'
        f'          <div><span class="sha">{html.escape(step.commit.short_sha)}</span> · '
        f"{html.escape(step.commit.authored_at)} · {html.escape(step.commit.author)}</div>\n"
        f"          <p>{html.escape(step.commit.subject)}</p>\n"
        f'          <p class="meta">{html.escape(step.note)}</p>\n'
        f"{identity_html}"
        f"          {body}\n"
        "        </div>\n"
        "      </li>"
    )
