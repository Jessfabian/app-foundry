"""Copy a template tree, filling in placeholders in text files."""

from __future__ import annotations

import shutil
from pathlib import Path

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "template"
TEXT_SUFFIXES = frozenset({".py", ".html", ".css", ".js", ".md", ".toml", ".txt", ".json", ".yml", ".mdc"})
TEXT_NAMES = frozenset({".gitignore", ".gitattributes"})
SKIP_DIRS = frozenset({"__pycache__"})


def _is_text(path: Path) -> bool:
    return path.suffix in TEXT_SUFFIXES or path.name in TEXT_NAMES


def render_tree(src: Path, dest: Path, replacements: dict[str, str]) -> None:
    """Copy `src` into `dest`, replacing each placeholder key with its value in text files."""
    dest.mkdir(parents=True, exist_ok=True)
    for path in sorted(src.rglob("*")):
        relative = path.relative_to(src)
        if any(part in SKIP_DIRS for part in relative.parts) or path.suffix == ".pyc":
            continue
        target = dest / relative
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if _is_text(path):
            text = path.read_text(encoding="utf-8")  # universal newlines: CRLF arrives as \n
            for key, value in replacements.items():
                text = text.replace(key, value)
            target.write_text(text, encoding="utf-8", newline="\n")
        else:
            shutil.copyfile(path, target)
