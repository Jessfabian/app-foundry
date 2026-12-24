import re

import pytest

from foundry.themes import THEMES, render_tokens

REQUIRED = [
    "--color-bg", "--color-surface", "--color-surface-raised", "--color-border", "--color-text",
    "--color-text-muted", "--color-danger", "--color-success", "--color-warning", "--color-focus",
]


def test_themes_have_semantic_colors_only():
    assert set(THEMES) == {"calm", "dark", "warm"}
    for name, tokens in THEMES.items():
        for key in REQUIRED:
            assert key in tokens, (name, key)
        for key, value in tokens.items():
            assert key.startswith("--color-"), (name, key)
            assert re.fullmatch(r"#[0-9a-f]{6}", value), (name, key, value)


def test_render_tokens_contents():
    css = render_tokens("calm", "#3b6cf6")
    assert css.startswith(":root {")
    assert css.rstrip().endswith("}")
    assert "--space-4: 16px" in css
    assert "--color-accent: #3b6cf6;" in css
    assert "--color-accent-hover: color-mix(" in css
    for key, value in THEMES["calm"].items():
        assert f"{key}: {value};" in css
    expected = {
        "--space-0": "0", "--space-1": "4px", "--space-2": "8px", "--space-3": "12px", "--space-4": "16px",
        "--space-5": "24px", "--space-6": "32px", "--space-7": "48px", "--space-8": "64px",
        "--font-size-xs": "12px", "--font-size-sm": "13px", "--font-size-base": "14px", "--font-size-md": "16px",
        "--font-size-lg": "20px", "--font-size-xl": "24px", "--font-size-2xl": "30px",
        "--radius-sm": "4px", "--radius-md": "6px", "--radius-lg": "10px",
        "--z-base": "0", "--z-sticky": "10", "--z-dropdown": "100", "--z-modal": "1000", "--z-toast": "1100",
    }
    for key, value in expected.items():
        assert f"{key}: {value};" in css, key
    for key in ["--shadow-sm", "--shadow-md", "--shadow-lg", "--font-sans"]:
        assert f"{key}: " in css, key


def test_render_tokens_per_theme_differs():
    assert render_tokens("dark", "#3b6cf6") != render_tokens("warm", "#3b6cf6")


@pytest.mark.parametrize(("theme", "accent"), [("neon", "#000000"), ("calm", "blue"), ("calm", "#fff"), ("calm", "#3b6cf6 "), ("calm", "#3b6cf6\n")])
def test_render_tokens_rejects_bad_input(theme, accent):
    with pytest.raises(ValueError):
        render_tokens(theme, accent)
