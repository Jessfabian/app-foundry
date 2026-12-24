"""Shared fixtures for kit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

import foundry
from foundry.scaffold.render import TEMPLATE_DIR, render_tree
from foundry.themes import render_tokens

TOKENS_PLACEHOLDER = "/* __TOKENS__ */"


@pytest.fixture
def rendered_project(tmp_path):
    """Factory: render the template into a fresh tmp folder and return its root."""
    counter = 0

    def _render(blank: bool = False) -> Path:
        nonlocal counter
        if blank:
            raise NotImplementedError("blank projects are produced by `foundry new --blank` (Task 4)")
        counter += 1
        dest = tmp_path / f"project-{counter}" / "demo-app"
        render_tree(
            TEMPLATE_DIR,
            dest,
            {
                "__APP_NAME__": "Demo App",
                "__APP_SLUG__": "demo-app",
                "__TEMPLATE_VERSION__": str(foundry.TEMPLATE_VERSION),
                "__FOUNDRY_VERSION__": foundry.__version__,
            },
        )
        tokens = dest / "app" / "static" / "css" / "tokens.css"
        if tokens.exists():
            text = tokens.read_text(encoding="utf-8")
            if TOKENS_PLACEHOLDER not in text:
                raise AssertionError(f"{tokens} exists but lacks {TOKENS_PLACEHOLDER}")
            tokens.write_text(text.replace(TOKENS_PLACEHOLDER, render_tokens("calm", "#3b6cf6")), encoding="utf-8")
        return dest

    return _render
