import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from context_weigh import main, scan


class RepositoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        subprocess.run(["git", "init", "-q", self.root], check=True)
        for name, data in [("a.txt", b"12345"), ("b.txt", b"123"), ("img", b"a\0b")]:
            (self.root / name).write_bytes(data)
        subprocess.run(["git", "add", "."], cwd=self.root, check=True)
        (self.root / "private").write_bytes(b"untracked")

    def test_scope_and_order(self):
        rows, skipped = scan(self.root)
        self.assertEqual([r["path"] for r in rows], ["a.txt", "b.txt"])
        self.assertEqual(skipped, 1)

    def test_filter(self):
        self.assertEqual(scan(self.root, ["b*"])[0], [{"path": "b.txt", "bytes": 3}])

    def test_missing(self):
        (self.root / "b.txt").unlink()
        self.assertEqual(scan(self.root)[1], 2)

    def test_budget_and_json(self):
        for budget, status in [(1, 1), (2, 0)]:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([str(self.root), "--json", "--budget", str(budget)]), status)
            self.assertEqual(json.loads(out.getvalue())["estimated_tokens"], 2)

    def test_empty(self):
        self.assertEqual(scan(self.root, ["absent"]), ([], 0))
