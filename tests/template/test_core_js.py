"""Core JS behaviors (collapse, resize, filter, sort, modal, toast, demo) in a real browser."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import textwrap
import time
import urllib.request
from contextlib import contextmanager

import pytest

pytestmark = pytest.mark.browser
playwright_api = pytest.importorskip("playwright.sync_api")

HARNESS = """\
{% extends "base.html" %}
{% from "components/page-header.html" import page_header %}
{% from "components/button.html" import button %}
{% from "components/panel.html" import panel %}
{% from "components/split-pane.html" import split_pane %}
{% from "components/data-table.html" import data_table %}
{% from "components/modal.html" import modal %}
{% from "components/confirm.html" import confirm %}
{% from "components/field.html" import field %}
{% from "components/card.html" import card %}
{% from "components/badge.html" import badge %}
{% block content %}
{% call page_header("Harness", subtitle="Every component on one page") %}
  {{ button("New item", "primary", icon="plus", action="new-item", data_modal_open="new-item") }}
{% endcall %}
{% call panel("Filters", "filters") %}
  {{ field("q", "Search", help="Matches the title") }}
{% endcall %}
{% set list_pane %}
  {{ data_table("items", [{"key": "title", "label": "Title"}, {"key": "size", "label": "Size", "type": "number", "align": "end"}], rows) }}
{% endset %}
{% set detail_pane %}
  {% set detail_actions %}{{ button("Delete", "danger", size="sm", action="delete") }}{% endset %}
  {% call panel("Details", "details", collapsible=False, actions=detail_actions) %}
    {% call card("Status") %}{{ badge("Open", tone="accent") }}{% endcall %}
  {% endcall %}
{% endset %}
<div class="l-fill">{{ split_pane("split", start=list_pane, end=detail_pane) }}</div>
{% call modal("new-item", "New item") %}
  <form class="l-stack">
    {{ field("title", "Title", required=True) }}
    <div class="c-modal__footer">{{ button("Cancel", data_modal_close=True) }}{{ button("Create", "primary", type="submit") }}</div>
  </form>
{% endcall %}
{{ confirm("delete-item", "Delete this item?") }}
{% endblock %}
"""

SERVER = textwrap.dedent(
    """
    import sys
    from flask import render_template
    from app import create_app

    app = create_app()
    rows = [{"id": i, "title": f"Item {i:02d}", "size": None if i % 10 == 0 else (i * 7) % 40} for i in range(1, 31)]

    @app.get("/harness")
    def harness():
        return render_template("pages/harness.html", rows=rows)

    app.run(port=int(sys.argv[1]), use_reloader=False)
    """
)


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def _serve(project, static_demo=False):
    (project / "app" / "templates" / "pages" / "harness.html").write_text(HARNESS, encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("FOUNDRY_")}
    env.update({"FOUNDRY_CHECK": "1", "FOUNDRY_SCENARIO": "one"})
    if static_demo:
        env["FOUNDRY_STATIC_EXPORT"] = "1"
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, "-c", SERVER, str(port)], cwd=project, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
    )
    url = f"http://127.0.0.1:{port}/harness"
    try:
        deadline = time.monotonic() + 20
        while True:
            try:
                urllib.request.urlopen(url, timeout=1).read()
                break
            except OSError:
                if proc.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError(proc.stderr.read().decode() if proc.stderr else "server failed")
                time.sleep(0.1)
        yield url
    finally:
        proc.terminate()
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            proc.kill()
        if proc.stderr:
            proc.stderr.close()


@pytest.fixture
def browser():
    with playwright_api.sync_playwright() as p:
        instance = p.chromium.launch()
        yield instance
        instance.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = context.new_page()
    errors: list[str] = []
    pg.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    pg.on("pageerror", lambda exc: errors.append(str(exc)))
    pg.errors = errors
    yield pg
    context.close()


def test_behaviors(rendered_project, page, tmp_path):
    with _serve(rendered_project()) as url:
        page.goto(url)
        page.wait_for_load_state("networkidle")
        page.screenshot(path=str(tmp_path / "harness.png"), full_page=True)

        # Collapse persists across reloads under foundry:<slug>:collapse:<id>
        toggle = page.locator('#filters [data-action="toggle"]')
        toggle.click()
        assert toggle.get_attribute("aria-expanded") == "false"
        assert page.locator("#filters-body").is_hidden()
        assert page.evaluate("localStorage.getItem('foundry:demo-app:collapse:filters')") == "true"

        # Resize by dragging the divider, then confirm it sticks after reload
        start = page.locator("#split-start")
        before = start.bounding_box()["width"]
        handle = page.locator("#split [data-resize-handle]").bounding_box()
        x, y = handle["x"] + handle["width"] / 2, handle["y"] + handle["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + 150, y, steps=5)
        page.mouse.up()
        after = start.bounding_box()["width"]
        assert after > before + 100

        page.reload()
        page.wait_for_load_state("networkidle")
        assert page.locator("#filters-body").is_hidden()
        assert abs(page.locator("#split-start").bounding_box()["width"] - after) < 4

        # Filter
        rows = page.locator("#items tbody tr:visible")
        assert rows.count() == 30
        page.fill("#items [data-filter-input]", "item 0")
        page.wait_for_function("document.querySelectorAll('#items tbody tr:not([hidden])').length === 9")
        assert page.inner_text("#items [data-filter-count]") == "9 of 30"
        page.fill("#items [data-filter-input]", "zzz")
        page.wait_for_selector("#items [data-filter-empty]:not([hidden])")
        page.click('#items [data-action="clear-filter"]')
        page.wait_for_function("document.querySelectorAll('#items tbody tr:not([hidden])').length === 30")

        # Sort (numbers numerically, empty values last), persisted
        page.click('#items th[data-key="size"] [data-action="sort"]')
        assert page.get_attribute('#items th[data-key="size"]', "aria-sort") == "ascending"
        sizes = page.eval_on_selector_all("#items tbody td[data-key=size]", "cells => cells.map(c => c.dataset.value)")
        numeric = [int(s) for s in sizes if s]
        assert numeric == sorted(numeric) and sizes[-1] == ""
        page.click('#items th[data-key="size"] [data-action="sort"]')
        assert page.get_attribute('#items th[data-key="size"]', "aria-sort") == "descending"

        # Modal opens from [data-modal-open], Escape closes it
        page.click('[data-action="new-item"]')
        assert page.evaluate("document.getElementById('new-item').open")
        page.keyboard.press("Escape")
        assert not page.evaluate("document.getElementById('new-item').open")

        # Confirm resolves true only via the confirm button
        # Store the promise without returning it (evaluate would wait for the dialog to close).
        page.evaluate("() => { window.answer = import('/static/js/app.js').then(m => m.confirmDialog('delete-item')); }")
        page.wait_for_function("document.getElementById('delete-item').open")
        page.click('#delete-item [data-action="confirm"]')
        assert page.evaluate("window.answer") is True

        # Toast appears
        page.evaluate("() => { import('/static/js/app.js').then(m => m.toast('Saved')); }")
        page.wait_for_selector(".c-toast__item:has-text('Saved')")

        assert page.errors == []


def test_static_demo_intercepts_writes(rendered_project, page):
    with _serve(rendered_project(), static_demo=True) as url:
        page.goto(url)
        page.wait_for_load_state("networkidle")
        assert page.locator(".l-demo-banner").is_visible()
        result = page.evaluate(
            "fetch('/api/tasks', {method: 'POST', body: '{}'}).then(r => r.json())"
        )
        assert result == {"demo": True}
        page.wait_for_selector(".c-toast__item:has-text(\"Demo — changes aren't saved\")")
        assert page.errors == []
