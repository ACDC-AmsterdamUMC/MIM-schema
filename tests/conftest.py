"""Shared fixtures for the MIM schema test suite."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from linkml.validator import Validator
from linkml.validator.plugins import JsonschemaValidationPlugin
from linkml_runtime import SchemaView

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS.parent))
sys.path.insert(0, str(TESTS))

from helpers import SCHEMA  # noqa: E402
from mim_schema.integrity import IntegrityChecker  # noqa: E402


@pytest.fixture(scope="session")
def schema_view() -> SchemaView:
    return SchemaView(str(SCHEMA))


@pytest.fixture(scope="session")
def checker(schema_view) -> IntegrityChecker:
    return IntegrityChecker(schema_view)


@pytest.fixture(scope="session")
def validators() -> dict[str, Validator]:
    """One validator per target class, configured like the ``linkml-validate`` command line.

    A single linkml Validator must not be shared between target classes: in
    linkml 1.12 the JSON-Schema cache (keyed by the schema object) rebuilds the
    root of a second target class with ``additionalProperties`` taken from the
    ``closed`` flag, ignoring the class's ``extra_slots``. Each Validator loads
    its own schema object, so it gets its own cache entry.
    """
    return {}


@pytest.fixture
def validate(validators):
    """Return the list of JSON-Schema validation messages for an instance."""

    def _validate(instance: dict, target_class: str = "MIMPackage") -> list[str]:
        if target_class not in validators:
            validators[target_class] = Validator(
                str(SCHEMA), validation_plugins=[JsonschemaValidationPlugin(closed=True)]
            )
        report = validators[target_class].validate(instance, target_class)
        return [result.message for result in report.results]

    return _validate
