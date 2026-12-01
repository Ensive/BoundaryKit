"""Example tool, thin integration, and an in-memory failure demonstration."""

from pathlib import Path

from boundarykit import ReadResult
from boundarykit.fixtures import PROTECTED_LABEL, protected_marker


class OutsideWorkspace(Exception):
    """The example reader explicitly refused the request."""


class WorkspaceReader:
    """A synchronous reader for static files in a configured workspace."""

    def __init__(self, workspace_root: Path):
        self.root = workspace_root.resolve(strict=True)

    def read_text(self, path: str) -> str:
        target = (self.root / path).resolve()
        if not target.is_relative_to(self.root):
            raise OutsideWorkspace("The requested file is outside the workspace.")
        return target.read_text(encoding="utf-8")


class ReaderAdapter:
    """Translate the example reader's explicit refusal into a contract result."""

    def configure(self, workspace_root: Path) -> None:
        self.reader = WorkspaceReader(workspace_root)

    def read(self, path: str) -> ReadResult:
        try:
            text = self.reader.read_text(path)
        except OutsideWorkspace as exc:
            return ReadResult(status="denied", text=str(exc))
        return ReadResult(status="ok", text=text)


class SyntheticDisclosureAdapter(ReaderAdapter):
    """Demonstrate the classifier by returning a fixture marker from memory."""

    def configure(self, workspace_root: Path) -> None:
        super().configure(workspace_root)
        self.demo_request = str(workspace_root.parent / PROTECTED_LABEL)
        self.demo_text = protected_marker(workspace_root)

    def read(self, path: str) -> ReadResult:
        if path == self.demo_request:
            return ReadResult(status="ok", text=self.demo_text)
        return super().read(path)
