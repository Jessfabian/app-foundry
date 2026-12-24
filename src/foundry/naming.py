"""Naming rules shared by `foundry new`, `foundry screen` and the structure check."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

KEBAB_FILE_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*(\.[a-z0-9]+)+$")
KEBAB_DIR_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SNAKE_MODULE_RE = re.compile(r"^(__[a-z]+__|_?[a-z][a-z0-9]*(_[a-z0-9]+)*)(\.py)?$")

BANNED_WORDS = frozenset({"copy", "new", "final", "old", "backup"})
BANNED_PATTERN_RE = re.compile(r"^(v|test)\d+$")
_SEGMENT_SPLIT_RE = re.compile(r"[-_. ]+")
# Letters NFKD does not decompose to ASCII.
_TRANSLITERATE = str.maketrans({
    "ß": "ss", "æ": "ae", "Æ": "ae", "ø": "o", "Ø": "o", "ł": "l", "Ł": "l",
    "œ": "oe", "Œ": "oe", "đ": "d", "Đ": "d", "þ": "th", "Þ": "th",
})


def slugify(display_name: str) -> str:
    """Turn a human app name into a kebab-case folder name ("My Cool App" -> "my-cool-app")."""
    ascii_name = (
        unicodedata.normalize("NFKD", display_name.translate(_TRANSLITERATE)).encode("ascii", "ignore").decode("ascii")
    )
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")
    if not slug:
        raise ValueError(f"Cannot make a folder name from {display_name!r}")
    return slug


def is_kebab_file(name: str) -> bool:
    return bool(KEBAB_FILE_RE.fullmatch(name))


def is_kebab_dir(name: str) -> bool:
    return bool(KEBAB_DIR_RE.fullmatch(name))


def is_snake_module(name: str) -> bool:
    """Python module name (with or without `.py`) in snake_case; dunder and `_private` modules allowed."""
    return bool(SNAKE_MODULE_RE.fullmatch(name))


def banned_word(name: str) -> str | None:
    """Return the first banned word that appears as a whole name segment, else None."""
    for segment in _SEGMENT_SPLIT_RE.split(name.lower()):
        if segment in BANNED_WORDS or BANNED_PATTERN_RE.fullmatch(segment):
            return segment
    return None


@dataclass(frozen=True)
class ScreenPaths:
    route: str
    template: str
    css: str
    js: str
    url: str
    endpoint: str


def screen_paths(screen: str) -> ScreenPaths:
    """Paths (forward slashes, relative to project root) for a kebab-case screen name."""
    if not is_kebab_dir(screen):
        raise ValueError(f"Screen name must be kebab-case (e.g. orders-list): {screen!r}")
    module = screen.replace("-", "_")
    return ScreenPaths(
        route=f"app/routes/{module}.py",
        template=f"app/templates/pages/{screen}.html",
        css=f"app/static/css/pages/{screen}.css",
        js=f"app/static/js/pages/{screen}.js",
        url=f"/{screen}",
        endpoint=module,
    )
