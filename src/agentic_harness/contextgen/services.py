"""Use cases: apply the pack to a repo, and check a repo for drift."""

import difflib
import json
from collections.abc import Sequence

from agentic_harness import __version__
from agentic_harness.contextgen.domain import (
    ApplyResult,
    Artifact,
    DriftReport,
    LockFile,
    NotAppliedError,
    content_hash,
    extract_block,
    insert_block,
    normalise,
    render_block,
)
from agentic_harness.contextgen.ports import ArtifactProducer
from agentic_harness.core.errors import HarnessError
from agentic_harness.core.ports import Workspace
from agentic_harness.guidelines.domain import GuidelinePack


def _diff(path: str, before: str, after: str, before_label: str, after_label: str) -> str:
    return "".join(
        difflib.unified_diff(
            before.splitlines(keepends=True),
            after.splitlines(keepends=True),
            fromfile=f"{path} ({before_label})",
            tofile=f"{path} ({after_label})",
        )
    )


def _artifacts(pack: GuidelinePack, producers: Sequence[ArtifactProducer]) -> list[Artifact]:
    artifacts = [a for p in producers for a in p.produce(pack)]
    paths = [a.path for a in artifacts]
    duplicates = sorted({p for p in paths if paths.count(p) > 1})
    if duplicates:
        raise HarnessError(f"two producers write the same file: {', '.join(duplicates)}")
    return artifacts


class ApplyService:
    def __init__(self, pack: GuidelinePack, producers: Sequence[ArtifactProducer]) -> None:
        self.pack = pack
        self.producers = producers

    def apply(self, workspace: Workspace, dry_run: bool = False) -> ApplyResult:
        label = self.pack.info.label
        written: list[str] = []
        unchanged: list[str] = []
        diffs: dict[str, str] = {}
        warnings: list[str] = []
        hashes: dict[str, str] = {}

        for artifact in _artifacts(self.pack, self.producers):
            existing = workspace.read_text(artifact.path)
            updated = insert_block(
                existing, render_block(artifact.body, artifact.style, label), artifact.style
            )
            hashes[artifact.path] = content_hash(artifact.body)
            if artifact.always_loaded:
                lines = normalise(updated).count("\n")
                if lines > self.pack.info.max_context_lines:
                    warnings.append(
                        f"{artifact.path}: {lines} lines, over the context budget of "
                        f"{self.pack.info.max_context_lines} (always loaded by the agent)"
                    )
            if existing is not None and normalise(existing) == normalise(updated):
                unchanged.append(artifact.path)
                continue
            diffs[artifact.path] = _diff(artifact.path, existing or "", updated, "current", "new")
            written.append(artifact.path)
            if not dry_run:
                workspace.write_text(artifact.path, updated)

        lock = LockFile(
            self.pack.info.name, self.pack.info.version, f"agentic-harness {__version__}", hashes
        )
        lock_text = json.dumps(lock.to_dict(), indent=2) + "\n"
        if workspace.read_text(LockFile.PATH) != lock_text:
            written.append(LockFile.PATH)
            if not dry_run:
                workspace.write_text(LockFile.PATH, lock_text)
        else:
            unchanged.append(LockFile.PATH)

        return ApplyResult(tuple(written), tuple(unchanged), diffs, tuple(warnings), dry_run)


class DriftService:
    def __init__(self, pack: GuidelinePack, producers: Sequence[ArtifactProducer]) -> None:
        self.pack = pack
        self.producers = producers

    def check(self, workspace: Workspace) -> DriftReport:
        raw = workspace.read_text(LockFile.PATH)
        if raw is None:
            raise NotAppliedError(f"no {LockFile.PATH}: run `harness apply` on this repo first")
        try:
            lock = LockFile.from_dict(json.loads(raw))
        except json.JSONDecodeError as exc:
            raise HarnessError(f"{LockFile.PATH} is not valid JSON: {exc}") from exc

        modified: list[str] = []
        missing: list[str] = []
        diffs: dict[str, str] = {}
        current = self.pack.info.label
        for artifact in _artifacts(self.pack, self.producers):
            text = workspace.read_text(artifact.path)
            body = extract_block(text, artifact.style) if text is not None else None
            locked = lock.artifacts.get(artifact.path)
            if body is None or locked is None:
                missing.append(artifact.path)
                continue
            if content_hash(body) != locked:
                modified.append(artifact.path)
                diffs[artifact.path] = _diff(
                    artifact.path,
                    normalise(artifact.body),
                    normalise(body),
                    f"pack {current}",
                    "in repo",
                )

        return DriftReport(
            locked_label=f"{lock.pack_name}@{lock.pack_version}",
            current_label=current,
            modified=tuple(modified),
            missing=tuple(missing),
            diffs=diffs,
        )
