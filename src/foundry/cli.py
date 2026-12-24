"""Command-line entry point for `foundry`."""

from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path

from foundry import __version__
from foundry.config import FoundryConfig, find_project_root, load_config

PROJECT_COMMANDS = {"screen", "check", "update", "export"}


class ProjectError(Exception):
    """A usage or setup problem; printed as a message and exits with code 2."""


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="foundry", description="Scaffold and check Foundry apps.")
    parser.add_argument("--version", action="version", version=f"foundry {__version__}")
    sub = parser.add_subparsers(dest="command")

    new = sub.add_parser("new", help="create a new app")
    new.add_argument("name")

    screen = sub.add_parser("screen", help="add a screen to the app")
    screen.add_argument("name", nargs="?")

    check = sub.add_parser("check", help="check the app")
    check.add_argument("--fast", action="store_true", help="static checks only, no browser")
    check.add_argument("--review", action="store_true", help="include AI design review")
    check.add_argument("--engine", action="append", help="browser engine (repeatable)")

    update = sub.add_parser("update", help="update template files")
    update.add_argument("--yes", action="store_true", help="apply without prompting")

    export = sub.add_parser("export", help="export a static demo")
    export.add_argument("--out", type=Path)
    export.add_argument("--base-path")
    export.add_argument("--scenario")
    return parser


def _project_config() -> FoundryConfig:
    root = find_project_root(Path.cwd())
    if root is None:
        raise ProjectError("Not a Foundry project (no foundry.toml found)")
    try:
        return load_config(root)
    except tomllib.TOMLDecodeError as error:
        raise ProjectError(f"foundry.toml: invalid TOML: {error}") from None
    except KeyError as error:
        raise ProjectError(f"foundry.toml: missing {error}") from None
    except (ValueError, TypeError, AttributeError) as error:
        raise ProjectError(f"foundry.toml: {error}") from None


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_usage(sys.stderr)
        return 2
    try:
        if args.command in PROJECT_COMMANDS:
            _project_config()
        raise ProjectError(f"foundry {args.command}: not implemented yet")
    except ProjectError as error:
        print(str(error), file=sys.stderr)
        return 2
