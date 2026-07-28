"""
Architecture tests: enforce the structural rules the framework depends
on, not just its runtime behavior. These would fail loudly if someone
accidentally moved business logic back into kernel.py.
"""

from __future__ import annotations

import ast
from pathlib import Path

import genesis.kernel

_KERNEL_SOURCE_PATH = Path(genesis.kernel.__file__)


def _imported_module_names(source: str) -> set[str]:
    tree = ast.parse(source)
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_kernel_never_imports_organ_modules_directly() -> None:
    source = _KERNEL_SOURCE_PATH.read_text(encoding="utf-8")
    imported = _imported_module_names(source)
    for module_name in imported:
        assert not module_name.startswith("genesis.organs"), (
            f"kernel.py imports {module_name!r} directly — organs must be loaded "
            "only through OrganRegistry.load_all(), never imported by name."
        )
        assert not module_name.startswith("genesis.plugins"), (
            f"kernel.py imports {module_name!r} directly — plugins must be "
            "discovered, never imported by name."
        )


def test_kernel_contains_no_todo_or_pass_placeholders() -> None:
    source = _KERNEL_SOURCE_PATH.read_text(encoding="utf-8")
    assert "TODO" not in source
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
            raise AssertionError(f"kernel.py function {node.name!r} is an empty placeholder (bare 'pass').")


def test_every_organ_module_defines_organ_class() -> None:
    import importlib
    import pkgutil

    import genesis.organs

    for module_info in pkgutil.walk_packages(genesis.organs.__path__, prefix="genesis.organs."):
        if not module_info.name.endswith(".organ"):
            continue
        module = importlib.import_module(module_info.name)
        assert hasattr(module, "ORGAN_CLASS"), f"{module_info.name} must define ORGAN_CLASS"
