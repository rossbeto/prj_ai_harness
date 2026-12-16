"""`harness` entry point.

Sub-commands are registered by module path and imported only when chosen, so `harness hook …`
never pays for importing the SDKs used by `harness eval`.

A command module provides:
    SUMMARY: str
    def configure(parser: argparse.ArgumentParser) -> None
    def run(args: argparse.Namespace) -> int
"""

import argparse
import importlib
import sys
from collections.abc import Mapping, Sequence
from typing import Protocol, cast

from agentic_harness import __version__
from agentic_harness.core.errors import EXIT_OK, EXIT_USAGE, HarnessError

# name -> module path. Each phase adds its commands here.
COMMANDS: dict[str, str] = {
    "apply": "agentic_harness.cli.cmd_apply",
    "check": "agentic_harness.cli.cmd_check",
    "pack": "agentic_harness.cli.cmd_pack",
}


class CommandModule(Protocol):
    SUMMARY: str

    def configure(self, parser: argparse.ArgumentParser) -> None: ...

    def run(self, args: argparse.Namespace) -> int: ...


def _usage(commands: Mapping[str, str]) -> str:
    lines = [
        "usage: harness [--version] <command> [options]",
        "",
        "Agentic development harness: guidelines, guardrails",
        "",
        "commands:",
    ]
    lines += [f"  {name}" for name in sorted(commands)] or ["  (none yet)"]
    lines += ["", "Run `harness <command> --help` for the options of a command."]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None, commands: Mapping[str, str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    registry = COMMANDS if commands is None else commands

    if not args or args[0] in ("-h", "--help"):
        print(_usage(registry))
        return EXIT_OK
    if args[0] == "--version":
        print(f"harness {__version__}")
        return EXIT_OK

    name = args[0]
    if name not in registry:
        print(f"harness: unknown command {name!r}\n\n{_usage(registry)}", file=sys.stderr)
        return EXIT_USAGE

    module = cast(CommandModule, importlib.import_module(registry[name]))
    parser = argparse.ArgumentParser(prog=f"harness {name}", description=module.SUMMARY)
    module.configure(parser)
    try:
        parsed = parser.parse_args(args[1:])
    except SystemExit as exc:  # argparse exits 0 for --help, 2 for usage errors
        return EXIT_OK if exc.code in (0, None) else EXIT_USAGE

    try:
        return module.run(parsed)
    except HarnessError as exc:
        print(f"harness {name}: error: {exc}", file=sys.stderr)
        return exc.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
