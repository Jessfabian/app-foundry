"""Theme palettes and `tokens.css` rendering (the only place raw design values live)."""

from __future__ import annotations

import re

THEMES: dict[str, dict[str, str]] = {
    "calm": {
        "--color-bg": "#f6f7f9",
        "--color-surface": "#ffffff",
        "--color-surface-raised": "#ffffff",
        "--color-border": "#d9dde3",
        "--color-text": "#1f2933",
        "--color-text-muted": "#5f6b7a",
        "--color-danger": "#c62828",
        "--color-success": "#2e7d32",
        "--color-warning": "#8a5a00",
        "--color-focus": "#2563eb",
    },
    "dark": {
        "--color-bg": "#14161a",
        "--color-surface": "#1c1f24",
        "--color-surface-raised": "#252930",
        "--color-border": "#363b44",
        "--color-text": "#e6e8eb",
        "--color-text-muted": "#a0a7b1",
        "--color-danger": "#f87171",
        "--color-success": "#4ade80",
        "--color-warning": "#fbbf24",
        "--color-focus": "#93c5fd",
    },
    "warm": {
        "--color-bg": "#faf6f0",
        "--color-surface": "#fffdf9",
        "--color-surface-raised": "#ffffff",
        "--color-border": "#e3d9cb",
        "--color-text": "#2b2520",
        "--color-text-muted": "#6b5f53",
        "--color-danger": "#b3261e",
        "--color-success": "#2f7a3b",
        "--color-warning": "#8a5300",
        "--color-focus": "#c2410c",
    },
}

ACCENT_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

SPACING = ["0", "4px", "8px", "12px", "16px", "24px", "32px", "48px", "64px"]
FONT_SIZES = {"xs": "12px", "sm": "13px", "base": "14px", "md": "16px", "lg": "20px", "xl": "24px", "2xl": "30px"}
RADII = {"sm": "4px", "md": "6px", "lg": "10px"}
SHADOWS = {
    "sm": "0 1px 2px rgb(0 0 0 / 0.08)",
    "md": "0 2px 8px rgb(0 0 0 / 0.12)",
    "lg": "0 8px 24px rgb(0 0 0 / 0.18)",
}
Z_INDEX = {"base": "0", "sticky": "10", "dropdown": "100", "modal": "1000", "toast": "1100"}
FONT_SANS = 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'


def render_tokens(theme: str, accent: str) -> str:
    """Full text of `static/css/tokens.css` for a theme and accent color."""
    if theme not in THEMES:
        raise ValueError(f"Unknown theme {theme!r}; choose one of: {', '.join(THEMES)}")
    if not ACCENT_RE.fullmatch(accent):
        raise ValueError(f"Accent must be a hex color like #3b6cf6: {accent!r}")

    lines = [":root {", "  /* Colors */"]
    lines += [f"  {key}: {value};" for key, value in THEMES[theme].items()]
    lines.append(f"  --color-accent: {accent};")
    lines.append("  --color-accent-hover: color-mix(in srgb, var(--color-accent) 85%, black);")
    lines.append("")
    lines.append("  /* Spacing */")
    lines += [f"  --space-{i}: {value};" for i, value in enumerate(SPACING)]
    lines.append("")
    lines.append("  /* Typography */")
    lines.append(f"  --font-sans: {FONT_SANS};")
    lines += [f"  --font-size-{name}: {value};" for name, value in FONT_SIZES.items()]
    lines.append("")
    lines.append("  /* Radii */")
    lines += [f"  --radius-{name}: {value};" for name, value in RADII.items()]
    lines.append("")
    lines.append("  /* Shadows */")
    lines += [f"  --shadow-{name}: {value};" for name, value in SHADOWS.items()]
    lines.append("")
    lines.append("  /* Layers */")
    lines += [f"  --z-{name}: {value};" for name, value in Z_INDEX.items()]
    lines.append("}")
    return "\n".join(lines) + "\n"
