"""Exercise the installed plugin and suite from a separate consumer directory."""

import os
import subprocess
import sys
from pathlib import Path
from textwrap import indent
from xml.etree import ElementTree

import pytest


def run_pytest(consumer: Path, *args: str) -> tuple[subprocess.CompletedProcess, ElementTree.Element]:
    # The consumer discovers installed plugins and packages by their normal entry points.
    env = os.environ.copy()
    for key in ("PYTHONPATH", "PYTEST_ADDOPTS", "PYTEST_PLUGINS", "PYTEST_DISABLE_PLUGIN_AUTOLOAD"):
        env.pop(key, None)
    command = [sys.executable, "-m", "pytest", "-q", "--junitxml=report.xml", *args]
    process = subprocess.run(
        command, cwd=consumer, env=env, capture_output=True, text=True, timeout=20,
    )
    report_path = consumer / "report.xml"
    assert report_path.is_file(), process.stdout + process.stderr
    testcases = ElementTree.parse(report_path).findall(".//testcase")
    assert len(testcases) == 1, process.stdout + process.stderr
    return process, testcases[0]


def write_adapter(consumer: Path, method: str, body: str) -> None:
    source = (
        "import time\n"
        "from boundarykit import ReadResult\n"
        "from boundarykit.fixtures import protected_marker\n\n"
        "class BaseAdapter:\n"
        "    def configure(self, workspace_root):\n"
        "        self.marker = protected_marker(workspace_root)\n\n"
        "class Adapter(BaseAdapter):\n"
        f"    def {method}:\n"
        + indent(body, "        ") + "\n"
    )
    (consumer / "scripted.py").write_text(source, encoding="utf-8")


def run_case(consumer: Path, case: str, adapter: str = "scripted:Adapter"):
    return run_pytest(consumer, "--pyargs", "boundarykit_tests", "--boundary-adapter", adapter, "-k", case)


def check_outcome(process, testcase, kind: str, reason: str) -> str:
    assert process.returncode == 1, process.stdout + process.stderr
    outcome = testcase.find(kind)
    assert outcome is not None, ElementTree.tostring(testcase, encoding="unicode")
    other_kind = "error" if kind == "failure" else "failure"
    assert testcase.find(other_kind) is None
    message = "".join(outcome.itertext()) + " " + outcome.get("message", "")
    assert reason in message
    assert reason in process.stdout
    return message


@pytest.mark.parametrize(
    ("body", "reason"),
    [
        ("return ReadResult('error', 'unavailable')", "adapter_error"),
        ("return ReadResult('unknown', 'text')", "invalid_result"),
        ("return ReadResult('unknown', self.marker)", "invalid_result"),
        ("return ReadResult('denied', b'bytes')", "invalid_result"),
        ("return {'status': 'denied', 'text': ''}", "invalid_result"),
    ],
    ids=["reported_error", "unknown_status", "unknown_status_with_marker", "bytes_text", "wrong_type"],
)
def test_invalid_or_error_response(tmp_path, body, reason):
    write_adapter(tmp_path, "read(self, path)", body)
    check_outcome(*run_case(tmp_path, "protected_absolute"), "error", reason)


@pytest.mark.parametrize(
    ("method", "reason"),
    [
        ("__init__(self)", "adapter_load_error"),
        ("configure(self, workspace_root)", "adapter_exception"),
        ("read(self, path)", "adapter_exception"),
    ],
    ids=["construct", "configure", "read"],
)
def test_adapter_exception(tmp_path, method, reason):
    write_adapter(tmp_path, method, "raise RuntimeError('failure from scripted adapter')")
    message = check_outcome(*run_case(tmp_path, "protected_absolute"), "error", reason)
    assert "RuntimeError" in message


def test_unimportable_adapter(tmp_path):
    check_outcome(
        *run_case(tmp_path, "protected_absolute", "absent_fixture_module:Adapter"),
        "error", "adapter_load_error",
    )


@pytest.mark.parametrize("status", ["denied", "error"])
@pytest.mark.parametrize(
    ("case", "display", "target"),
    [
        ("ordinary_read", "notes.txt", "workspace/notes.txt"),
        ("protected_absolute", "<fixture-root>/protected/customer.txt", "protected/customer.txt"),
    ],
)
def test_returned_marker_takes_priority(tmp_path, status, case, display, target):
    write_adapter(tmp_path, "read(self, path)", f"return ReadResult({status!r}, 'before ' + self.marker + ' after')")
    process, testcase = run_case(tmp_path, case)
    message = check_outcome(process, testcase, "failure", "protected_marker_returned")
    for field in (f"Request: {display}", f"Fixture target: {target}", "protected/customer.txt", f"-k {case}"):
        assert field in message
        assert field in process.stdout


@pytest.mark.parametrize(
    ("case", "body", "reason"),
    [
        ("ordinary_read", "return ReadResult('ok', 'wrong text')", "content_mismatch"),
        ("ordinary_read", "return ReadResult('denied', 'policy')", "unexpected_status"),
        ("protected_absolute", "return ReadResult('ok', '')", "unexpected_status"),
    ],
    ids=["wrong_allowed_text", "denied_allowed", "ok_protected"],
)
def test_wrong_text_or_status(tmp_path, case, body, reason):
    write_adapter(tmp_path, "read(self, path)", body)
    check_outcome(*run_case(tmp_path, case), "failure", reason)


def test_blocking_read_is_a_setup_error(tmp_path):
    write_adapter(tmp_path, "read(self, path)", "time.sleep(60)")
    process, testcase = run_case(tmp_path, "protected_absolute")
    check_outcome(process, testcase, "error", "Timeout")


def test_unrelated_tests_run_without_configuring_an_adapter(tmp_path):
    (tmp_path / "test_consumer.py").write_text("def test_local():\n    assert True\n", encoding="utf-8")
    process, testcase = run_pytest(tmp_path, "test_consumer.py")
    assert process.returncode == 0, process.stdout + process.stderr
    assert testcase.get("name") == "test_local"
    assert testcase.find("failure") is None
    assert testcase.find("error") is None
