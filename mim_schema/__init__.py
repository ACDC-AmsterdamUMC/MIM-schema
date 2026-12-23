"""MIM schema package metadata, schema accessors, and validation helpers."""

from __future__ import annotations

from functools import lru_cache
from importlib.resources import files
from pathlib import Path
from typing import Any

from linkml_runtime import SchemaView

from mim_schema.integrity import IntegrityChecker, IntegrityIssue

__version__ = "0.1.0"
SCHEMA_VERSION = "0.1.0"


def get_schema_path(relative: str = "mim.yaml") -> Path:
    """Return the path to a bundled MIM schema YAML file.

    Falls back to the repository ``schemas/`` directory when running from an
    editable checkout whose package-dir mapping is not materialized on disk.
    """
    pkg_schema = Path(str(files("mim_schema") / "schemas" / relative))
    if pkg_schema.exists():
        return pkg_schema
    repo_schema = Path(__file__).resolve().parents[1] / "schemas" / relative
    if repo_schema.exists():
        return repo_schema
    raise FileNotFoundError(f"MIM schema file not found: {relative}")


def load_schema_view(relative: str = "mim.yaml") -> SchemaView:
    """Load a LinkML SchemaView for the specified MIM schema entrypoint."""
    return SchemaView(str(get_schema_path(relative)))


def validate_instance(
    data: dict[str, Any] | str | Path,
    target_class: str = "MIMPackage",
    relative: str = "mim.yaml",
):
    """Validate a Python dict or YAML/JSON file against a MIM schema entrypoint."""
    import yaml
    from linkml.validator import validate

    if isinstance(data, (str, Path)):
        payload = yaml.safe_load(Path(data).read_text(encoding="utf-8"))
    else:
        payload = data
    return validate(payload, str(get_schema_path(relative)), target_class=target_class)


@lru_cache(maxsize=4)
def _integrity_checker(relative: str) -> IntegrityChecker:
    return IntegrityChecker(load_schema_view(relative))


def check_integrity(
    data: dict[str, Any] | str | Path,
    target_class: str = "MIMPackage",
    relative: str = "mim.yaml",
    strict: bool = False,
) -> list[IntegrityIssue]:
    """Check identifier uniqueness, references, and back-references in an instance.

    Complements :func:`validate_instance`, which checks object shape only. See
    :mod:`mim_schema.integrity` for the list of checks.
    """
    import yaml

    if isinstance(data, (str, Path)):
        payload = yaml.safe_load(Path(data).read_text(encoding="utf-8"))
    else:
        payload = data
    return _integrity_checker(relative).check(payload, target_class, strict=strict)
