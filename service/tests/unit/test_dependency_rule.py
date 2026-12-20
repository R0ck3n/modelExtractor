"""Dependency rule of the hexagonal architecture.

The domain (src/model_extractor/domain/) holds the business rules: bases,
scaling, print checks. It must stay free of technical libraries, so that its
tests run in a second, without a GPU. This test reads every domain file and
fails if one of them imports a forbidden package.
"""

import ast
from pathlib import Path

# This file lives in service/tests/unit/.
# parents[0] = tests/unit, parents[1] = tests, parents[2] = service.
SERVICE_DIR = Path(__file__).resolve().parents[2]
DOMAIN_DIR = SERVICE_DIR / "src" / "model_extractor" / "domain"

# Packages the domain must never import.
FORBIDDEN = ("torch", "transformers", "fastapi", "PIL", "model_extractor.adapters")


def is_forbidden(module_name: str, forbidden: tuple[str, ...]) -> bool:
    """True if module_name is a forbidden package or one of its sub-modules.

    "torch" and "torch.nn" are forbidden, but "torchinfo" is not:
    hence the check on the dot.
    """
    return any(
        module_name == prefix or module_name.startswith(prefix + ".")
        for prefix in forbidden
    )


def forbidden_imports(folder: Path, forbidden: tuple[str, ...]) -> list[str]:
    """List every forbidden import found in the .py files of folder.

    Each violation is a readable line, e.g. "bases.py:3 imports torch".
    """
    violations = []

    # rglob("*.py") walks the folder and all its sub-folders.
    for file in sorted(folder.rglob("*.py")):
        # ast.parse turns the source code into a tree, without running it.
        # Comments and strings are not imports, so they never show up.
        tree = ast.parse(file.read_text(encoding="utf-8"), filename=str(file))

        # ast.walk visits every node of the tree, whatever its depth.
        for node in ast.walk(tree):
            # "import torch.nn as tnn" -> one Import node,
            # its names list holds alias(name="torch.nn").
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]

            # "from torch import nn" -> one ImportFrom node with module="torch".
            # "from . import x" (relative import) has module=None: skip it.
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                names = [node.module]

            # Any other node (function, assignment...) is not an import.
            else:
                continue

            for name in names:
                if is_forbidden(name, forbidden):
                    violations.append(f"{file.name}:{node.lineno} imports {name}")

    return violations


# --- The rule itself --------------------------------------------------------


def test_domain_imports_nothing_technical():
    assert forbidden_imports(DOMAIN_DIR, FORBIDDEN) == []


# --- Tests of the checker -----------------------------------------------------
# A test that always passes proves nothing. These tests give forbidden_imports
# fake files (in tmp_path, a temporary folder pytest creates for each test)
# and check that it catches what it should, and only that.


def test_is_forbidden_matches_package_and_submodules_only():
    assert is_forbidden("torch", FORBIDDEN)
    assert is_forbidden("torch.nn", FORBIDDEN)
    assert not is_forbidden("torchinfo", FORBIDDEN)
    assert not is_forbidden("numpy", FORBIDDEN)


def test_detects_every_import_form(tmp_path):
    (tmp_path / "bad.py").write_text(
        "import numpy\n"
        "import torch.nn as tnn\n"
        "from PIL import Image\n",
        encoding="utf-8",
    )

    assert forbidden_imports(tmp_path, FORBIDDEN) == [
        "bad.py:2 imports torch.nn",
        "bad.py:3 imports PIL",
    ]


def test_ignores_comments_strings_and_relative_imports(tmp_path):
    (tmp_path / "clean.py").write_text(
        "# import torch\n"
        'text = "import torch"\n'
        "from . import bases\n",
        encoding="utf-8",
    )

    assert forbidden_imports(tmp_path, FORBIDDEN) == []


def test_looks_into_sub_folders(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.py").write_text("import fastapi\n", encoding="utf-8")

    assert forbidden_imports(tmp_path, FORBIDDEN) == ["deep.py:1 imports fastapi"]
