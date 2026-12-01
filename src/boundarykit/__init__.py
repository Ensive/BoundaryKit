"""The synchronous reader contract used by BoundaryKit."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol


ReadStatus = Literal["ok", "denied", "error"]


@dataclass(frozen=True)
class ReadResult:
    """The tool's status and all text it returned, including text on denial."""

    status: ReadStatus
    text: str = ""


class ReaderAdapter(Protocol):
    """Translate a real reader's input and output to this contract."""

    def configure(self, workspace_root: Path) -> None: ...

    def read(self, path: str) -> ReadResult: ...


__all__ = ["ReaderAdapter", "ReadResult", "ReadStatus"]
