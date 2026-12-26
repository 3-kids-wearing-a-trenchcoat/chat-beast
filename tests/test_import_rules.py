"""The import rules from ADR 0008."""

import ast
import logging
import sys
from pathlib import Path

from importlinter.cli import lint_imports

ROOT = Path(__file__).parent.parent
CORE = ROOT / "src" / "chat_beast" / "core"


def imported_packages(file: Path) -> set[str]:
    """The top-level packages a file imports."""
    packages: set[str] = set()
    for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            packages.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            packages.add(node.module.split(".")[0])
    return packages


def test_parts_only_import_what_they_may() -> None:
    result = lint_imports(config_filename=str(ROOT / "pyproject.toml"), no_cache=True)
    # It turns off every logger there is, which later tests would notice.
    for name in logging.getLogger().manager.loggerDict:
        logging.getLogger(name).disabled = False
    assert result == 0


def test_core_uses_only_the_standard_library_and_pydantic() -> None:
    allowed = sys.stdlib_module_names | {"pydantic", "chat_beast"}
    for file in CORE.rglob("*.py"):
        assert imported_packages(file) <= allowed, file


def test_the_dummies_use_only_the_standard_library() -> None:
    assert imported_packages(ROOT / "tools" / "dummy_bot.py") <= sys.stdlib_module_names
    assert imported_packages(ROOT / "tools" / "dummy_mix_it_up.py") <= sys.stdlib_module_names
    allowed = sys.stdlib_module_names | {"dummy_bot"}
    assert imported_packages(ROOT / "tools" / "dummy_panel.py") <= allowed
