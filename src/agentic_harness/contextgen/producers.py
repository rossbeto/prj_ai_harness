"""Artifact producers: agent context files and the .gitignore block."""

from collections.abc import Mapping
from typing import Any

from agentic_harness.contextgen.domain import Artifact, BlockStyle
from agentic_harness.contextgen.ports import TemplateRenderer
from agentic_harness.guidelines.domain import GuidelinePack

# target id -> (template, path in the consumer repo)
TARGETS: Mapping[str, tuple[str, str]] = {
    "agents-md": ("agents.md.j2", "AGENTS.md"),
    "claude-md": ("claude.md.j2", "CLAUDE.md"),
    "copilot-instructions": ("copilot-instructions.md.j2", ".github/copilot-instructions.md"),
}

# Runtime state the harness writes into a consumer repo; never committed.
GITIGNORED = (".harness/events.jsonl", ".harness/memory.json", ".harness/audit/")


def template_context(pack: GuidelinePack) -> dict[str, Any]:
    """Plain data for the templates. Order is fixed by the pack, so output is deterministic."""
    return {
        "pack": pack.info,
        "categories": [
            {"id": c.id, "title": c.title, "must": c.must, "should": c.should}
            for c in pack.categories
        ],
    }


class ContextFilesProducer:
    def __init__(self, renderer: TemplateRenderer) -> None:
        self.renderer = renderer

    def produce(self, pack: GuidelinePack) -> list[Artifact]:
        context = template_context(pack)
        artifacts = []
        for target in pack.info.targets:
            template, path = TARGETS[target]
            body = self.renderer.render(template, context)
            artifacts.append(Artifact(path, body, BlockStyle.MARKDOWN, always_loaded=True))
        return artifacts


class GitignoreProducer:
    def produce(self, pack: GuidelinePack) -> list[Artifact]:
        return [Artifact(".gitignore", "\n".join(GITIGNORED), BlockStyle.HASH)]
