"""Cross-cutting ports: time and ids come through these, so tests stay deterministic."""

from datetime import datetime
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime:
        """Current time, timezone-aware (UTC)."""
        ...


class IdGenerator(Protocol):
    def new_id(self) -> str:
        """A new unique id."""
        ...


class Workspace(Protocol):
    """Files of one repository, addressed by repo-relative POSIX paths.

    Implementations must refuse paths that leave the repository root.
    """

    def read_text(self, path: str) -> str | None:
        """File content, or None if the file does not exist."""
        ...

    def write_text(self, path: str, content: str) -> None:
        """Create or replace a file, creating parent directories."""
        ...

