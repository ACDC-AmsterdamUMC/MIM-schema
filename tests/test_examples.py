"""The HCS test package (tests/data/) must stay valid."""

from __future__ import annotations

import yaml
from helpers import TEST_PACKAGE


def _load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_test_package_passes_strict_integrity_check(checker):
    assert checker.check(_load(TEST_PACKAGE), "MIMHCSPackage", strict=True) == []


def test_test_package_validates(validate):
    assert validate(_load(TEST_PACKAGE), "MIMHCSPackage") == []


def test_test_package_loads_into_bundled_pydantic_models():
    from mim_schema.models import MIMHCSPackage

    package = MIMHCSPackage.model_validate(_load(TEST_PACKAGE))
    screen = package.project.investigations[0].studies[0].assays[0]
    assert type(screen).__name__ == "MIMScreen"
    assert type(screen.processes[0]).__name__ == "MIMImageAcquisition"
    # Wells reference the treatments declared once in screen_treatments.
    assert type(package.screen_treatments[0]).__name__ == "MIMScreenTreatment"
    assert screen.plates[0].wells[0].treatments[0] == package.screen_treatments[0].id
    assert type(package.image_data_files[0]).__name__ == "MIMImageData"
    assert package.sample_characteristic_definitions
    assert package.model_extra == {}
