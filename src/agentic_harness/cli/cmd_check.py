"""`harness check <repo>`: fail if managed files drifted from the pack."""

import argparse
from pathlib import Path

from agentic_harness import wiring
from agentic_harness.cli.common import add_pack_option
from agentic_harness.core.errors import EXIT_CHECK_FAILED, EXIT_OK

SUMMARY = "Check a repository for drift from the pack (hand edits, missing files, old pack)."


def configure(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("repo", type=Path, help="repository to check")
    add_pack_option(parser)


def run(args: argparse.Namespace) -> int:
    service = wiring.drift_service(wiring.pack_root(args.pack))
    report = service.check(wiring.repo_workspace(args.repo))

    if not report.has_drift:
        print(f"OK: {args.repo} matches {report.current_label}")
        return EXIT_OK

    print(f"DRIFT in {args.repo}")
    if report.pack_outdated:
        print(f"  pack outdated: applied {report.locked_label}, current {report.current_label}")
    for path in report.missing:
        print(f"  missing    {path} (managed block or lock entry not found)")
    for path in report.modified:
        print(f"  modified   {path} (managed block edited by hand)")
    for diff in report.diffs.values():
        print(diff, end="" if diff.endswith("\n") else "\n")
    print("fix: run `harness apply` (hand edits inside managed blocks are overwritten)")
    return EXIT_CHECK_FAILED
