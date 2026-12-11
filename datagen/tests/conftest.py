"""The generated data, written once for the tests that read the files, and the guard that
keeps every test inside `datagen/` and `data/`."""

import sys
from pathlib import Path

import pytest

from datagen.generate import write

REPO = Path(__file__).resolve().parents[2]
OWN = {"datagen", "data"}


def _stay_inside(event: str, args: tuple) -> None:
    """Refuse to open a file of the repo that is neither in `datagen/` nor in `data/`.

    Hidden folders, such as the virtual environment and pytest's cache, aren't the project's.
    A relative name counts only when it names a file: `shutil.rmtree` opens folders by a name
    relative to their parent, not to the working folder.
    """
    if event != "open" or not isinstance(args[0], str | Path):
        return
    path = Path(args[0])
    if not path.is_absolute() and not path.is_file():
        return
    path = path.resolve()
    if not path.is_relative_to(REPO):
        return
    top = path.relative_to(REPO).parts[:1]
    if top and top[0] not in OWN and not top[0].startswith("."):
        raise PermissionError(f"A test of datagen/ opens only datagen/ and data/, not {path}")


sys.addaudithook(_stay_inside)


@pytest.fixture(scope="session")
def data(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("data")
    write(folder)
    return folder
