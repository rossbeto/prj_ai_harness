"""`harness pack validate`: check the pack before releasing it."""

import argparse

from agentic_harness import wiring
from agentic_harness.cli.common import add_pack_option

SUMMARY = "Work with the pack (guidelines, policy, skills)."


def configure(parser: argparse.ArgumentParser) -> None:
    sub = parser.add_subparsers(dest="action", required=True)
    validate = sub.add_parser("validate", help="validate the pack and print a summary")
    add_pack_option(validate)


def run(args: argparse.Namespace) -> int:
    pack = wiring.load_pack(wiring.pack_root(args.pack))  # raises PackError listing problems
    rules = pack.rules
    checks = sum(1 for r in rules if r.check is not None)
    print(
        f"{pack.info.label}: {len(rules)} rules in {len(pack.categories)} categories, "
        f"{checks} with machine checks, {len(pack.libraries)} approved libraries, 0 errors"
    )
    return 0
