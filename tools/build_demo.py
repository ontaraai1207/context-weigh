"""Build the offline sample with python -m tools.build_demo from the repo root."""

import json
import subprocess
import tempfile
from pathlib import Path

from cw_dashboard import Workspace

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "cw_dashboard"
EXAMPLE = {
    "README.md": "# Book club\n\nRun python -m unittest to check the loan period.\n",
    "library/loans.py": """from datetime import timedelta


def due_date(borrowed, days=14):
    \"\"\"Return the last day a member may keep a book.\"\"\"
    return borrowed + timedelta(days=days)
""",
    "library/catalog.py": """def find_by_title(books, query):
    needle = query.strip().casefold()
    return [book for book in books if needle in book["title"].casefold()]
""",
    "tests/test_loans.py": """import unittest
from datetime import date

from library.loans import due_date


class LoanTests(unittest.TestCase):
    def test_month_boundary(self):
        self.assertEqual(due_date(date(2026, 1, 28)), date(2026, 2, 11))
""",
    "data/books.csv": "id,title,year\n" + "".join(
        f"{i},Tales of the sea vol. {i},{1980+i}\n" for i in range(1, 26)
    ),
    "package-lock.json": json.dumps({
        "name": "book-club", "lockfileVersion": 3,
        "packages": {f"node_modules/sample-{i}": {"version": "1.0.0"} for i in range(40)}
    }, indent=2),
}


def sample():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        subprocess.run(["git", "init", "-q", tmp], check=True)
        for name, content in EXAMPLE.items():
            path = root / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(content.encode())
        subprocess.run(["git", "-C", tmp, "add", "-f", "."], check=True)
        workspace = Workspace(root, 240)
        scan = workspace.scan()
        assert {f["path"] for f in scan["files"]} == set(EXAMPLE)
        parts = {
            name: workspace.preview({"revision": scan["revision"], "paths": [name]})["markdown"]
            for name in EXAMPLE
        }
        examples = {
            task: workspace.recommend({"revision": scan["revision"], "task": task})
            for task in ("Change loan period and update its test", "Fix catalog title search", "Inspect books CSV")
        }
        return {"examples": examples, "name": "book-club", "budget": scan["budget"], "files": scan["files"]}, parts


