"""Findings produced by check stages, and the report writer."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

Severity = Literal["error", "warning", "idea"]
SEVERITIES: tuple[Severity, ...] = ("error", "warning", "idea")
_LOCATION_FIELDS = ("file", "page", "selector", "scenario", "viewport", "state", "screenshot")


@dataclass
class Finding:
    stage: str
    severity: Severity
    rule: str
    message: str
    fix: str
    file: str | None = None
    page: str | None = None
    selector: str | None = None
    scenario: str | None = None
    viewport: str | None = None
    state: str | None = None
    screenshot: str | None = None


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def _sorted(findings: list[Finding]) -> list[Finding]:
    return sorted(findings, key=lambda f: SEVERITIES.index(f.severity))


def write_report(findings: list[Finding], out_dir: Path, skipped: list[str]) -> tuple[Path, Path]:
    """Write report.md and report.json into out_dir; return their paths."""
    out_dir.mkdir(parents=True, exist_ok=True)
    counts = {severity: sum(f.severity == severity for f in findings) for severity in SEVERITIES}

    lines = [
        "# Foundry report",
        "",
        f"{_plural(counts['error'], 'error')}, {_plural(counts['warning'], 'warning')}, "
        f"{_plural(counts['idea'], 'idea')}",
        "",
    ]
    lines += [f"Skipped: {reason}" for reason in skipped]
    if skipped:
        lines.append("")
    stages = sorted({f.stage for f in findings}, key=lambda stage: (
        min(SEVERITIES.index(f.severity) for f in findings if f.stage == stage), stage))
    for stage in stages:
        lines += [f"## {stage}", ""]
        for f in _sorted([f for f in findings if f.stage == stage]):
            lines.append(f"- **{f.severity}** `{f.rule}`: {f.message}")
            location = ", ".join(f"{name}: {getattr(f, name)}" for name in _LOCATION_FIELDS if getattr(f, name))
            if location:
                lines.append(f"  - where: {location}")
            lines.append(f"  - fix: {f.fix}")
        lines.append("")

    md_path = out_dir / "report.md"
    json_path = out_dir / "report.json"
    md_path.write_text("\n".join(lines), encoding="utf-8")
    payload = {"counts": counts, "skipped": skipped, "findings": [asdict(f) for f in _sorted(findings)]}
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return md_path, json_path
