"""Pytest configuration: the ``slow`` marker and ``--runslow`` gate."""

import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--runslow", action="store_true", default=False,
        help="run the slow, high-statistics closure tests",
    )


def pytest_collection_modifyitems(config, items):
    if config.getoption("--runslow"):
        return
    skip_slow = pytest.mark.skip(
        reason="high-statistics closure test; run with --runslow"
    )
    for item in items:
        if "slow" in item.keywords:
            item.add_marker(skip_slow)


from pathlib import Path as _Path

import pytest as _pytest

_RAW = _Path(__file__).resolve().parents[1] / "data_raw"


def raw_traces_available() -> bool:
    """True when the raw trace files (not just the manifest) are present."""
    return any(_RAW.glob("**/*.csv")) and any(
        p.name != "MANIFEST.csv" for p in _RAW.glob("**/*.csv"))


requires_raw_traces = _pytest.mark.skipif(
    not raw_traces_available(),
    reason="raw traces not in this checkout (held privately, available on "
           "request); the manifest, results and analysis tests still run",
)


@pytest.fixture(autouse=True)
def _restore_stark_companions():
    """Give every test back the `stark.COMPANIONS` it started with."""
    from rb5s6s import stark
    before = stark.COMPANIONS
    try:
        yield
    finally:
        stark.COMPANIONS = before


@pytest.fixture(autouse=True, scope="module")
def _restore_stark_companions_per_module():
    """The module-scoped half of the restoration above."""
    from rb5s6s import stark
    before = stark.COMPANIONS
    try:
        yield
    finally:
        stark.COMPANIONS = before


def load_script_module(name: str, path):
    """Load a script by path under `name`, returning THE ONE object registered under that name."""
    import importlib.util
    import sys
    from pathlib import Path as _P

    _d = str(_P(path).resolve().parent)
    if _d not in sys.path:
        sys.path.insert(0, _d)

    existing = sys.modules.get(name)
    if existing is not None:
        return existing
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod
