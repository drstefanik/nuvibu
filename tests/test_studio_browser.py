"""Exercise the actual JavaScript in the installed Chrome, on a local mock studio."""
from contextlib import contextmanager
import shutil
import socket
import threading
import time

import pytest
import uvicorn

import app.main as main
from tests.test_auth import configured_client


@contextmanager
def local_server():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(main.app, loop="asyncio", lifespan="off", log_level="error"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(250):
                if server.started:
                    break
                time.sleep(0.02)
            assert server.started
            yield f"http://127.0.0.1:{port}"
        finally:
            server.should_exit = True
            thread.join(5)


def test_guided_studio_mobile_and_desktop(tmp_path, monkeypatch):
    playwright = pytest.importorskip("playwright.sync_api")
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        pytest.skip("Install Chrome or Chromium to run the browser test")
    monkeypatch.setattr(main.settings, "provider_mode", "mock")
    monkeypatch.setattr(main.settings, "storage_root", tmp_path / "media")
    main.settings.ensure_directories()
    with configured_client(tmp_path, monkeypatch), local_server() as base, playwright.sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome)
        try:
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
            page.set_default_timeout(10000)
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))

            def check_page():
                page.evaluate("document.fonts.ready")
                assert not errors
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                assert not page.locator(".form-error").count()

            page.goto(base)
            page.fill('[name="username"]', main.settings.admin_username)
            page.fill('[name="password"]', main.settings.admin_password)
            page.click("button[type=submit]")
            page.wait_for_selector("#idea")
            check_page()
            page.tap('[data-starter="nanna-arcobaleno-v1"]')
            assert "Nuvi" in page.input_value("#idea")
            page.tap(".create")
            page.wait_for_selector("#lyrics-text")
            assert "Nuvi" in page.input_value("#lyrics-text")
            assert page.locator(".stage:visible").count() == 1
            check_page()
            page.tap("#lyrics-review .primary")
            page.wait_for_selector(".scene-footer .primary")
            page.locator(".scene summary").first.tap()
            field = page.locator('[name="scene_duration_seconds"]').first
            seconds = field.input_value()
            field.fill(str(int(seconds) + 1))
            assert page.is_disabled(".scene-footer .primary")
            assert "Togli 1 s" in page.inner_text("#total")
            field.fill(seconds)
            assert page.is_enabled(".scene-footer .primary")
            check_page()
            page.tap(".scene-footer .primary")
            page.wait_for_selector("#music-review .primary")
            check_page()
            page.set_viewport_size({"width": 1366, "height": 900})
            page.click(".look-link")
            page.wait_for_selector("#character-reference .references")
            assert page.locator(".references img").count() == 3
            check_page()
            page.click(".backlink")
            page.wait_for_selector(".episode-card")
            page.fill("#search", "inesistente")
            assert page.is_visible("#no-results")
            page.click("#reset")
            assert page.is_visible(".episode-card")
            check_page()
        finally:
            browser.close()
