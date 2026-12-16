"""Domain of the contextgen context: managed blocks, artifacts, lock file, drift. Pure, stdlib only.

The harness owns only the text between its BEGIN/END markers; everything else in a file
belongs to the team and is preserved byte for byte.
"""

import hashlib
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from agentic_harness.core.errors import HarnessError

MARKER = "agentic-harness"


class NotAppliedError(HarnessError):
    """The repo has no lock file: the harness was never applied to it."""


class BlockStyle(Enum):
    """How markers are written in a given file type."""

    MARKDOWN = ("<!--", " -->")
    HASH = ("#", "")

    def __init__(self, opener: str, closer: str) -> None:
        self.opener = opener
        self.closer = closer

    def begin(self, pack_label: str) -> str:
        return (
            f"{self.opener} BEGIN {MARKER} pack={pack_label}: generated, do not edit; "
            f"run `harness apply`{self.closer}"
        )

    def end(self) -> str:
        return f"{self.opener} END {MARKER}{self.closer}"

    def pattern(self) -> re.Pattern[str]:
        o = re.escape(self.opener)
        return re.compile(
            rf"^{o} BEGIN {MARKER}\b[^\n]*\n(?P<body>.*?)^{o} END {MARKER}\b[^\n]*$",
            re.MULTILINE | re.DOTALL,
        )


def normalise(text: str) -> str:
    """Line endings to \\n, no trailing blank lines: what we hash and compare."""
    return text.replace("\r\n", "\n").rstrip("\n") + "\n"


def content_hash(text: str) -> str:
    return hashlib.sha256(normalise(text).encode("utf-8")).hexdigest()


def render_block(body: str, style: BlockStyle, pack_label: str) -> str:
    return f"{style.begin(pack_label)}\n{normalise(body)}{style.end()}"


def extract_block(text: str, style: BlockStyle) -> str | None:
    """The managed body of a file, or None if the file has no managed block."""
    match = style.pattern().search(text.replace("\r\n", "\n"))
    return match.group("body") if match else None


def insert_block(existing: str | None, block: str, style: BlockStyle) -> str:
    """Put the managed block into a file: replace the old block, or append to team content."""
    if not existing or not existing.strip():
        return block + "\n"
    text = existing.replace("\r\n", "\n")
    pattern = style.pattern()
    if pattern.search(text):
        return pattern.sub(lambda _: block, text, count=1)
    return text.rstrip("\n") + "\n\n" + block + "\n"


@dataclass(frozen=True)
class Artifact:
    """One managed part of one file in the consumer repo."""

    path: str
    body: str
    style: BlockStyle
    always_loaded: bool = False  # counts against the context size budget


@dataclass(frozen=True)
class LockFile:
    pack_name: str
    pack_version: str
    generator: str
    artifacts: dict[str, str] = field(default_factory=dict)  # path -> content_hash(body)

    PATH = ".harness/lock.json"

    def to_dict(self) -> dict[str, Any]:
        return {
            "pack": {"name": self.pack_name, "version": self.pack_version},
            "generator": self.generator,
            "artifacts": dict(sorted(self.artifacts.items())),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LockFile":
        try:
            return cls(
                pack_name=str(data["pack"]["name"]),
                pack_version=str(data["pack"]["version"]),
                generator=str(data.get("generator", "")),
                artifacts={str(k): str(v) for k, v in data["artifacts"].items()},
            )
        except (KeyError, TypeError, AttributeError) as exc:
            raise HarnessError(f"{cls.PATH} is malformed: {exc!r}") from exc


@dataclass(frozen=True)
class ApplyResult:
    written: tuple[str, ...]
    unchanged: tuple[str, ...]
    diffs: dict[str, str]
    warnings: tuple[str, ...]
    dry_run: bool


@dataclass(frozen=True)
class DriftReport:
    locked_label: str
    current_label: str
    modified: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()
    diffs: dict[str, str] = field(default_factory=dict)

    @property
    def pack_outdated(self) -> bool:
        return self.locked_label != self.current_label

    @property
    def has_drift(self) -> bool:
        return bool(self.modified or self.missing or self.pack_outdated)
