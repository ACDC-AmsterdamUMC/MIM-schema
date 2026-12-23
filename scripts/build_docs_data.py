#!/usr/bin/env python3
"""Build the MIM documentation model from the resolved LinkML schema.

The output files consumed by ``docs/model.md`` are:

- ``docs/data/model.json`` — class tree and field summaries
- ``docs/data/details.json`` — per-field inspector details

Unlike the previous implementation, this version uses LinkML ``SchemaView`` so
imports, inheritance, mixins, and ``slot_usage`` overrides are resolved by
LinkML itself rather than by a custom YAML walker.
"""

from __future__ import annotations

import json
from pathlib import Path

from linkml_runtime import SchemaView

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "mim.yaml"
OUTPUT_DIR = ROOT / "docs" / "data"


def _schema_metadata(sv: SchemaView) -> dict[str, dict]:
    """Map schema id to its module/profile annotations."""
    metadata: dict[str, dict] = {}
    for schema in sv.schema_map.values():
        annotations = schema.annotations or {}
        def annotation_value(key: str, default: str) -> str:
            annotation = (annotations or {}).get(key)
            if annotation is None:
                return default
            return str(getattr(annotation, "value", annotation))

        metadata[str(schema.id)] = {
            "module": annotation_value("module_name", "general"),
            "profile": annotation_value("profile", "foundation"),
        }
    return metadata


def consolidate_model(sv: SchemaView) -> tuple[dict, dict]:
    """Build the model tree and field-detail map from a resolved SchemaView."""
    classes = sv.all_classes()
    enums = sv.all_enums() or {}
    schema_meta = _schema_metadata(sv)

    enum_data = {}
    for enum_name, enum in sorted(enums.items()):
        enum_data[enum_name] = {
            "name": enum_name,
            "permissible_values": list((enum.permissible_values or {}).keys()),
            "description": str(enum.description or ""),
        }

    model_tree = []
    details_map = {}
    total_fields_count = 0

    for class_name, class_def in sorted(classes.items()):
        class_meta = schema_meta.get(str(class_def.from_schema), {})
        fields = []
        induced_slots = sorted(sv.class_induced_slots(class_name), key=lambda slot: slot.name)

        for slot in induced_slots:
            field_path = f"{class_name}.{slot.name}"
            slot_range = str(slot.range or "string")
            is_enum = slot_range in enum_data
            required = bool(slot.required)
            multivalued = bool(slot.multivalued)
            inlined = bool(slot.inlined)
            declared_in = str(slot.owner or class_name)
            description = str(slot.description or "")
            slot_uri = str(slot.slot_uri or "")
            pattern = str(slot.pattern) if slot.pattern else None

            total_fields_count += 1
            fields.append(
                {
                    "path": field_path,
                    "name": str(slot.name),
                    "range": slot_range,
                    "required": required,
                    "multivalued": multivalued,
                    "inlined": inlined,
                    "declared_in": declared_in,
                    "is_enum": is_enum,
                }
            )
            details_map[field_path] = {
                "class": class_name,
                "attribute": str(slot.name),
                "description": description,
                "slot_uri": slot_uri,
                "range": slot_range,
                "required": required,
                "multivalued": multivalued,
                "inlined": inlined,
                "pattern": pattern,
                "declared_in": declared_in,
                "is_enum": is_enum,
                "enum_values": enum_data[slot_range]["permissible_values"] if is_enum else [],
            }

        model_tree.append(
            {
                "class": class_name,
                "description": str(class_def.description or ""),
                "module": class_meta.get("module", "general"),
                "profile": class_meta.get("profile", "foundation"),
                "abstract": bool(class_def.abstract),
                "is_a": str(class_def.is_a) if class_def.is_a else None,
                "mixins": [str(mixin) for mixin in (class_def.mixins or [])],
                "fields": fields,
            }
        )

    model_data = {
        "summary": {
            "classes_count": len(classes),
            "enums_count": len(enum_data),
            "total_fields": total_fields_count,
        },
        "classes": model_tree,
        "enums": enum_data,
    }
    return model_data, details_map


def build() -> None:
    """Build ``docs/data/model.json`` and ``docs/data/details.json``."""
    sv = SchemaView(str(SCHEMA_PATH))
    model_data, details_data = consolidate_model(sv)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "model.json").write_text(
        json.dumps(model_data, indent=2) + "\n",
        encoding="utf-8",
    )
    (OUTPUT_DIR / "details.json").write_text(
        json.dumps(details_data, indent=2) + "\n",
        encoding="utf-8",
    )

    summary = model_data["summary"]
    print(
        "[Schema Parser] Built docs/data/model.json "
        f"({summary['classes_count']} classes, {summary['enums_count']} enums, "
        f"{summary['total_fields']} fields) & details.json."
    )


def on_config(config, **kwargs):
    """MkDocs hook entry point called during build/serve."""
    build()
    return config


if __name__ == "__main__":
    build()
