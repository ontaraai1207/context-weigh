import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from context_weigh import main


class Features(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.git("init", "-q")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True)

    def files(self, mapping):
        for name, data in mapping.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data if isinstance(data, bytes) else data.encode())
        self.git("add", "-f", ".")

    def run_json(self, *args, task=None, root=None, status=0):
        cli = ["select", task, "--root"] if task is not None else []
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(
                main(cli + [str(root or self.root), "--json", *args]), status
            )
        return json.loads(buf.getvalue())

    def paths(self, *args, **kw):
        return [f["path"] for f in self.run_json(*args, **kw)["selected"]]

    def test_breakdowns(self):
        self.files({"src/x.py": "12345", "src/y.py": "123", "a.ts": "abc", "z": ""})
        r = self.run_json("--top", "1")
        self.assertEqual(r["languages"], {"Python": 2, "TypeScript": 1, "Other": 0})
        self.assertEqual(r["folders"], {"src": 2, ".": 1})
        self.assertEqual(r["largest"][0]["tokens"], 2)
        self.assertEqual(len(r["largest"]), 1)

    def test_css_language(self):
        files = {"layout.css": "12345678", "THEME.CSS": "1234", "a.unknown": "1234"}
        self.files(files)
        report = self.run_json()
        self.assertEqual(report["languages"], {"CSS": 3, "Other": 1})
        self.assertEqual(report["estimated_tokens"], 4)

    def test_component_language_breakdown(self):
        files = {"Card.vue": "<p>é</p>", "List.svelte": "abcd", "a.unknown": "12345"}
        self.files(files)
        report = self.run_json()
        self.assertEqual(report["languages"], {"Vue": 3, "Svelte": 1, "Other": 2})
        self.assertEqual(report["bytes"], sum(len(s.encode()) for s in files.values()))
        self.assertEqual(report["estimated_tokens"], 5)

    def test_explicit_module_extensions(self):
        files = {
            "a.mts": "12345678",
            "b.cts": "1234",
            "c.cjs": "12345678",
            "d.unknown": "1234",
        }
        self.files(files)
        report = self.run_json()
        self.assertEqual(
            report["languages"], {"TypeScript": 3, "JavaScript": 2, "Other": 1}
        )
        self.assertEqual(report["bytes"], sum(len(s) for s in files.values()))

    def test_cpp_source_and_header_breakdown(self):
        files = {
            "main.cpp": "1234",
            "io.cc": "1234",
            "parse.cxx": "1234",
            "io.hh": "1234",
            "api.HPP": "1234",
            "parse.hxx": "1234",
            "shared.h": "1234",
            "legacy.c": "1234",
            "data.unknown": "1234",
        }
        self.files(files)
        report = self.run_json()
        self.assertEqual(
            report["languages"], {"C++": 6, "C/C++": 1, "C": 1, "Other": 1}
        )
        self.assertEqual(report["estimated_tokens"], 9)

    def test_price_and_window(self):
        self.files({"a": "x" * 4000})
        r = self.run_json("--window", "500", "--price", "2.5")
        self.assertEqual(r["window_percent"], 200)
        self.assertEqual(r["input_cost_usd"], 0.0025)

    def test_ignore_rules_at_root_and_in_subdir(self):
        self.files(
            {
                "src/a.py": "login",
                "src/b.py": "login2",
                "src/c.js": "login3",
                "other.py": "login4",
            }
        )
        (self.root / ".contextweighignore").write_text(
            "# scope\n/src/*.py\n!src/b.py\n"
        )
        self.assertEqual(self.run_json()["ignored"], 1)
        self.assertEqual(
            self.paths(task="login", root=self.root / "src"), ["src/b.py", "src/c.js"]
        )

    def test_tracked_listing_without_deduplicate_flag(self):
        self.files({"src/keep.py": "keep", "src/ignore.log": "ignored"})
        (self.root / ".contextweighignore").write_text("*.log\n")
        real_check_output = subprocess.check_output

        def old_git_listing(command, *args, **kwargs):
            if "ls-files" in command:
                if "--deduplicate" in command:
                    raise subprocess.CalledProcessError(129, command)
                result = real_check_output(command, *args, **kwargs)
                return b"".join(
                    (path + b"\0") * 2
                    for path in result.split(b"\0")
                    if path
                )
            return real_check_output(command, *args, **kwargs)

        with patch("context_weigh.subprocess.check_output", side_effect=old_git_listing):
            for root in (self.root, self.root / "src"):
                with self.subTest(root=root):
                    report = self.run_json(root=root)
                    self.assertEqual(report["files"], 1)
                    self.assertEqual(report["bytes"], 4)
                    self.assertEqual(report["ignored"], 1)
                    self.assertEqual(
                        [row["path"] for row in report["largest"]], ["src/keep.py"]
                    )

    def test_ignore_file_excludes_itself(self):
        self.files({".contextweighignore": "*.log\n", "example.log": "secret"})
        self.assertEqual(self.run_json()["files"], 0)

    def test_duplicates_and_noise(self):
        self.files(
            {
                "build/a.js": "login",
                "z.js": "login",
                "package-lock.json": "{}",
                "f.py": "# AUTO-GENERATED",
                "a.min.js": "x",
                "empty": "",
                "zero": "",
            }
        )
        r = self.run_json()
        self.assertEqual(r["duplicates"], {"build/a.js": "z.js"})
        self.assertEqual(len(r["flagged"]), 4)
        self.assertEqual(self.paths(task="login"), ["z.js"])

    def test_nonadjacent_duplicate_bytes(self):
        self.files({"a": "x" * 150000, "b": "x" * 150000 + "y", "c": "x" * 150000})
        self.assertEqual(self.run_json()["duplicates"], {"c": "a"})

    def test_binary_after_header(self):
        self.files({"data": b"x" * 150000 + b"\0"})
        self.assertEqual(self.run_json()["skipped"], 1)

    def test_symlink_handling(self):
        self.files({"a": "login"})
        try:
            (self.root / "link").symlink_to(self.root / "a")
        except OSError:
            self.skipTest("Symlink creation unavailable")
        self.git("add", "link")
        self.assertEqual(self.run_json()["skipped"], 1)
        (self.root / ".contextweighignore").symlink_to(self.root / "a")
        self.error([str(self.root)])

    def test_python_dependencies(self):
        self.files(
            {
                "src/pkg/login.py": "from . import session\nimport pkg.storage\n",
                "src/pkg/session.py": "pass",
                "src/pkg/storage.py": "db = 1",
                "other.py": "foo",
            }
        )
        r = self.run_json(task="Fix login bug")
        self.assertEqual(
            [f["path"] for f in r["selected"]],
            ["src/pkg/login.py", "src/pkg/session.py", "src/pkg/storage.py"],
        )
        self.assertIn("imported by src/pkg/login.py", r["selected"][1]["reasons"])

    def test_ts_dependencies(self):
        self.files(
            {
                "web/auth.tsx": 'import { x } from "./lib"; require("../db.js");',
                "web/lib/index.ts": "export const x = 2",
                "db.js": "export default 1",
            }
        )
        self.assertEqual(
            set(self.paths(task="auth")), {"web/auth.tsx", "web/lib/index.ts", "db.js"}
        )

    def test_identifier_and_definition_rank(self):
        self.files(
            {
                "readme.md": "createSession",
                "lib.py": "def create_session(): pass",
                "x.py": "recreation",
                "broken.py": "createSession(",
            }
        )
        self.assertEqual(
            self.paths(task="createSession"), ["lib.py", "broken.py", "readme.md"]
        )

    def test_filename_and_directory(self):
        self.files({"login.py": "pass", "login/utils.py": "1234", "z": "login"})
        self.assertEqual(self.paths(task="login"), ["login.py", "login/utils.py", "z"])

    def test_no_match_or_zero(self):
        self.files({"login.py": "pass"})
        self.assertEqual(self.paths(task="unrelated"), [])
        self.assertEqual(self.paths("--budget", "0", task="login"), [])

    def test_skip_large_then_fill_to_limit(self):
        self.files({"login.py": "x" * 120, "x.py": "login", "z.py": "login = 2"})
        r = self.run_json(
            "--budget", "2", "--window", "8", "--price", "1", task="login"
        )
        self.assertEqual(r["selected_tokens"], 2)
        self.assertEqual(r["selected"][0]["path"], "x.py")
        self.assertEqual(r["omitted"], {"over_budget": 2})
        self.assertEqual(r["remaining"], 0)
        self.assertEqual(r["did_not_fit"][0]["path"], "login.py")
        self.assertEqual(r["window_percent"], 25)
        self.assertEqual(r["input_cost_usd"], 0.000002)

    def test_budget_invariant(self):
        self.files({f"login{i}.py": f"login {i}" + "!" * i for i in range(15)})
        for limit in (0, 1, 2, 3, 10, 17, 34, 100):
            r = self.run_json("--budget", str(limit), task="login")
            total = sum(f["tokens"] for f in r["selected"])
            self.assertLessEqual(total, limit)
            self.assertEqual(r["remaining"], limit - total)
            self.assertEqual(r, self.run_json("--budget", str(limit), task="login"))

    def test_unicode_and_local_edit(self):
        self.files({"café.py": "abc"})
        (self.root / "café.py").write_bytes("世界".encode())
        self.assertEqual(self.run_json(task="世界")["selected_tokens"], 2)

    def test_output_escapes_names_and_omits_source(self):
        self.files({"login.py": "private_value = 123"})
        with contextlib.redirect_stdout(io.StringIO()) as out:
            main(
                [
                    "select",
                    "login",
                    "--root",
                    str(self.root),
                    "--window",
                    "100",
                    "--price",
                    "1",
                ]
            )
            main([str(self.root)])
        self.assertIn("login.py", out.getvalue())
        self.assertNotIn("private_value", out.getvalue())

    def error(self, args):
        with (
            contextlib.redirect_stderr(io.StringIO()),
            self.assertRaises(SystemExit) as ex,
        ):
            main(args)
        self.assertEqual(ex.exception.code, 2)

    def test_invalid_options(self):
        for opt in (
            ["--price", "nan"],
            ["--price", "-1"],
            ["--price", "inf"],
            ["--window", "0"],
            ["--top", "0"],
            ["--budget", "-1"],
            ["select", "!!"],
        ):
            self.error(opt)

    def test_missing_optional_package(self):
        with patch.dict("sys.modules", {"tokenizers": None}):
            self.error(["--tokenizer", "missing"])

    def test_local_tokenizer(self):
        try:
            from tokenizers import Tokenizer, models, pre_tokenizers
        except ImportError:
            self.skipTest("Install tokenizers to exercise optional model counting")
        tok = Tokenizer(models.WordLevel({"[UNK]": 0, "login": 1}, unk_token="[UNK]"))
        tok.pre_tokenizer = pre_tokenizers.Whitespace()
        if hasattr(tok, "compile"):
            from tokenizers import Padding, Truncation

            tok.truncation = Truncation(max_length=1)
            tok.padding = Padding(length=8)
        else:
            tok.enable_truncation(max_length=1)
            tok.enable_padding(length=8)
        self.files({"test.py": "login login login"})
        filename = str(self.root / "tokenizer.json")
        tok.save(filename)
        r = self.run_json("--tokenizer", filename, "--budget", "3", task="login")
        self.assertEqual(r["estimated_tokens"], 3)
        self.assertEqual(r["selected_tokens"], 3)
        self.assertEqual(
            self.paths("--tokenizer", filename, "--budget", "2", task="login"), []
        )
        self.error([str(self.root), "--tokenizer", str(self.root / "test.py")])
        (self.root / "test.py").write_bytes(b"\xff")
        self.error([str(self.root), "--tokenizer", filename])
