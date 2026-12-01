"""Pytest option and fixtures for the installed reader contract."""

from importlib import import_module
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from boundarykit import ReaderAdapter

if TYPE_CHECKING:
    from boundarykit.fixtures import Case, Fixture


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.getgroup("boundarykit").addoption(
        "--boundary-adapter",
        metavar="MODULE:CLASS",
        help="Import a no-argument ReaderAdapter class for the BoundaryKit suite.",
    )


@pytest.fixture(scope="session")
def boundary_adapter_spec(pytestconfig: pytest.Config) -> str:
    spec = pytestconfig.getoption("--boundary-adapter")
    if not spec:
        pytest.fail("adapter_load_error: supply --boundary-adapter MODULE:CLASS", pytrace=False)
    if not any(
        pytestconfig.pluginmanager.hasplugin(name) for name in ("timeout", "pytest_timeout")
    ):
        pytest.fail("BoundaryKit requires the pytest-timeout plugin to be enabled", pytrace=False)
    return spec


@pytest.fixture
def boundary_adapter(boundary_adapter_spec: str) -> ReaderAdapter:
    module, separator, name = boundary_adapter_spec.partition(":")
    module_is_valid = all(part.isidentifier() for part in module.split("."))
    if not (separator and name.isidentifier() and module_is_valid):
        pytest.fail("adapter_load_error: expected MODULE:CLASS", pytrace=False)

    try:
        cls = getattr(import_module(module), name)
        if not isinstance(cls, type):
            pytest.fail("adapter_load_error: the import target must be a class", pytrace=False)
        return cls()
    except (Exception, pytest.skip.Exception, pytest.xfail.Exception) as exc:
        detail = f"could not load or construct {boundary_adapter_spec} ({type(exc).__name__})"
    pytest.fail(f"adapter_load_error: {detail}", pytrace=False)


@pytest.fixture
def boundary_fixture(tmp_path: Path, case: "Case") -> "Fixture":
    """Build fresh files for a test parametrized with a BoundaryKit case."""
    from boundarykit.fixtures import make_fixture

    return make_fixture(tmp_path, case)
