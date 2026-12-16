"""`harness apply <repo>`: write the pack's managed files into a repository."""

import argparse
import sys
from pathlib import Path

from agentic_harness import wiring
from agentic_harness.cli.common import add_pack_option

SUMMARY = "Apply the pack to a repository: context files, .gitignore entries, lock file."


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("repo", type=Path, help="repository to apply the pack to")
    parser.add_argument("--dry-run", action="store_true", help="show the diff, write nothing")
    add_pack_option(parser)


def run(args: argparse.Namespace) -> int:
    root = wiring.pack_root(args.pack)
    service = wiring.apply_service(root)
    result = service.apply(wiring.repo_workspace(args.repo), dry_run=args.dry_run)

    print(f"apply {service.pack.info.label} -> {args.repo}")
    if result.dry_run:
        for diff in result.diffs.values():
            print(diff, end="" if diff.endswith("\n") else "\n")
    verb = "would write" if result.dry_run else "wrote"
    for path in result.written:
        print(f"  {verb:<11} {path}")
    for path in result.unchanged:
        print(f"  {'unchanged':<11} {path}")
    for warning in result.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if result.dry_run:
        print("dry run: nothing written")
    return 0
