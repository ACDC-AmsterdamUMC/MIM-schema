"""Project policy: every MIM class accepts additional, user-defined slots."""

from __future__ import annotations

import json

from helpers import SCHEMA

EXTRA = {"lab_notebook_page": "p. 12"}


def nested_package_with_extras() -> dict:
    well = {
        "id": "ex:well",
        "well_address": "A01",
        **EXTRA,
        "treatments": ["ex:treatment"],
    }
    treatment = {
        "id": "ex:treatment",
        **EXTRA,
        "dose": {"value_type": "MIMQuantityValue", "numeric_value": 1.0, **EXTRA},
    }
    screen = {
        "id": "ex:screen",
        "assay_category": "MIMScreen",
        **EXTRA,
        "plates": [{"id": "ex:plate", **EXTRA, "wells": [well]}],
    }
    study = {
        "id": "ex:study",
        **EXTRA,
        "study_type": {"curie": "EFO:0007550", "label": "high content screen", **EXTRA},
        "assays": [screen],
    }
    return {
        "id": "ex:pkg",
        **EXTRA,
        "project": {"id": "ex:project", **EXTRA, "investigations": [{"id": "ex:inv", **EXTRA, "studies": [study]}]},
        "agents": [{"id": "ex:alice", "agent_type": "MIMPerson", **EXTRA}],
        "screen_treatments": [treatment],
    }


def test_every_class_declares_extra_slots(schema_view):
    missing = [
        name
        for name, cls in schema_view.all_classes().items()
        if not (cls.extra_slots is not None and cls.extra_slots.allowed is True)
    ]
    assert missing == []


def test_linkml_validate_accepts_extra_slots_at_every_level(validate):
    assert validate(nested_package_with_extras(), "MIMHCSPackage") == []


def test_json_schema_leaves_every_object_open():
    from linkml.generators.jsonschemagen import JsonSchemaGenerator

    generated = json.loads(JsonSchemaGenerator(str(SCHEMA), top_class="MIMHCSPackage").serialize())
    closed = [
        name
        for name, definition in generated["$defs"].items()
        if definition.get("type") == "object" and definition.get("additionalProperties") is not True
    ]
    assert closed == []


def test_bundled_pydantic_models_keep_extra_fields():
    from mim_schema.models import MIMHCSPackage

    package = MIMHCSPackage.model_validate(nested_package_with_extras())
    assert package.model_extra == EXTRA
    assert package.project.model_extra == EXTRA
    screen = package.project.investigations[0].studies[0].assays[0]
    assert type(screen).__name__ == "MIMScreen"
    assert screen.model_extra == EXTRA
    assert screen.plates[0].wells[0].model_extra == EXTRA
    assert package.screen_treatments[0].dose.model_extra == EXTRA
