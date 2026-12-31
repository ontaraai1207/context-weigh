"""Loopback-only dashboard. No filesystem paths are accepted from the browser."""

import argparse
import json
import secrets
import subprocess
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from context_weigh import (
    STOP,
    add_dependencies,
    checked_content,
    git_root,
    inventory,
    public,
    render,
    sensitive,
    words,
)

ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}
MAX_PREVIEW = 16 * 1024 * 1024


class Workspace:
    def __init__(self, root, budget):
        self.root = git_root(root).resolve()
        self.scope = Path(root).resolve()
        self.budget = budget
        self.cache = {}
        self.rows = {}
        self.revision = None
        self.lock = threading.Lock()

    def scan(self):
        start = time.perf_counter()
        if git_root(self.scope).resolve() != self.root:
            raise ValueError("Git root changed. Restart the dashboard")
        rows, skipped, ignored = inventory(self.scope, cache=self.cache)
        self.rows = {r["path"]: r for r in rows}
        self.revision = secrets.token_hex(12)
        return {
            "name": self.root.name,
            "revision": self.revision,
            "budget": self.budget,
            "files": [public(r) for r in rows],
            "skipped": skipped,
            "ignored": ignored,
            "cached": sum(bool(r.get("_hit")) for r in rows),
            "ms": round((time.perf_counter() - start) * 1000, 1),
        }

    def recommend(self, request):
        if not self.revision or request.get("revision") != self.revision:
            raise ValueError("Scan changed. Refresh before matching")
        task = request.get("task")
        if not isinstance(task, str) or len(task) > 500 or not words(task):
            raise ValueError("Describe a task in 1 to 500 characters")
        terms = words(task)
        # Rank fresh samples without retaining source or task terms in the scan cache.
        rows, _, _ = inventory(self.scope, query=terms - STOP or terms)
        if git_root(self.scope).resolve() != self.root or len(rows) != len(self.rows):
            raise ValueError("Repository changed. Refresh before matching")
        eligible = []
        for row in rows:
            old = self.rows.get(row["path"])
            if not old or row["_digest"] != old["_digest"]:
                raise ValueError("Repository changed. Refresh before matching")
            if not (old["sensitive"] or old["invalid_utf8"] or old["flags"]):
                eligible.append(row)
        add_dependencies(eligible)
        eligible.sort(key=lambda r: (-r["_score"], r["tokens"], r["path"]))
        seen = set()
        matches = []
        for row in eligible:
            if row["_score"] and row["_digest"] not in seen:
                seen.add(row["_digest"])
                matches.append({"path": row["path"], "reasons": row["_why"]})
        return {"matches": matches}

    def preview(self, request):
        if not self.revision or request.get("revision") != self.revision:
            raise ValueError("Scan changed. Refresh before previewing")
        names = request.get("paths")
        if (
            not isinstance(names, list)
            or not names
            or not all(isinstance(n, str) and n in self.rows for n in names)
            or len(set(names)) != len(names)
        ):
            raise ValueError("Choose distinct files from the current scan")
        # Re-evaluate ignore rules and fingerprints, including newly sensitive files.
        current = {r["path"]: r for r in inventory(self.scope, cache=self.cache)[0]}
        parts = []
        size = 0
        for name in names:
            row = current.get(name)
            if not row or row["_digest"] != self.rows[name]["_digest"]:
                raise ValueError("Selection changed. Refresh before previewing")
            if size + row["bytes"] > MAX_PREVIEW:
                raise ValueError(
                    "Preview limit is 16 MiB. Select fewer files or use the CLI"
                )
            data = checked_content(self.root, row)
            if sensitive(name, data):
                raise ValueError(
                    "Possible sensitive data. Remove the flagged file and retry"
                )
            try:
                part = render(name, "full", data.decode("utf8"))
            except UnicodeDecodeError as exc:
                raise ValueError(
                    "Preview requires UTF-8 text. Remove non-UTF-8 files"
                ) from exc
            size += len(part.encode())
            if size > MAX_PREVIEW:
                raise ValueError(
                    "Preview limit is 16 MiB. Select fewer files or use the CLI"
                )
            parts.append(part)
        return {"markdown": "".join(parts), "tokens": (size + 3) // 4}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def respond(self, code, data, mime="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host or self.path not in ASSETS:
            return self.respond(404, {})
        file, mime = ASSETS[self.path]
        self.respond(200, Path(__file__).with_name(file).read_bytes(), mime)

    def do_POST(self):
        if (
            self.headers.get("Host") != self.server.host
            or self.headers.get("Origin") != "http://" + self.server.host
            or self.headers.get("X-Session") != self.server.token
        ):
            return self.respond(
                403, {"error": "Reopen the local URL printed in your terminal."}
            )
        if self.path not in ("/scan", "/preview", "/recommend"):
            return self.respond(404, {})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4 * 1024 * 1024:
                return self.respond(413, {"error": "Invalid request size"})
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                return self.respond(400, {"error": "Invalid request"})
            ws = self.server.workspace
            with ws.lock:
                if self.path == "/scan":
                    result = ws.scan()
                elif self.path == "/recommend":
                    result = ws.recommend(payload)
                else:
                    result = ws.preview(payload)
        except (ValueError, RecursionError) as exc:
            return self.respond(400, {"error": str(exc)})
        except (OSError, subprocess.CalledProcessError):
            return self.respond(
                409, {"error": "Cannot read the working tree. Check Git and refresh."}
            )
        self.respond(200, result)


def make_server(root, budget=8000, port=0):
    workspace = Workspace(root, budget)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.host = "127.0.0.1:" + str(server.server_port)
    server.token = secrets.token_urlsafe(32)
    server.workspace = workspace
    return server


def launch(argv):
    parser = argparse.ArgumentParser(prog="context-weigh dashboard")
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--budget", type=int, default=8000)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535 or not 1 <= args.budget <= 10**9:
        parser.error("Use a valid port and a budget between 1 and 1,000,000,000")
    try:
        with make_server(args.root, args.budget, args.port) as server:
            url = f"http://{server.host}/#{server.token}"
            print(f"Private dashboard: {url}\nPress Ctrl+C to stop.", flush=True)
            if not args.no_open:
                webbrowser.open(url)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except (OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    return 0
