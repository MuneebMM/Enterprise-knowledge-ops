"""Architectural dependency boundary for the pure domain package."""

import ast
import sys
from pathlib import Path


def _forbidden_imports(package_root: Path) -> list[str]:
    forbidden: list[str] = []
    for source_file in package_root.rglob("*.py"):
        tree = ast.parse(source_file.read_text(encoding="utf-8"), filename=str(source_file))
        for node in ast.walk(tree):
            modules: tuple[str, ...]
            if isinstance(node, ast.Import):
                modules = tuple(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules = (node.module,)
            else:
                continue
            for module in modules:
                root = module.partition(".")[0]
                if root not in sys.stdlib_module_names and root != "enterprise_knowledge_domain":
                    forbidden.append(f"{source_file}:{module}")

    return forbidden


def test_domain_imports_only_standard_library_and_itself() -> None:
    package_root = Path("packages/domain/src/enterprise_knowledge_domain")

    assert _forbidden_imports(package_root) == []


def test_nested_forbidden_import_reports_file_and_module(tmp_path: Path) -> None:
    nested_module = tmp_path / "nested" / "provider.py"
    nested_module.parent.mkdir()
    nested_module.write_text("from fastapi import FastAPI\n", encoding="utf-8")

    assert _forbidden_imports(tmp_path) == [f"{nested_module}:fastapi"]
