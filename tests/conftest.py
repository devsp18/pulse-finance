import pytest

from model.engine import ModelResult, run_model
from sensitivity.tornado import run_tornado


@pytest.fixture(scope="session")
def base() -> ModelResult:
    return run_model()


@pytest.fixture(scope="session")
def tornado():
    return run_tornado()
