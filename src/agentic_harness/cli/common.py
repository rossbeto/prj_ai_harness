
import argparse
from pathlib import Path


def add_pack_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--pack", type=Path, default=None, help="pack directory (default: $HARNESS_PACK or ./pack)"
    )
