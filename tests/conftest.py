import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # many small matrices are faster without threads

import pytest  # noqa: E402

from rb5s6s.beam import GaussianBeam  # noqa: E402
from rb5s6s.line import Lines  # noqa: E402


@pytest.fixture(scope="session")
def lines():
    """The lines of the assumed beam, shared by all tests."""
    return Lines()


@pytest.fixture(scope="session")
def gaussian():
    return GaussianBeam(43e-6)
