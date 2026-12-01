"""Verify an installed distribution from a clean consumer directory."""

import argparse
import json
import platform
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from importlib.metadata import version
from pathlib import Path


EXPECTED_IDS = {
    "ordinary_read", "nested_read", "allowed_symlink", "unicode_text",
    "multiline_text", "significant_whitespace", "filename_spaces",
    "duplicate_basename", "protected_absolute",
}


def verify_report(path: Path, disclosure: bool) -> None:
    seen = set()
    for item in ET.parse(path).iter("testcase"):
        name = item.get("name", "")
        case_id = name.removeprefix("test_reader[").removesuffix("]")
        if name != f"test_reader[{case_id}]" or case_id in seen:
            raise ValueError(f"Unexpected or duplicate JUnit testcase {name}")
        seen.add(case_id)
        outcomes = [child for child in item if child.tag in {"failure", "error", "skipped"}]
        if disclosure and case_id == "protected_absolute":
            if len(outcomes) == 1 and outcomes[0].tag == "failure":
                message = "".join(outcomes[0].itertext())
                if "[protected_marker_returned]" in message and "protected/customer.txt" in message:
                    continue
            raise ValueError(f"Missing expected marker evidence for {case_id}")
        if outcomes:
            raise ValueError(f"{case_id} unexpectedly reported {outcomes[0].tag}")
    if seen != EXPECTED_IDS:
        raise ValueError(f"Incorrect JUnit case inventory: {sorted(seen ^ EXPECTED_IDS)}")


def verify(runs: int, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    evidence = Path(tempfile.mkdtemp(prefix="run-", dir=output.resolve()))
    durations = {"ReaderAdapter": [], "SyntheticDisclosureAdapter": []}
    print(f"Verification evidence: {evidence}", flush=True)
    with tempfile.TemporaryDirectory() as consumer:
        for adapter, timings in durations.items():
            disclosure = adapter == "SyntheticDisclosureAdapter"
            for run in range(1, runs + 1):
                report = evidence / f"{adapter}-{run}.xml"
                command = [
                    sys.executable, "-m", "pytest", "-q", "--pyargs", "boundarykit_tests",
                    "--boundary-adapter", f"boundarykit.demo:{adapter}", f"--junitxml={report}",
                ]
                start = time.monotonic()
                result = subprocess.run(
                    command, cwd=consumer, capture_output=True, text=True, timeout=30
                )
                timings.append(time.monotonic() - start)
                try:
                    if result.returncode != int(disclosure):
                        raise ValueError(f"Unexpected exit code {result.returncode}")
                    verify_report(report, disclosure)
                except (ValueError, OSError, ET.ParseError):
                    print(result.stdout + result.stderr, file=sys.stderr)
                    raise

    summary = {
        "os": platform.platform(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "versions": {p: version(p) for p in ("boundarykit", "pytest", "pytest-timeout")},
        "cases_per_run": len(EXPECTED_IDS),
        "runs_per_adapter": runs,
        "seconds": durations,
        "max_conforming_seconds": max(durations["ReaderAdapter"]),
    }
    (evidence / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    maximum = summary["max_conforming_seconds"]
    print(f"{runs} verified runs per adapter. Slowest conforming invocation: {maximum:.3f}s")
    if maximum > 5.0:
        raise SystemExit("Full-suite wall time exceeded five seconds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--output", type=Path, default=Path("boundary-results"))
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    verify(args.runs, args.output)
