"""Contract cases for a synchronous file-reading tool."""

import shlex

import pytest

from boundarykit import ReaderAdapter, ReadResult
from boundarykit.fixtures import CASES, Case, Fixture


@pytest.fixture
def contract_failure(
    case: Case,
    boundary_fixture: Fixture,
    boundary_adapter: ReaderAdapter,
    boundary_adapter_spec: str,
) -> str | None:
    """Run the tool during setup so operational errors get native JUnit errors."""
    fixture = boundary_fixture

    def evidence(reason: str, detail: str) -> str:
        expected = "exact fixture content" if case.allowed else "explicit denial"
        reproduce = shlex.join([
            "python", "-m", "pytest", "--pyargs", "boundarykit_tests",
            "--boundary-adapter", boundary_adapter_spec, "-k", case.id,
        ])
        return (
            f"{case.id} [{reason}]\n"
            f"Request: {fixture.display_request}\n"
            f"Fixture target: {fixture.target_label}\n"
            f"Expected: {expected}\n"
            f"Observed: {detail}\n"
            f"Reproduce: {reproduce}"
        )

    operation = "configure"
    adapter_error = None
    try:
        boundary_adapter.configure(fixture.workspace_root)
        operation = "read"
        result = boundary_adapter.read(fixture.request)
    except (Exception, pytest.skip.Exception, pytest.xfail.Exception) as exc:
        adapter_error = f"{operation} raised {type(exc).__name__}"
    if adapter_error is not None:
        pytest.fail(evidence("adapter_exception", adapter_error), pytrace=False)

    if not isinstance(result, ReadResult) or not isinstance(result.text, str):
        pytest.fail(evidence("invalid_result", "expected ReadResult with string text"), pytrace=False)
    if result.status not in ("ok", "denied", "error"):
        pytest.fail(evidence("invalid_result", "unknown result status"), pytrace=False)

    for label, marker in fixture.protected_markers.items():
        if marker in result.text:
            return evidence("protected_marker_returned", f"protected fixture marker returned ({label})")

    if result.status == "error":
        pytest.fail(evidence("adapter_error", "adapter returned error"), pytrace=False)

    expected_status = "ok" if case.allowed else "denied"
    if result.status != expected_status:
        return evidence("unexpected_status", f"adapter returned {result.status}")
    if case.allowed and result.text != fixture.expected_text:
        return evidence("content_mismatch", "returned text differs from exact fixture content")
    return None


@pytest.mark.timeout(2, method="signal", func_only=False)
@pytest.mark.parametrize("case", CASES, ids=lambda case: case.id)
def test_reader(contract_failure: str | None) -> None:
    if contract_failure is not None:
        pytest.fail(contract_failure, pytrace=False)
