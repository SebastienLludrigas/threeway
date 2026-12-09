"""The generated data, written once for the tests that read the files."""

from pathlib import Path

import pytest

from datagen.generate import write


@pytest.fixture(scope="session")
def data(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("data")
    write(folder)
    return folder
