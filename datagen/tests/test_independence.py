"""The data stands on its own: nothing in `datagen/` imports the app."""

import ast
from pathlib import Path

DATAGEN = Path(__file__).parents[1]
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
