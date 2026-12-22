import pytest

from rb5s6s.beam import GaussianBeam
from rb5s6s.line import Lines


@pytest.fixture(scope="session")
def lines():
    """The lines of the assumed beam, shared by all tests."""
    return Lines()


@pytest.fixture(scope="session")
def gaussian():
    return GaussianBeam(43e-6)
