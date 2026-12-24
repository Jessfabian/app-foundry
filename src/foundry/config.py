"""Locate and load a project's foundry.toml."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

CONFIG_FILE = "foundry.toml"
DEFAULT_VIEWPORTS = ["1024x700", "1440x900", "1920x1080"]
DEFAULT_SCENARIOS = ["empty", "one", "many", "messy"]
DEFAULT_ENGINES = ["chromium"]


@dataclass
class StateConfig:
    page: str
    name: str
    steps: list[dict[str, str]]


@dataclass
class FoundryConfig:
    root: Path
    app_name: str
    template_version: int
    port: int = 0
    pages: list[str] = field(default_factory=list)
    viewports: list[tuple[int, int]] = field(default_factory=lambda: [_parse_viewport(v) for v in DEFAULT_VIEWPORTS])
    scenarios: list[str] = field(default_factory=lambda: list(DEFAULT_SCENARIOS))
    engines: list[str] = field(default_factory=lambda: list(DEFAULT_ENGINES))
    alignment_tolerance_px: int = 6
    min_hit_target_px: int = 24
    min_contrast: float = 4.5
    filter_required_rows: int = 25
    states: list[StateConfig] = field(default_factory=list)
    review_fail_on: str = "never"
    review_max_total_tokens: int = 200_000


def _parse_viewport(text: str) -> tuple[int, int]:
    try:
        width, height = text.lower().split("x")
        return int(width), int(height)
    except ValueError:
        raise ValueError(f"invalid viewport {text!r}, expected 'WxH' like '1440x900'") from None


def find_project_root(start: Path) -> Path | None:
    """Return the nearest directory at or above `start` containing foundry.toml."""
    start = start.resolve()
    for directory in (start, *start.parents):
        if (directory / CONFIG_FILE).is_file():
            return directory
    return None


def load_config(root: Path) -> FoundryConfig:
    with (root / CONFIG_FILE).open("rb") as handle:  # tomllib accepts CRLF
        data = tomllib.load(handle)
    foundry = data.get("foundry", {})
    check = data.get("check", {})
    review = data.get("review", {})
    defaults = FoundryConfig(root=root, app_name="", template_version=0)
    return FoundryConfig(
        root=root,
        app_name=foundry["app_name"],
        template_version=foundry["template_version"],
        port=foundry.get("port", defaults.port),
        pages=list(foundry.get("pages", defaults.pages)),
        viewports=[_parse_viewport(v) for v in check["viewports"]] if "viewports" in check else defaults.viewports,
        scenarios=list(check.get("scenarios", defaults.scenarios)),
        engines=list(check.get("engines", defaults.engines)),
        alignment_tolerance_px=check.get("alignment_tolerance_px", defaults.alignment_tolerance_px),
        min_hit_target_px=check.get("min_hit_target_px", defaults.min_hit_target_px),
        min_contrast=float(check.get("min_contrast", defaults.min_contrast)),
        filter_required_rows=check.get("filter_required_rows", defaults.filter_required_rows),
        states=[
            StateConfig(page=s["page"], name=s["name"], steps=[dict(step) for step in s.get("steps", [])])
            for s in data.get("states", [])
        ],
        review_fail_on=review.get("fail_on", defaults.review_fail_on),
        review_max_total_tokens=review.get("max_total_tokens", defaults.review_max_total_tokens),
    )
