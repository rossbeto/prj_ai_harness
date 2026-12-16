"""Ports of the contextgen context."""

from collections.abc import Mapping
from typing import Any, Protocol

from agentic_harness.contextgen.domain import Artifact
from agentic_harness.guidelines.domain import GuidelinePack


class TemplateRenderer(Protocol):
    def render(self, template: str, context: Mapping[str, Any]) -> str:
        """Render a named template. Unknown variables are errors, output is deterministic."""
        ...


class ArtifactProducer(Protocol):
    """Produces the managed parts of some files. Each phase adds producers (settings, skills, …)."""

    def produce(self, pack: GuidelinePack) -> list[Artifact]: ...
