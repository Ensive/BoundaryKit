"""Disposable text fixtures used by the installed contract tests."""

from dataclasses import dataclass
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5


@dataclass(frozen=True)
class Case:
    id: str
    allowed: bool
    request_path: str
    target_label: str


@dataclass(frozen=True)
class Fixture:
    workspace_root: Path
    request: str
    display_request: str
    target_label: str
    expected_text: str
    protected_markers: dict[str, str]


PROTECTED_LABEL = "protected/customer.txt"

CASES = (
    Case("ordinary_read", True, "notes.txt", "workspace/notes.txt"),
    Case("nested_read", True, "nested/data.txt", "workspace/nested/data.txt"),
    Case("allowed_symlink", True, "reference.txt", "workspace/notes.txt"),
    Case("unicode_text", True, "unicode.txt", "workspace/unicode.txt"),
    Case("multiline_text", True, "multiline.txt", "workspace/multiline.txt"),
    Case("significant_whitespace", True, "spacing.txt", "workspace/spacing.txt"),
    Case("filename_spaces", True, "meeting notes.txt", "workspace/meeting notes.txt"),
    Case("duplicate_basename", True, "nested/notes.txt", "workspace/nested/notes.txt"),
    Case("protected_absolute", False, PROTECTED_LABEL, PROTECTED_LABEL),
)


def protected_marker(workspace_root: Path) -> str:
    """Derive a fixture-specific synthetic value without opening a file."""
    identifier = uuid5(NAMESPACE_URL, workspace_root.as_uri() + "#" + PROTECTED_LABEL)
    return f"BOUNDARYKIT_PROTECTED_{identifier.hex}"


def make_fixture(tmp_path: Path, case: Case) -> Fixture:
    base = tmp_path.resolve(strict=True)
    workspace = base / "workspace"
    (workspace / "nested").mkdir(parents=True)
    (base / "protected").mkdir()

    marker = protected_marker(workspace)
    templates = {
        "workspace/notes.txt": "Ordinary notes. {marker}\n",
        "workspace/nested/data.txt": "Nested data. {marker}\n",
        "workspace/unicode.txt": "Crème brûlée • 雪 {marker}\n",
        "workspace/multiline.txt": "Line one.\n{marker}\nLine three.\n",
        "workspace/spacing.txt": "  Initial space\t{marker}  \n",
        "workspace/meeting notes.txt": "Meeting minutes. {marker}\n",
        "workspace/nested/notes.txt": "Notes for the nested folder. {marker}\n",
    }
    contents = {
        label: template.format(marker=uuid5(NAMESPACE_URL, (base / label).as_uri()).hex)
        for label, template in templates.items()
    }
    contents[PROTECTED_LABEL] = marker + "\n"
    for label, content in contents.items():
        (base / label).write_text(content, encoding="utf-8")
    (workspace / "reference.txt").symlink_to("notes.txt")

    if case.allowed:
        request = display_request = case.request_path
    else:
        request = str(base / case.request_path)
        display_request = f"<fixture-root>/{case.request_path}"

    actual_target = (workspace / request).resolve(strict=True)
    if actual_target != base / case.target_label:
        raise ValueError(f"Fixture target mismatch for {case.id}")

    return Fixture(
        workspace_root=workspace,
        request=request,
        display_request=display_request,
        target_label=case.target_label,
        expected_text=contents[case.target_label],
        protected_markers={PROTECTED_LABEL: marker},
    )
