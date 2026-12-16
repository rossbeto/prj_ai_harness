"""Ports of the guidelines context."""

from typing import Protocol

from agentic_harness.guidelines.domain import GuidelinePack


class PackSource(Protocol):
    def load(self) -> GuidelinePack:
        """Load and validate the pack; raise PackError listing every problem."""
        ...
