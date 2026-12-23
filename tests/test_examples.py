"""The shipped HCS examples must stay valid.

Full JSON-Schema validation of the 7,084-well example runs in CI through the
``linkml-validate`` command line; here it is covered by the integrity check and
the Pydantic load.
"""

from __future__ import annotations

import pytest
import yaml
from helpers import FULL_EXAMPLE, TWO_WELL_EXAMPLE


def _load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("path", [FULL_EXAMPLE, TWO_WELL_EXAMPLE], ids=["full", "two-wells"])
def test_example_passes_strict_integrity_check(checker, path):
    assert checker.check(_load(path), "MIMHCSPackage", strict=True) == []


def test_two_well_example_validates(validate):
    assert validate(_load(TWO_WELL_EXAMPLE), "MIMHCSPackage") == []


@pytest.mark.parametrize("path", [FULL_EXAMPLE, TWO_WELL_EXAMPLE], ids=["full", "two-wells"])
def test_example_loads_into_bundled_pydantic_models(path):
    from mim_schema.models import MIMHCSPackage

    package = MIMHCSPackage.model_validate(_load(path))
    screen = package.project.investigations[0].studies[0].assays[0]
    assert type(screen).__name__ == "MIMScreen"
    assert type(screen.processes[0]).__name__ == "MIMImageAcquisition"
    assert type(screen.plates[0].wells[0].treatments[0]).__name__ == "MIMScreenTreatment"
    assert type(package.image_data_files[0]).__name__ == "MIMImageData"
    assert package.sample_characteristic_definitions
    assert package.model_extra == {}
