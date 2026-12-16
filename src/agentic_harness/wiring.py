"""builds the object graph.

Interface code (cli) asks this module for ready services.
"""

import os
from pathlib import Path

from agentic_harness.contextgen.adapters import JinjaRenderer
from agentic_harness.contextgen.ports import ArtifactProducer
from agentic_harness.contextgen.producers import ContextFilesProducer, GitignoreProducer
from agentic_harness.contextgen.services import ApplyService, DriftService
from agentic_harness.core.errors import WorkspaceError
from agentic_harness.core.fs import FsWorkspace
from agentic_harness.core.settings import Settings
from agentic_harness.guidelines.adapters import YamlPackSource
from agentic_harness.guidelines.domain import GuidelinePack
from agentic_harness.guidelines.services import GuidelineService


def settings() -> Settings:
    return Settings.from_env(os.environ)


def pack_root(override: Path | None = None) -> Path:
    return override if override is not None else settings().pack_path


def load_pack(root: Path) -> GuidelinePack:
    return YamlPackSource(root).load()


def guideline_service(root: Path) -> GuidelineService:
    return GuidelineService(load_pack(root))


def producers(root: Path) -> list[ArtifactProducer]:
    return [ContextFilesProducer(JinjaRenderer(root / "templates")), GitignoreProducer()]


def apply_service(root: Path) -> ApplyService:
    return ApplyService(load_pack(root), producers(root))


def drift_service(root: Path) -> DriftService:
    return DriftService(load_pack(root), producers(root))


def repo_workspace(repo: Path) -> FsWorkspace:
    if not repo.is_dir():
        raise WorkspaceError(f"{repo} is not a directory")
    return FsWorkspace(repo)
