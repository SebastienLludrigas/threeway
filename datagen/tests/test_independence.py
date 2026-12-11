"""The data stands on its own: nothing in `datagen/` imports the app or opens its files."""

import ast
from pathlib import Path

import pytest

DATAGEN = Path(__file__).parents[1]
REPO = DATAGEN.parent
APP = {"backend", "dashboard"}


def imported(source: str) -> set[str]:
    """The top-level packages that a module's source imports, wherever the import sits."""
    packages: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            packages.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            packages.add(node.module.split(".")[0])
    return packages


def test_every_form_of_import_is_seen() -> None:
    source = (
        "import backend.db\n"
        "from dashboard import types\n"
        "from datagen.models import Invoice\n"
        "from . import amounts\n"
        "def late():\n"
        "    import json\n"
    )
    assert imported(source) == {"backend", "dashboard", "datagen", "json"}


def test_datagen_imports_nothing_from_the_app() -> None:
    modules = sorted(DATAGEN.rglob("*.py"))
    from_the_app = {
        str(module.relative_to(DATAGEN)): sorted(imported(module.read_text()) & APP)
        for module in modules
    }
    assert {module: found for module, found in from_the_app.items() if found} == {}


@pytest.mark.parametrize("name", ["backend/instructions/france.md", "docs/spec.md", "README.md"])
def test_no_test_opens_a_file_outside_datagen_and_data(name: str) -> None:
    """The guard is in `conftest.py`, and it watches every test of `datagen/`."""
    with pytest.raises(PermissionError, match="opens only datagen/ and data/"):
        (REPO / name).read_text()


def test_a_test_opens_the_files_of_datagen_and_data() -> None:
    assert (REPO / "data" / "queue.json").read_text()
    assert (DATAGEN / "__init__.py").read_text() == ""
