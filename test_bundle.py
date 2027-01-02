import asyncio
import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from context_weigh import bundle, main, outline, tokenizer


class Bundles(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.git("init", "-q")

    def git(self, *args):
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.invalid",
                *args,
            ],
            cwd=self.root,
            check=True,
        )

    def add(self, name, text):
        p = self.root / name
        p.write_bytes(text.encode())
        self.git("add", "-f", "--", name)
        return p

    def plan(self, **kw):
        return bundle("login", self.root, **kw)

    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            code = main([*args, "--root", str(self.root)])
        return code, buf.getvalue()

    def test_preview_export_and_no_overwrite(self):
        self.add("login.py", "print('local source')\n")
        target = self.root / "bundle.md"
        self.assertIn("local source", self.cli("bundle", "login")[1])
        self.assertFalse(target.exists())
        status, data = self.cli("bundle", "login", "--json", "--output", str(target))
        self.assertEqual(status, 0)
        self.assertNotIn("local source", data)
        self.assertEqual(target.read_bytes(), self.plan()["markdown"].encode())
        self.assertEqual(json.loads(data)["tokens"], (target.stat().st_size + 3) // 4)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.cli("bundle", "login", "--output", str(target))

    def test_exact_boundary_unicode_and_fences(self):
        self.add("login.md", "世界\n````\n")
        r = self.plan()
        self.assertIn("\n`````\n", r["markdown"])
        self.assertEqual(self.plan(budget=r["tokens"])["markdown"], r["markdown"])
        self.assertEqual(self.plan(budget=r["tokens"] - 1)["markdown"], "")

    def test_two_pins_require_the_full_bundle_budget(self):
        self.add("login.py", "def login():\n    return True\n")
        self.add("test_login.py", "def test_login():\n    assert login()\n")
        pins = ["login.py", "test_login.py"]
        full = self.plan(pins=pins)

        exact = self.plan(pins=pins, budget=full["tokens"])
        self.assertEqual([item["path"] for item in exact["included"]], pins)
        self.assertEqual(exact["markdown"], full["markdown"])
        self.assertEqual(exact["remaining"], 0)

        with self.assertRaises(ValueError) as rejected:
            self.plan(pins=pins, budget=full["tokens"] - 1)
        self.assertIn("test_login.py", str(rejected.exception))
        self.assertIn("over budget", str(rejected.exception))

    def test_pin_first_and_reject_unavailable(self):
        self.add("login.py", "x = 1")
        self.add("other.py", "x = 2")
        self.assertEqual(
            self.plan(pins=["other.py"])["included"][0]["path"], "other.py"
        )
        for path in ("missing", "../outside", "login.py"):
            with self.assertRaises(ValueError):
                self.plan(pins=[path], budget=0)

    def test_duplicate(self):
        for name in ("login.py", "login2.py"):
            self.add(name, "pass")
        r = self.plan()
        self.assertEqual(len(r["included"]), 1)
        self.assertIn("duplicate", r["excluded"][0]["reason"])
        with self.assertRaises(ValueError):
            self.plan(pins=["login.py", "login2.py"])

    def test_outline(self):
        self.add(
            "login.py",
            "class User:\n    async def login(self, name: str) -> bool:\n        return "
            + repr("x" * 2000),
        )
        r = self.plan(budget=60)
        self.assertEqual(r["included"][0]["mode"], "outline")
        self.assertIn("async def login(self, name: str) -> bool", r["markdown"])
        self.assertNotIn("return", r["markdown"])
        self.assertEqual(outline("x.py", "def broken("), "")
        self.assertEqual(
            outline("x.ts", "export function login(x: string) { return x }"),
            "export function login(x: string)",
        )

    def test_sensitive_and_ignore(self):
        for name, data in [
            (".env.local", "login"),
            ("login.py", 'password = "sample-fake-123"'),
            ("login.key", "abc"),
            ("login.txt", "-----BEGIN PRIVATE KEY-----"),
        ]:
            self.add(name, data)
        self.add("login.js", "console.log(42)")
        (self.root / ".contextweighignore").write_text("*.js\n")
        r = self.plan()
        self.assertEqual(r["markdown"], "")
        self.assertEqual(r["ignored"], 1)
        for name in (".env.local", "login.py", "login.key", "login.txt", "login.js"):
            with self.assertRaises(ValueError):
                self.plan(pins=[name])

    def test_priority(self):
        self.add("login_a.py", "a=1")
        p = self.add("login_z.py", "b=1")
        self.git("commit", "-qm", "base")
        p.write_text("b=2")
        self.assertEqual(self.plan()["included"][0]["path"], p.name)
        self.assertEqual(
            self.plan(prefer_changes=False)["included"][0]["path"], "login_a.py"
        )
        self.git("add", p.name)
        self.assertEqual(self.plan()["included"][0]["path"], p.name)

    def test_committed_priority(self):
        self.add("login_a.py", "a=1")
        self.git("commit", "-qm", "base")
        for i in range(5):
            self.add("login_z.py", f"b={i}")
            self.git("commit", "-qm", "edit")
        self.assertEqual(self.plan()["included"][0]["path"], "login_z.py")

    def test_staged_uses_index(self):
        p = self.add("a b", "x" * 41)
        p.write_text("x")
        self.assertEqual(self.cli("staged", "--budget", "10")[0], 1)
        self.assertEqual(self.cli("staged", "--budget", "11")[0], 0)
        self.git("commit", "-qm", "base")
        self.git("rm", "-qf", p.name)
        self.assertEqual(self.cli("staged", "--budget", "0")[0], 0)

    def test_fails_closed_empty_export(self):
        output = self.root / "out.md"
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.cli("bundle", "login", "--output", str(output))
        self.assertFalse(output.exists())

    @unittest.skipUnless(importlib.util.find_spec("tokenizers"), "optional tokenizer")
    def test_model_counts_markdown(self):
        from tokenizers import Tokenizer, models, pre_tokenizers

        t = Tokenizer(models.WordLevel({"[UNK]": 0}, unk_token="[UNK]"))
        t.pre_tokenizer = pre_tokenizers.Whitespace()
        f = str(self.root / "model.json")
        t.save(f)
        model = tokenizer(f)
        self.add("login.txt", "one two three")
        r = self.plan(model=model)
        self.assertEqual(
            r["tokens"], len(model.encode(r["markdown"], add_special_tokens=False).ids)
        )
        self.assertGreater(r["tokens"], 3)
        self.assertFalse(self.plan(model=model, budget=r["tokens"] - 1)["included"])

    @unittest.skipUnless(importlib.util.find_spec("mcp"), "optional MCP SDK")
    def test_stdio(self):
        self.add("login.py", "print('LOCAL_ONLY')")

        async def check(share):
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client

            params = StdioServerParameters(
                command=sys.executable,
                args=[
                    str(Path(__file__).with_name("context_weigh_mcp.py")),
                    "--root",
                    str(self.root),
                ]
                + (["--allow-source"] if share else []),
                env={"PYTHONPATH": os.environ.get("PYTHONPATH", "")},
            )
            async with stdio_client(params) as (read, write):  # noqa: SIM117
                async with ClientSession(read, write) as client:
                    await client.initialize()
                    tools = await client.list_tools()
                    self.assertEqual(
                        "prepare_context" in [t.name for t in tools.tools], share
                    )
                    result = await client.call_tool(
                        "recommend_files", {"task": "login"}
                    )
                    self.assertFalse(result.isError)
                    self.assertIn("login.py", str(result.content))
                    self.assertNotIn("LOCAL_ONLY", str(result.content))
                    if share:
                        source = await client.call_tool(
                            "prepare_context", {"task": "login"}
                        )
                        self.assertIn("LOCAL_ONLY", str(source.content))

        for share in (False, True):
            asyncio.run(asyncio.wait_for(check(share), timeout=30))
