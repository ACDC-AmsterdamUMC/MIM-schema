"""The bundled Pydantic models (mim_schema/models.py) must match the schema.

If these tests fail after a schema change, run ``python scripts/build_models.py``.
"""

from __future__ import annotations

import mim_schema.models as models


def test_models_allow_extra_fields():
    assert models.ConfiguredBaseModel.model_config.get("extra") == "allow"


def test_every_schema_class_has_a_model_with_the_same_fields(schema_view):
    missing, mismatched = [], []
    for name in schema_view.all_classes():
        model = getattr(models, name, None)
        if model is None:
            missing.append(name)
            continue
        expected = {slot.name for slot in schema_view.class_induced_slots(name)}
        actual = set(model.model_fields)
        if expected != actual:
            mismatched.append((name, sorted(expected ^ actual)))
    assert missing == [], "run scripts/build_models.py"
    assert mismatched == [], "run scripts/build_models.py"


def test_required_fields_match_the_schema(schema_view):
    mismatched = []
    for name in schema_view.all_classes():
        model = getattr(models, name)
        for slot in schema_view.class_induced_slots(name):
            if slot.designates_type:
                continue  # Pydantic gives designators a Literal default
            field = model.model_fields[slot.name]
            if bool(slot.required) != field.is_required():
                mismatched.append(f"{name}.{slot.name}")
    assert mismatched == [], "run scripts/build_models.py"