def build():
    data, parts = sample()
    script = (UI / "app.js").read_text(encoding="utf8")
    start = script.index("async function request(")
    end = script.index("function limit()", start)
    adapter = """
const [sample, parts] = SAMPLE_DATA;
for (const task of Object.keys(sample.examples)) {
  $("task").add(new Option(task, task));
}
const challenge = location.hash === "#challenge";
$("mission").hidden = !challenge;
$("start").hidden = challenge;
addEventListener("hashchange", () => location.reload());
function checkChoice() {
  if (!challenge) return;
  const total = Math.ceil(files.filter(f => picked.has(f.path))
    .reduce((sum, f) => sum + f.bundle_bytes, 0) / 4);
  const source = picked.has("library/loans.py");
  const test = picked.has("tests/test_loans.py");
  let message;
  if (limit() !== 120) message = "Set the budget to 120 to resume the challenge.";
  else if (!picked.size) message = "Choose files from the map or the table.";
  else if (total > 120) message = "Trim " + fmt(total - 120) + " estimated tokens to fit.";
  else if (source && test) message = "Both files fit in " + total +
    " estimated tokens. Open Preview & export and look for the 14-day default and its date test.";
  else if (source) message = "The function fits. Which test would catch a regression?";
  else if (test) message = "You have the test. Where is the default period defined?";
  else message = "Within budget, but the function and its test are missing. Fit picks smaller files first.";
  $("progress").textContent = message;
}
async function request(path, body) {
  if (path === "/scan") return { ...sample, budget: challenge ? 120 : sample.budget };
  if (path === "/recommend") return sample.examples[body.task];
  const markdown = body.paths.map(name => parts[name]).join("");
  return { markdown, tokens: Math.ceil(new TextEncoder().encode(markdown).length / 4) };
}
"""
    script = script.replace("function metrics() {", "function metrics() {\n  checkChoice();")
    payload = json.dumps([data, parts], sort_keys=True).replace("<", r"\u003c")
    script = script[:start] + adapter.replace("SAMPLE_DATA", payload) + script[end:]
    script = script.replace('$("refresh").onclick = refresh;', '$("refresh").onclick = () => location.reload();')
    start = script.index('$("status").textContent =')
    end = script.index('$("total").textContent', start)
    script = script[:start] + '$("status").textContent = "Synthetic files only · Try Fit to budget, then Preview & export.";\n    ' + script[end:]
    css = (UI / "style.css").read_text(encoding="utf8")
    css += """
.sample {padding:12px 0;display:flex;gap:16px;flex-wrap:wrap;font-size:14px}
.sample a {color:var(--accent);font-weight:600}
.sample strong {margin-right:auto}
#mission {padding:18px 22px;border:1px solid var(--line);background:var(--paper);border-radius:16px}
#mission h2 {font-size:20px}
#mission p {margin:7px 0;line-height:1.5}
#mission a {color:var(--accent);font-weight:600}
#progress {background:var(--soft);padding:10px 14px;border-radius:8px;font-weight:600}
#mission details {margin:12px 0}
#mission summary {cursor:pointer}
#mission code {overflow-wrap:anywhere}
"""
    html = (UI / "index.html").read_text(encoding="utf8")
    start = html.index('<input id="task"')
    end = html.index('/>', start) + 2
    html = html[:start] + '<select id="task" aria-label="Example task"></select>' + html[end:]
    html = html.replace("Rank the whole scan locally.", "Preset tasks use rankings computed offline by Context Weigh.")
    html = html.replace('Repository overview', 'Interactive demo')
    html = html.replace('<title>', """<meta name="description" content="Choose files for a coding task in a sample Git repo. Try the 120-token challenge without installing or uploading anything." />
    <meta property="og:title" content="Context Weigh · Which files would you keep in 120 tokens?" />
    <meta property="og:image" content="https://ontaraai1207.github.io/context-weigh/dashboard.png" />
    <title>""")
    html = html.replace('<link rel="stylesheet" href="/style.css" />', f'<style>{css}</style>')
    html = html.replace('<script defer src="/app.js"></script>', '<!-- Generated by tools/build_demo.py -->')
    html = html.replace('Local session', 'Demo').replace('>Refresh', '>Reset')
    html = html.replace('<main class="wrap">', """<main class="wrap">
      <nav class="sample" aria-label="Demo links">
        <strong>Try the dashboard · No uploads</strong>
        <a id="start" href="#challenge">Try the 120-token challenge</a>
        <a href="https://ontaraai1207.github.io/context-weigh/#install">Install v1.1.1 ↗</a>
        <a href="https://github.com/ontaraai1207/context-weigh/issues/new?template=feedback.yml">Give feedback ↗</a>
      </nav>
      <section id="mission" aria-labelledby="goal" hidden>
        <h2 id="goal">Can you fix a loan period in 120 tokens?</h2>
        <p>Change the default from 14 days to 21 and update its test. Try
        <b>Fit to budget</b>, then <b>Match files</b> and <b>Use suggestions</b>.
        Your goal is to pick the files you would send to a coding assistant.</p>
        <p id="progress" role="status"></p>
        <details>
          <summary>Show a working selection</summary>
          <p>Keep only <code>library/loans.py</code> and <code>tests/test_loans.py</code>.
          Their Markdown takes an estimated 118 tokens. Fit picks smaller files first. Match files uses task relevance.</p>
        </details>
        <a href="https://github.com/ontaraai1207/context-weigh/issues/8">What surprised you? Reply on GitHub ↗</a>
        <p>Only fictional files are used. Nothing is submitted automatically.
        GitHub comments are public.</p>
        <a href="https://ontaraai1207.github.io/context-weigh/120-tokens.html">See the comparison</a> · <a href="#">Exit challenge</a>
      </section>""")
    html = html.replace('<pre id="source"></pre>', """<pre id="source"></pre>
      <p class="sample"><a id="reply" target="_blank" rel="noopener noreferrer"
        href="https://github.com/ontaraai1207/context-weigh/issues/8">Review sample filenames and give feedback on GitHub ↗</a></p>""")
    script += """
$("reply").addEventListener("click", () => {
  const note = "Demo task — " + $("task").value + "\\nFiles I kept — " +
    sample.files.filter(f => picked.has(f.path)).map(f => f.path).join(", ") +
    "\\nBudget — " + limit() + " estimated tokens";
  $("reply").href = "https://github.com/ontaraai1207/context-weigh/issues/new?template=feedback.yml&example=" +
    encodeURIComponent(note);
});
"""
    assert "fetch(" not in script and "</script" not in script.lower()
    return html.replace("</body>", f"<script>{script}</script></body>")


if __name__ == "__main__":
    (ROOT / "docs/try.html").write_bytes(build().encode())
