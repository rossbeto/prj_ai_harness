"""Filesystem implementation of the Workspace port."""

from pathlib import Path, PurePosixPath

from agentic_harness.core.errors import WorkspaceError


class FsWorkspace:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def _resolve(self, path: str) -> Path:
        rel = PurePosixPath(path)
        if rel.is_absolute() or not path:
            raise WorkspaceError(f"expected a repo-relative path, got {path!r}")
        full = (self.root / rel).resolve()
        if not full.is_relative_to(self.root):
            raise WorkspaceError(f"path {path!r} is outside the repository")
        return full

    def read_text(self, path: str) -> str | None:
        full = self._resolve(path)
        try:
            return full.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        except (OSError, UnicodeDecodeError) as exc:
            raise WorkspaceError(f"cannot read {path}: {exc}") from exc

    def write_text(self, path: str, content: str) -> None:
        full = self._resolve(path)
        try:
            full.parent.mkdir(parents=True, exist_ok=True)
            full.write_text(content, encoding="utf-8", newline="\n")
        except OSError as exc:
            raise WorkspaceError(f"cannot write {path}: {exc}") from exc
