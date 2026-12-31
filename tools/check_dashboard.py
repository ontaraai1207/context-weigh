"""Run after installing the checkout, Playwright and Chromium."""

import os
import subprocess
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

from cw_dashboard import make_server

with tempfile.TemporaryDirectory() as root, sync_playwright() as p:
    path = Path(root)
    subprocess.run(["git", "init", "-q", root], check=True)
    for i in range(48):
        (path / f"test{i}.py").write_text(f'print("{i}")\n')
    (path / "huge.js").write_text("x" * 10000)
    (path / "testcopy.py").write_bytes((path / "test0.py").read_bytes())
    (path / ".env.local").write_text("protected")
    (path / "example.html").write_text("<img src=x>")
    subprocess.run(["git", "-C", root, "add", "-f", "."], check=True)
    server = make_server(root, 1000)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    b = p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    page = b.new_page(viewport={"width": 1360, "height": 920})
    page.set_default_timeout(10000)
    errors = []
    page.on("pageerror", lambda e: errors.append(e))
    page.goto("http://" + server.host + "/#" + server.token)
    page.wait_for_selector("#map button")
    before = page.inner_text("#selected")
    page.fill("#task", "nonexistentword")
    page.press("#task", "Enter")
    page.get_by_text("No eligible matches", exact=False).wait_for()
    assert page.is_hidden("#apply")
    page.fill("#task", "huge")
    page.click("#match")
    page.get_by_text("No matches fit", exact=False).wait_for()
    # 10,000 bytes plus the Markdown heading and fences make 10,031 bytes.
    reasons = page.text_content("#reasons")
    assert "2,508 Markdown tokens on its own" in reasons, reasons
    assert "1,508 tokens over budget" in reasons, reasons
    page.fill("#limit", "2507")
    page.click("#match")
    page.get_by_text("1 token over budget", exact=False).wait_for()
    assert page.is_hidden("#apply")
    page.fill("#limit", "2508")
    page.click("#match")
    page.wait_for_selector("#apply")
    assert "Fits" in page.text_content("#reasons")
    page.fill("#limit", "1000")
    page.fill("#task", "example")
    page.click("#match")
    page.wait_for_selector("#apply")
    assert page.inner_text("#selected") == before
    page.fill("#limit", "999")
    assert page.is_hidden("#apply")
    page.click("#match")
    page.click("#apply")
    assert page.inner_text("#picked") == "1 selected"
    page.click("#preview")
    page.wait_for_selector("#dialog[open]")
    assert "example.html" in page.inner_text("#source")
    page.keyboard.press("Escape")
    page.click("#undo")
    assert page.inner_text("#selected") == before
    page.click("#preview")
    page.wait_for_selector("#dialog[open]")
    assert page.is_disabled("#download")
    page.keyboard.press("Escape")
    page.wait_for_selector("#preview:focus")
    page.click("#cleanup")
    assert page.is_disabled("#cleanup")
    page.click("#folders")
    assert page.locator("#map button").count() == 1
    page.click("#files")
    page.click("#map button:first-child")
    assert page.get_attribute("#map button:first-child", "aria-pressed") == "false"
    page.click("#next")
    assert "41" in page.inner_text("#range")
    page.click("#prev")
    page.select_option("#filter", "private")
    assert page.locator("tbody input").is_disabled()
    page.select_option("#filter", "")
    page.fill("#search", "huge")
    assert page.locator("tbody input").count() == 1
    page.fill("#search", "")
    page.click("#all")
    page.click("#fit")
    page.click("#preview")
    page.wait_for_selector("#dialog[open]")
    assert not page.is_disabled("#download")
    source = page.text_content("#source")
    assert "protected" not in source and "print" in source
    assert not page.locator("pre img").count()
    with page.expect_download() as d:
        page.click("#download")
    assert d.value.path().read_bytes() == source.encode()
    page.click("#close")
    page.wait_for_selector("#preview:focus")
    page.select_option("#filter", "selected")
    page.locator("tbody input").first.press("Space")
    page.wait_for_selector("tbody input:focus")
    name = page.locator("tbody input:focus").get_attribute("aria-label")
    page.fill("#search", name)
    page.locator("tbody input").first.press("Space")
    page.wait_for_selector("#filter:focus")
    page.click("#refresh")
    page.get_by_text("52 cached", exact=False).first.wait_for()
    page.set_viewport_size({"width": 360, "height": 780})
    page.click("#theme")
    assert page.evaluate("document.documentElement.classList.contains('dark')")
    assert page.evaluate("document.body.scrollWidth") == 360
    # Follow the guide from Search using only the keyboard.
    page.set_viewport_size({"width": 1360, "height": 920})
    page.reload()
    page.wait_for_selector("tbody input")
    page.focus("#search")
    page.keyboard.type("test")
    for key in ["Tab", "ArrowDown", "Enter"]:
        page.keyboard.press(key)
    assert page.input_value("#filter") == "selected"
    for _ in range(6):
        page.keyboard.press("Tab")
        if page.locator("tbody input:focus").count():
            break
    removed = page.locator("tbody input:focus").get_attribute("aria-label")
    page.keyboard.press("Space")
    assert page.locator("tbody input:focus").get_attribute("aria-label") != removed
    for _ in range(100):
        page.keyboard.press("Shift+Tab")
        if page.locator("#preview:focus").count():
            break
    assert page.locator("#preview:focus").count()
    page.keyboard.press("Enter")
    page.wait_for_selector("#close:focus")
    assert removed not in page.text_content("#source")
    page.keyboard.press("Escape")
    page.wait_for_selector("#preview:focus")
    assert not errors, errors
    b.close()
    server.shutdown()
    server.server_close()
    print("Browser interaction and download passed")
