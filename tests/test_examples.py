"""The two-well HCS test package (tests/data/) must stay valid."""

from __future__ import annotations

import yaml
from helpers import TWO_WELL_EXAMPLE


def _load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_two_well_example_passes_strict_integrity_check(checker):
    assert checker.check(_load(TWO_WELL_EXAMPLE), "MIMHCSPackage", strict=True) == []


def test_two_well_example_validates(validate):
    assert validate(_load(TWO_WELL_EXAMPLE), "MIMHCSPackage") == []


def test_two_well_example_loads_into_bundled_pydantic_models():
    from mim_schema.models import MIMHCSPackage

    package = MIMHCSPackage.model_validate(_load(TWO_WELL_EXAMPLE))
    screen = package.project.investigations[0].studies[0].assays[0]
    assert type(screen).__name__ == "MIMScreen"
    assert type(screen.processes[0]).__name__ == "MIMImageAcquisition"
    assert type(screen.plates[0].wells[0].treatments[0]).__name__ == "MIMScreenTreatment"
    assert type(package.image_data_files[0]).__name__ == "MIMImageData"
    assert package.sample_characteristic_definitions
    assert package.model_extra == {}
