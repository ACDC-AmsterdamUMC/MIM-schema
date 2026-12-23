#!/usr/bin/env python3
"""Create a single-file merged schema for generators using the legacy SchemaLoader.

The modular schema defines all fields as class-local ``attributes``. The legacy
SchemaLoader (used by gen-python, gen-jsonld-context, gen-shex, ...) mangles
attribute names per class, so ``slot_usage`` on an inherited attribute cannot
find its base slot ("slot_usage for undefined slot") and gen-python emits
``self.unknown_<designator>`` for inherited type designators. The generated
dataclasses then cannot instantiate any class whose type designator is
required (values, assets, protocol components).

To avoid this, the merged schema written here converts every attribute into
an equivalent top-level slot:

- the top-level slot carries the metaslot values that all classes using the
  attribute name agree on (scripts/check_schema_graph.py guarantees that
  slot_uri and range always agree);
- each class lists the slot in ``slots`` (attribute order is kept) and keeps
  any class-specific values (description, inlining, cardinality, ...) in its
  ``slot_usage``.

The legacy loader then logs "Overlapping type and slot names: curie" because
the attribute ``MIMOntologyTerm.curie`` shares its name with the LinkML type
``curie``. Slot and type names are separate namespaces, so the notice changes
nothing in the generated code (keeping ``curie`` class-local instead would move
it behind ``label`` and change the dataclass field order).

The modular schema in ``schemas/`` is unchanged; only build/mim.merged.yaml is
affected.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from linkml_runtime import SchemaView
from linkml_runtime.dumpers import yaml_dumper

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "schemas" / "mim.yaml"
OUTPUT = ROOT / "build" / "mim.merged.yaml"

# Metaslots that describe where a definition came from rather than what it means.
PROVENANCE_KEYS = {"name", "from_schema", "owner", "domain_of", "imported_from"}


def attributes_to_slots(schema: dict) -> None:
    classes = schema.get("classes") or {}
    slots = schema.get("slots") or {}

    definitions: dict[str, list[dict]] = {}
    for cls in classes.values():
        for name, attribute in (cls.get("attributes") or {}).items():
            definitions.setdefault(name, []).append(attribute)

    for name, attrs in definitions.items():
        if name in slots:
            raise ValueError(f"attribute '{name}' clashes with an existing top-level slot")
        first = attrs[0]
        common = {
            key: value
            for key, value in first.items()
            if key not in PROVENANCE_KEYS and all(other.get(key) == value for other in attrs[1:])
        }
        slot = {"name": name, **common}
        if "from_schema" in first:
            slot["from_schema"] = first["from_schema"]
        slots[name] = slot

    for class_name, cls in classes.items():
        attributes = cls.pop("attributes", None) or {}
        if not attributes:
            continue
        class_slots = cls.setdefault("slots", [])
        slot_usage = cls.setdefault("slot_usage", {})
        for name, attribute in attributes.items():
            class_slots.append(name)
            common = slots[name]
            usage = {
                key: value
                for key, value in attribute.items()
                if key not in PROVENANCE_KEYS and common.get(key) != value
            }
            if usage:
                if name in slot_usage:
                    raise ValueError(f"{class_name}: slot_usage for '{name}' already exists")
                slot_usage[name] = usage
        if not slot_usage:
            del cls["slot_usage"]

    schema["slots"] = slots


def build_merged(source: Path = SOURCE) -> dict:
    """Return the merged schema, with attributes converted to top-level slots."""
    sv = SchemaView(str(source))
    sv.merge_imports()
    schema = yaml.safe_load(yaml_dumper.dumps(sv.schema))
    attributes_to_slots(schema)
    return schema


def main() -> int:
    schema = build_merged()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        yaml.safe_dump(schema, sort_keys=False, allow_unicode=True, width=120),
        encoding="utf-8",
    )
    print(f"Wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
