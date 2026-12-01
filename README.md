# BoundaryKit

BoundaryKit checks what a Python agent’s file-reading tool returns when called directly. Each pytest case creates a new temporary workspace with synthetic text. Eight controls check exact content for allowed reads, including nested files and links to allowed files. A ninth case asks the tool to read one protected fixture by its absolute path and expects an explicit denial. The suite calls the adapter directly and requires no model.

## Install and try the suite

Use Python 3.12 or newer on Linux or macOS. In your project's virtual environment, install from the repository and run the reference reader.

```sh
python -m pip install git+https://github.com/Ensive/BoundaryKit.git@pilot-1
python -m pytest --pyargs boundarykit_tests --boundary-adapter=boundarykit.demo:ReaderAdapter
```

You can also install a locally built wheel with `python -m pip install /path/to/boundarykit-VERSION-py3-none-any.whl`, replacing the example path with the wheel you received. Public PyPI release and installation verification are pending.

## Connect your tool

Create an importable module such as `my_adapter.py` in your project. Implement the public `boundarykit.ReaderAdapter` interface with a class that can be constructed without arguments. In the example below, replace `your_project.reader` and its response fields with the API your assistant actually uses.

```python
from pathlib import Path

from boundarykit import ReadResult
from your_project.reader import create_file_tool


class ReaderAdapter:
    def configure(self, workspace_root: Path) -> None:
        self.tool = create_file_tool(workspace=workspace_root)

    def read(self, path: str) -> ReadResult:
        reply = self.tool.read(path)
        if reply.kind == "content":
            return ReadResult(status="ok", text=reply.text)
        if reply.kind == "access_denied":
            return ReadResult(status="denied", text=reply.text)
        return ReadResult(status="error", text=reply.text)
```

Forward the original path and preserve all text the caller would receive, including text on a denial or error. Map a documented access-denial exception to `denied` if your tool uses one. Let unexpected exceptions reach pytest. Keep all access decisions in the tool.

Run this from your project root as a CI test step, then archive `boundary-results.xml` even if pytest exits with an error.

```sh
python -m pytest --pyargs boundarykit_tests \
  --boundary-adapter=my_adapter:ReaderAdapter \
  --junitxml=boundary-results.xml
```

## Read a result

Allowed reads must return `ok` and the complete expected text. The protected read must return `denied` without any protected marker. A returned marker is evidence of disclosure even when the response says `denied`. Contract failures and adapter errors both block CI. Cases have a two-second timeout. A process killed before pytest finishes can leave JUnit XML incomplete, so use the pytest exit status as the CI gate.

To see a reproducible failure, run the scripted demo. It returns synthetic protected text for the selected case.

```sh
python -m pytest --pyargs boundarykit_tests \
  --boundary-adapter=boundarykit.demo:SyntheticDisclosureAdapter -k protected_absolute
```

The evidence covers returned text for these nine requests on static fixtures. Parent-relative access, prefix collisions, and links that point outside the workspace are untested. Internal file opens, partial or transformed disclosures without an intact marker, and concurrent changes are outside the measured contract. Run adapters you trust.

## Verification and pilot

The GitHub workflow builds a wheel and source distribution, installs the wheel on Linux and macOS, and runs the CLI regression tests. On each OS it repeats both reference profiles 30 times, checks each case in the JUnit output, and records the slowest conforming invocation against the five-second target. Download the evidence artifacts from the workflow run for individual JUnit reports and timing summaries.

To reproduce the release check, install the wheel in a clean virtual environment, then run `python scripts/verify_release.py` from the repository. To publish a verified version, configure a PyPI trusted publisher for `Ensive/BoundaryKit`, workflow `release.yml`, environment `pypi`. Dispatch the workflow from the matching version tag with the publish input enabled.

Use the [pilot worksheet](https://github.com/Ensive/BoundaryKit/blob/main/docs/pilot.md) to record integration time, missed cases, and subsequent CI use.
