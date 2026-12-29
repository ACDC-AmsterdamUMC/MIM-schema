#!/usr/bin/env python3
"""Validate the MIM LinkML module graph and schema references.

Checks:
- every YAML file parses and has required top-level metadata
- schema ids and names are unique
- every import resolves and the import graph is acyclic
- every data module is reachable from schemas/mim.yaml; the meta-model
  extensions in schemas/extensions/ describe the schemas and are not imported
- class inheritance and mixin graphs are acyclic
- all is_a, mixin, and range references resolve
- class_uri and slot_uri values are unique
- an attribute name used in several classes has one slot_uri and one range
  everywhere (a JSON-LD context can map a term to only one IRI)
- every attribute has an explicit slot_uri; an IRI that MIM mints follows one
  class-neutral rule (see minted_property_name): <default_prefix>:has<Name>
  for a noun phrase (assay_category -> mim:hasAssayCategory), camelCase for a
  verb phrase (created_on -> mim:createdOn); never the bare
  <default_prefix>:<name> (gen-owl would drop the property's label and
  definitions)
- every class declares ``extra_slots: {allowed: true}`` (project policy: the
  model stays open for user-defined fields)
- every back-reference candidate (see back_reference_candidates) states
  ``must_match_embedding_parent``: true for a back-reference, which
  mim_schema.integrity checks on data, or false for a reference to another
  record (project rule: a forgotten annotation would leave it unchecked)
- the merged schema has at most one default tree root
- LinkML guidelines (https://github.com/gouttegd/linkml-guidelines):
  - 4.2: every module has mim.yaml's version; its id is the publication URI
    https://w3id.org/mim/schemas/<full version>/<module path>; its default
    prefix is the term namespace https://w3id.org/mim/v<major>/
  - 4.3: every annotation is structured: the element lists, in
    ``instantiates``, a meta-model extension class that defines the tag, and
    the value conforms to that class (range, pattern, required tags); each tag
    is defined by one extension class only, so ``--fix`` can add a missing
    ``instantiates`` entry
  - 5.4.1: every class and enum has an explicit URI; a URI in the default
    namespace drops the MIM name prefix (MIMAgent -> mim:Agent)
  - 5.4.2: only mixin classes are used as mixins, and no class inherits
    (is_a) from a mixin
  - 6.1.2: an attribute name is defined in one class or mixin only (the
    registries of the package root may repeat it)
  - 8.1: an attribute named *_reference(s) has a class range
  - CURIEs in URIs and mappings use declared prefixes
"""

from __future__ import annotations

import argparse
import glob
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml
from linkml_runtime import SchemaView

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_ROOT = str(REPO_ROOT / "schemas")
ROOT_SCHEMA = os.path.join(SCHEMA_ROOT, "mim.yaml")
EXTENSION_ROOT = os.path.join(SCHEMA_ROOT, "extensions")
REQUIRED_KEYS = ("id", "name", "prefixes", "default_prefix", "default_range")
MAPPING_KEYS = ("exact_mappings", "close_mappings", "broad_mappings", "narrow_mappings", "related_mappings")
CURIE = re.compile(r"^([A-Za-z_][A-Za-z0-9_.-]*):(\S+)$")
SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
PUBLICATION_BASE = "https://w3id.org/mim/schemas/"  # + <full version>/<module path>
TERM_BASE = "https://w3id.org/mim/"  # + v<major>/ : namespace of the schema's own terms


def is_extension(path: str) -> bool:
    return os.path.normpath(path).startswith(os.path.normpath(EXTENSION_ROOT) + os.sep)


VERB_FIRST_WORDS = {"is", "has", "must"}
PREPOSITION_LAST_WORDS = {"on", "to", "from", "by", "of", "with", "for", "in", "at"}


def minted_property_name(attribute: str) -> str:
    """Local name of the IRI MIM mints for an attribute, one rule for every attribute.

    The IRI is class-neutral, because a JSON-LD context maps an attribute name to
    one IRI in every class. A noun phrase becomes has + CamelCase, keeping the
    name's number (assay_category -> hasAssayCategory, wells -> hasWells); a name
    that is already a verb phrase is only camel-cased (created_on -> createdOn,
    is_transmission_channel -> isTransmissionChannel). The result never equals
    the bare attribute name, which gen-owl uses for the attribute's own property.
    """
    words = attribute.split("_")
    camel = "".join(word[:1].upper() + word[1:] for word in words)
    if words[0] in VERB_FIRST_WORDS or words[-1] in PREPOSITION_LAST_WORDS:
        return camel[:1].lower() + camel[1:]
    return "has" + camel


def publication_path(path: str) -> str:
    """Module path used in the publication URI: foundation/assay; a profile's index module
    (hcs/hcs.yaml) is published under its directory (profiles/bioimaging/hcs)."""
    relative = Path(os.path.relpath(path, SCHEMA_ROOT)).with_suffix("")
    if relative.parent.name == relative.name:
        relative = relative.parent
    return relative.as_posix()


def prefix_map(document: dict) -> dict[str, str]:
    prefixes = {}
    for name, value in (document.get("prefixes") or {}).items():
        prefixes[name] = value.get("prefix_reference") if isinstance(value, dict) else str(value)
    return prefixes


def expand(value: str, prefixes: dict[str, str]) -> str | None:
    """Expand a CURIE with the given prefixes; full IRIs pass through; None if undeclared."""
    if re.match(r"^[a-z][a-z0-9+.-]*://", value):
        return value
    match = CURIE.match(value)
    if not match or match.group(1) not in prefixes:
        return None
    return prefixes[match.group(1)] + match.group(2)


def load_extensions(documents: dict[str, dict]) -> dict[str, tuple[str, dict, dict]]:
    """Map the expanded URI of each meta-model extension class to (name, attributes, enums)."""
    extensions: dict[str, tuple[str, dict, dict]] = {}
    for path, document in documents.items():
        if not is_extension(path):
            continue
        prefixes = prefix_map(document)
        enums = document.get("enums") or {}
        for class_name, class_def in (document.get("classes") or {}).items():
            uri = expand(str((class_def or {}).get("class_uri") or ""), prefixes)
            if uri:
                extensions[uri] = (class_name, (class_def or {}).get("attributes") or {}, enums)
    return extensions


def tag_owners(extensions: dict[str, tuple[str, dict, dict]]) -> dict[str, list[str]]:
    """Map each annotation tag to the URIs of the extension classes that define it."""
    owners: dict[str, list[str]] = defaultdict(list)
    for uri, (_, attributes, _) in extensions.items():
        for tag in attributes:
            owners[tag].append(uri)
    return owners


def compact(uri: str, prefixes: dict[str, str], preferred: str | None) -> str:
    """Write a URI as a CURIE with one of the module's prefixes (the default prefix first), or in full."""
    names = sorted(
        (name for name, base in prefixes.items() if base and uri.startswith(base) and len(uri) > len(base)),
        key=lambda name: (name != preferred, -len(prefixes[name]), name),
    )
    return f"{names[0]}:{uri[len(prefixes[names[0]]):]}" if names else uri


def as_list(value) -> list:
    """A multivalued metaslot as a list (LinkML also accepts a single value)."""
    if value is None:
        return []
    return list(value) if isinstance(value, list) else [value]


def annotated_elements(document: dict):
    """Yield (label, element, keys) for every element of a raw module that can carry annotations;
    keys is the path of mapping keys from the document root to the element."""
    yield "schema", document, ()
    for class_name, class_def in (document.get("classes") or {}).items():
        class_def = class_def or {}
        yield f"class {class_name}", class_def, ("classes", class_name)
        for slot_name, slot_def in (class_def.get("attributes") or {}).items():
            if isinstance(slot_def, dict):
                yield f"attribute {class_name}.{slot_name}", slot_def, ("classes", class_name, "attributes", slot_name)
        for slot_name, slot_def in (class_def.get("slot_usage") or {}).items():
            if isinstance(slot_def, dict):
                yield f"slot_usage {class_name}.{slot_name}", slot_def, ("classes", class_name, "slot_usage", slot_name)
    for enum_name, enum_def in (document.get("enums") or {}).items():
        enum_def = enum_def or {}
        yield f"enum {enum_name}", enum_def, ("enums", enum_name)
        for pv_name, pv_def in (enum_def.get("permissible_values") or {}).items():
            if isinstance(pv_def, dict):
                yield f"permissible value {enum_name}.{pv_name}", pv_def, ("enums", enum_name, "permissible_values", pv_name)


def annotation_value_errors(tag: str, value, attribute: dict, enums: dict, prefixes: dict[str, str]) -> list[str]:
    slot_range = attribute.get("range") or "string"
    problems = []
    if slot_range == "boolean":
        if not isinstance(value, bool):
            problems.append(f"'{tag}' must be a YAML boolean (true/false), not {value!r}")
    elif slot_range in enums:
        values = (enums[slot_range] or {}).get("permissible_values") or {}
        if not isinstance(value, str) or value not in values:
            problems.append(f"'{tag}' value {value!r} is not one of {', '.join(values)}")
    elif slot_range in ("uriorcurie", "uri", "curie"):
        if not isinstance(value, str) or expand(value, prefixes) is None:
            problems.append(f"'{tag}' value {value!r} is not a URI or a CURIE with a declared prefix")
    elif not isinstance(value, str):
        problems.append(f"'{tag}' value {value!r} is not a string")
    pattern = attribute.get("pattern")
    if pattern and isinstance(value, str) and not re.search(pattern, value):
        problems.append(f"'{tag}' value {value!r} does not match {pattern}")
    return problems


def check_annotations(path: str, document: dict, extensions: dict, errors: list[str]) -> None:
    """Guideline 4.3: annotations are structured by meta-model extension classes."""
    prefixes = prefix_map(document)
    owners = tag_owners(extensions)
    for label, element, _ in annotated_elements(document):
        annotations = element.get("annotations") or {}
        instantiated = as_list(element.get("instantiates"))
        defined: dict[str, tuple[dict, dict]] = {}
        for entry in instantiated:
            uri = expand(str(entry), prefixes)
            if uri not in extensions:
                errors.append(f"{path}: {label} instantiates '{entry}', which is not a class of schemas/extensions/")
                continue
            class_name, attributes, enums = extensions[uri]
            for tag, attribute in attributes.items():
                attribute = attribute or {}
                defined[tag] = (attribute, enums)
                if attribute.get("required") and tag not in annotations:
                    errors.append(f"{path}: {label} instantiates {class_name} but lacks the annotation '{tag}'")
        for tag, value in annotations.items():
            value = value.get("value") if isinstance(value, dict) and "value" in value else value
            if tag not in defined:
                if len(owners.get(tag, [])) == 1:
                    curie = compact(owners[tag][0], prefixes, document.get("default_prefix"))
                    errors.append(
                        f"{path}: {label} has the annotation '{tag}' but does not list {curie} in 'instantiates' "
                        f"(guideline 4.3; scripts/check_schema_graph.py --fix adds it)"
                    )
                else:
                    errors.append(
                        f"{path}: {label} has the unstructured annotation '{tag}' (guideline 4.3: define it in a "
                        f"meta-model extension class under schemas/extensions/ and list that class in 'instantiates')"
                    )
                continue
            attribute, enums = defined[tag]
            for problem in annotation_value_errors(tag, value, attribute, enums, prefixes):
                errors.append(f"{path}: {label}: {problem}")


def node_value(node, key: str):
    """Value node of a key in a composed YAML mapping node, or None."""
    if isinstance(node, yaml.MappingNode):
        for key_node, value_node in node.value:
            if isinstance(key_node, yaml.ScalarNode) and key_node.value == key:
                return key_node, value_node
    return None


def instantiates_edit(text: str, element, curies: list[str], eol: str) -> tuple[int, int, str] | None:
    """Text edit (start, end, replacement) that adds curies to the element's 'instantiates' list,
    in the layout the file already uses; None if the layout is not one this can edit safely."""
    existing = node_value(element, "instantiates")
    if existing is None:
        # No list yet: put one just above the element's annotations, at the same indentation.
        key_node, _ = node_value(element, "annotations")
        line_start = text.rfind("\n", 0, key_node.start_mark.index) + 1
        indent = text[line_start:key_node.start_mark.index]
        if indent.strip(" "):
            return None
        block = f"{indent}instantiates:{eol}" + "".join(f"{indent}  - {curie}{eol}" for curie in curies)
        return line_start, line_start, block
    _, value = existing
    if isinstance(value, yaml.SequenceNode) and not value.flow_style and value.value:
        # Block list: add items after the last one, with its indentation and dash.
        last = value.value[-1]
        line_start = text.rfind("\n", 0, last.start_mark.index) + 1
        dash = text[line_start:last.start_mark.index]
        line_end = text.find("\n", last.end_mark.index)
        if not re.fullmatch(r" *- +", dash) or line_end == -1:
            return None
        return line_end + 1, line_end + 1, "".join(f"{dash}{curie}{eol}" for curie in curies)
    if isinstance(value, yaml.SequenceNode) and all(isinstance(item, yaml.ScalarNode) for item in value.value):
        entries = [item.value for item in value.value]
    elif isinstance(value, yaml.ScalarNode) and value.value and value.start_mark.index < value.end_mark.index:
        entries = [value.value]
    else:
        return None
    return value.start_mark.index, value.end_mark.index, "[" + ", ".join(entries + curies) + "]"


def add_missing_instantiates(path: str, document: dict, extensions: dict) -> tuple[list[str], list[str]]:
    """--fix: list in 'instantiates' the extension class of every annotation tag that one class defines.

    Edits the file in place, keeping its layout and line endings. Returns (what was added,
    elements that need a manual edit)."""
    owners = tag_owners(extensions)
    prefixes = prefix_map(document)
    with open(path, encoding="utf-8", newline="") as handle:
        text = handle.read()
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    eol = "\r\n" if "\r\n" in text else "\n"
    edits, added, manual = [], [], []
    for label, element, keys in annotated_elements(document):
        annotations = element.get("annotations")
        if not isinstance(annotations, dict):
            continue
        listed = {expand(str(entry), prefixes) for entry in as_list(element.get("instantiates"))}
        missing: list[str] = []
        for tag in annotations:
            uris = owners.get(tag, [])
            if len(uris) == 1 and uris[0] not in listed and uris[0] not in missing:
                missing.append(uris[0])
        if not missing:
            continue
        curies = [compact(uri, prefixes, document.get("default_prefix")) for uri in missing]
        node = root
        for key in keys:
            node = (node_value(node, key) or (None, None))[1]
        edit = instantiates_edit(text, node, curies, eol) if node is not None else None
        if edit is None:
            manual.append(f"{path}: {label}: add {', '.join(curies)} to 'instantiates' by hand")
            continue
        edits.append(edit)
        added.append(f"{path}: {label}: added {', '.join(curies)} to 'instantiates'")
    for start, end, replacement in sorted(edits, reverse=True):
        text = text[:start] + replacement + text[end:]
    if edits:
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
    return added, manual


def yaml_files(root: str) -> list[str]:
    return sorted(
        os.path.normpath(path)
        for path in glob.glob(os.path.join(root, "**", "*.yaml"), recursive=True)
    )


def resolve_import(source_file: str, imp: str) -> str | None:
    if imp == "linkml:types" or imp.startswith("linkml:"):
        return None
    candidate = os.path.normpath(os.path.join(os.path.dirname(source_file), imp))
    for path in (candidate, candidate + ".yaml"):
        if os.path.exists(path):
            return os.path.normpath(path)
    return None


def find_cycles(edges: dict[str, set[str]]) -> list[list[str]]:
    color: dict[str, int] = {}
    stack: list[str] = []
    cycles: list[list[str]] = []

    def dfs(node: str) -> None:
        color[node] = 1
        stack.append(node)
        for child in sorted(edges.get(node, ())):
            if child not in color:
                dfs(child)
            elif color[child] == 1:
                index = stack.index(child)
                cycles.append(stack[index:] + [child])
        stack.pop()
        color[node] = 2

    for node in sorted(edges):
        if node not in color:
            dfs(node)
    return cycles


def back_reference_candidates(sv: SchemaView) -> dict[tuple[str, str], set[str]]:
    """Map (class, attribute) to the classes that can embed the class and that the attribute can refer to.

    A class P embeds X when one of P's slots is inlined and its range is X or an ancestor of X;
    embedding follows chains (screen -> plate -> well -> treatment). An attribute of X is a candidate
    when it is a reference (a class range, not inlined) and its range, or a subclass of it, can embed
    X. In valid data an inlined slot holds objects and a reference holds an identifier, which is how
    mim_schema.integrity tells embedding from reference when it compares a back-reference with the
    record's embedding parent.
    """
    classes = sv.all_classes()
    induced = {name: sv.class_induced_slots(name) for name in classes}
    direct_embedders: dict[str, set[str]] = defaultdict(set)
    for parent, parent_slots in induced.items():
        for slot in parent_slots:
            if slot.range in classes and sv.is_inlined(slot):
                for child in sv.class_descendants(slot.range, reflexive=True):
                    direct_embedders[child].add(parent)
    candidates: dict[tuple[str, str], set[str]] = {}
    for name, own_slots in induced.items():
        embedders: set[str] = set()
        pending = [name]
        while pending:
            for parent in direct_embedders[pending.pop()]:
                if parent not in embedders:
                    embedders.add(parent)
                    pending.append(parent)
        for slot in own_slots:
            if slot.range in classes and not sv.is_inlined(slot):
                targets = set(sv.class_descendants(slot.range, reflexive=True)) & embedders
                if targets:
                    candidates[(name, slot.name)] = targets
    return candidates


def main(argv: list[str] | None = None) -> int:
    global SCHEMA_ROOT, ROOT_SCHEMA, EXTENSION_ROOT
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--schema-root",
        default=SCHEMA_ROOT,
        help="directory holding mim.yaml and the modules (default: the repository's schemas/)",
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="before checking, add to each annotated element's 'instantiates' the extension class of every "
        "annotation it carries (guideline 4.3), editing the modules in place",
    )
    args = parser.parse_args(argv)
    SCHEMA_ROOT = os.path.abspath(args.schema_root)
    ROOT_SCHEMA = os.path.join(SCHEMA_ROOT, "mim.yaml")
    EXTENSION_ROOT = os.path.join(SCHEMA_ROOT, "extensions")

    errors: list[str] = []
    warnings: list[str] = []

    files = yaml_files(SCHEMA_ROOT)
    if not files:
        print(f"No YAML schemas found under {SCHEMA_ROOT}", file=sys.stderr)
        return 1

    documents: dict[str, dict] = {}
    ids: dict[str, str] = {}
    names: dict[str, str] = {}

    for path in files:
        try:
            with open(path, encoding="utf-8") as handle:
                document = yaml.safe_load(handle) or {}
        except Exception as exc:  # noqa: BLE001 - report all parse failures
            errors.append(f"{path}: cannot parse YAML: {exc}")
            continue
        documents[path] = document

        for key in REQUIRED_KEYS:
            if not document.get(key):
                errors.append(f"{path}: missing required top-level key '{key}'")

        schema_id = document.get("id")
        schema_name = document.get("name")
        if schema_id:
            if schema_id in ids:
                errors.append(f"{path}: duplicate schema id '{schema_id}' also used by {ids[schema_id]}")
            ids[schema_id] = path
        if schema_name:
            if schema_name in names:
                errors.append(
                    f"{path}: duplicate schema name '{schema_name}' also used by {names[schema_name]}"
                )
            names[schema_name] = path

    if args.fix:
        fix_extensions = load_extensions(documents)
        for path in sorted(documents):
            if is_extension(path):
                continue
            added, manual = add_missing_instantiates(path, documents[path], fix_extensions)
            for line in added + manual:
                print(f"Fix: {line}")
            if added:
                with open(path, encoding="utf-8") as handle:
                    documents[path] = yaml.safe_load(handle) or {}

    # Import graph
    imports_out: dict[str, set[str]] = defaultdict(set)
    for path, document in documents.items():
        for imp in document.get("imports", []) or []:
            target = resolve_import(path, str(imp))
            if target is None:
                if not str(imp).startswith("linkml:"):
                    errors.append(f"{path}: unresolved import '{imp}'")
            else:
                imports_out[path].add(target)

    # Class-typed cross-references (LinkML guideline section 8.1) can make
    # otherwise well-layered modules mutually import each other. LinkML
    # handles cyclic imports; report them as warnings rather than failures.
    import_cycles = find_cycles(imports_out)
    for cycle in import_cycles:
        warnings.append("import cycle: " + " -> ".join(cycle))

    root = os.path.normpath(ROOT_SCHEMA)
    if root not in documents:
        errors.append(f"root schema not found: {ROOT_SCHEMA}")
    reachable: set[str] = set()
    stack = [root]
    while stack:
        current = stack.pop()
        if current in reachable:
            continue
        reachable.add(current)
        stack.extend(imports_out.get(current, ()))
    for path in sorted(set(files) - reachable):
        if not is_extension(path):
            errors.append(f"{path}: not reachable from {ROOT_SCHEMA}")
    for path in sorted(reachable):
        if is_extension(path):
            errors.append(f"{path}: meta-model extensions describe the schemas and must not be imported by them")

    # LinkML guidelines 4.2: the publication URI (schema id) carries the full version, and the URIs
    # of the schema's own terms carry the major version only.
    root_document = documents.get(root) or {}
    root_version = str(root_document.get("version") or "")
    version_match = SEMVER.match(root_version)
    if not version_match:
        errors.append(f"{ROOT_SCHEMA}: version '{root_version}' is not of the form MAJOR.MINOR.PATCH")
    else:
        term_namespace = f"{TERM_BASE}v{version_match.group(1)}/"
        for path, document in sorted(documents.items()):
            if str(document.get("version") or "") != root_version:
                errors.append(f"{path}: version '{document.get('version')}' differs from mim.yaml ('{root_version}')")
            expected_id = f"{PUBLICATION_BASE}{root_version}/{publication_path(path)}"
            if document.get("id") != expected_id:
                errors.append(
                    f"{path}: id '{document.get('id')}' should be '{expected_id}' "
                    "(guideline 4.2: the publication URI carries the full version)"
                )
            prefixes = prefix_map(document)
            default_prefix = document.get("default_prefix")
            if default_prefix and prefixes.get(default_prefix) != term_namespace:
                errors.append(
                    f"{path}: prefix '{default_prefix}' is '{prefixes.get(default_prefix)}', expected "
                    f"'{term_namespace}' (guideline 4.2: term URIs carry the major version only)"
                )

    # Duplicate class names across raw modules
    class_owners: dict[str, list[str]] = defaultdict(list)
    enum_owners: dict[str, list[str]] = defaultdict(list)
    for path, document in documents.items():
        for class_name in (document.get("classes") or {}):
            class_owners[class_name].append(path)
        for enum_name in (document.get("enums") or {}):
            enum_owners[enum_name].append(path)
    for class_name, owners in class_owners.items():
        if len(owners) > 1:
            errors.append(f"duplicate class '{class_name}' in: {', '.join(owners)}")
    for enum_name, owners in enum_owners.items():
        if len(owners) > 1:
            errors.append(f"duplicate enum '{enum_name}' in: {', '.join(owners)}")


    # LinkML guideline static checks
    extensions = load_extensions(documents)
    for tag, uris in sorted(tag_owners(extensions).items()):
        if len(uris) > 1:
            errors.append(
                f"annotation '{tag}' is defined by more than one meta-model extension class "
                f"({', '.join(extensions[uri][0] for uri in uris)}); a tag needs one defining class"
            )
    for path, document in documents.items():
        check_annotations(path, document, extensions, errors)
        default_prefix = document.get("default_prefix")
        if document.get("slots"):
            errors.append(f"{path}: top-level slots are discouraged by LinkML guideline 6.1")
        for class_name, class_def in (document.get("classes") or {}).items():
            if not class_name.startswith("MIM"):
                errors.append(f"{path}: class '{class_name}' is not MIM-prefixed")
            if (class_def or {}).get("mixin") and not class_name.endswith("Mixin"):
                errors.append(f"{path}: mixin '{class_name}' does not end with 'Mixin'")
            prefixes = prefix_map(document)
            elements = [(f"class {class_name}", class_def or {}, "class_uri")] + [
                (f"attribute {class_name}.{slot_name}", slot_def, "slot_uri")
                for slot_name, slot_def in ((class_def or {}).get("attributes") or {}).items()
                if isinstance(slot_def, dict)
            ]
            for label, element, uri_key in elements:
                for key in (uri_key, *MAPPING_KEYS):
                    values = element.get(key) or []
                    for value in [values] if isinstance(values, str) else values:
                        if expand(str(value), prefixes) is None:
                            errors.append(
                                f"{path}: {label}: {key} '{value}' is not a URI or a CURIE with a prefix "
                                f"declared in this module"
                            )
            class_uri = str((class_def or {}).get("class_uri") or "")
            expected_uri = f"{default_prefix}:{class_name[3:]}"
            if not class_uri:
                errors.append(f"{path}: class '{class_name}' has no explicit class_uri (guideline 5.4.1: {expected_uri})")
            elif class_uri.startswith(f"{default_prefix}:") and class_uri != expected_uri:
                errors.append(
                    f"{path}: class '{class_name}' has class_uri '{class_uri}'; in the default namespace it "
                    f"must be '{expected_uri}' (guideline 5.4.1)"
                )
            for slot_name, slot_def in (class_def or {}).get("attributes", {}).items():
                if not isinstance(slot_def, dict):
                    continue
                slot_uri = str(slot_def.get("slot_uri") or "")
                expected_slot_uri = f"{default_prefix}:{minted_property_name(slot_name)}"
                if not slot_uri:
                    errors.append(
                        f"{path}: {class_name}.{slot_name} has no explicit slot_uri "
                        f"('{expected_slot_uri}' or an external term)"
                    )
                elif slot_uri.startswith(f"{default_prefix}:") and slot_uri != expected_slot_uri:
                    errors.append(
                        f"{path}: {class_name}.{slot_name} has slot_uri '{slot_uri}'; an IRI minted by MIM "
                        f"must be '{expected_slot_uri}'"
                    )
                if slot_def.get("alias"):
                    errors.append(f"{path}: {class_name}.{slot_name} uses a slot alias")
                if (slot_def.get("annotations") or {}).get("referenced_class"):
                    errors.append(
                        f"{path}: {class_name}.{slot_name} uses referenced_class instead of a class range"
                    )
                if slot_def.get("multivalued") and slot_def.get("inlined") is True and "inlined_as_list" not in slot_def:
                    errors.append(
                        f"{path}: {class_name}.{slot_name} multivalued inlined: true without inlined_as_list"
                    )
                if not slot_def.get("multivalued") and "inlined_as_list" in slot_def:
                    errors.append(
                        f"{path}: {class_name}.{slot_name} single-valued slot should not set inlined_as_list"
                    )
                if slot_def.get("inlined") is False and "inlined_as_list" in slot_def:
                    errors.append(
                        f"{path}: {class_name}.{slot_name} inlined: false with inlined_as_list"
                    )
                if slot_def.get("designates_type") and slot_def.get("range") not in (None, "string"):
                    errors.append(
                        f"{path}: {class_name}.{slot_name} type designator must have range string"
                    )
        for enum_name, enum_def in (document.get("enums") or {}).items():
            if enum_name.endswith("Enum"):
                errors.append(f"{path}: enum '{enum_name}' has discouraged Enum suffix")
            if not enum_name.startswith("MIM"):
                errors.append(f"{path}: enum '{enum_name}' is not MIM-prefixed")
            enum_uri = str((enum_def or {}).get("enum_uri") or "")
            expected_uri = f"{default_prefix}:{enum_name[3:]}"
            if enum_uri != expected_uri and (not enum_uri or enum_uri.startswith(f"{default_prefix}:")):
                errors.append(
                    f"{path}: enum '{enum_name}' needs the explicit enum_uri '{expected_uri}' (guideline 5.4.5)"
                )
            if (enum_def or {}).get("is_a") or (enum_def or {}).get("inherits"):
                errors.append(f"{path}: enum '{enum_name}' uses enum inheritance")
            for pv_name in ((enum_def or {}).get("permissible_values") or {}):
                if not re.fullmatch(r"[A-Za-z0-9_]+", str(pv_name)):
                    errors.append(f"{path}: enum '{enum_name}' PV '{pv_name}' has special characters")

    # Resolved schema checks
    try:
        sv = SchemaView(ROOT_SCHEMA)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"{ROOT_SCHEMA}: SchemaView failed to load: {exc}")
        sv = None

    if sv is not None:
        classes = sv.all_classes()
        enums = sv.all_enums() or {}
        slots = sv.all_slots()
        types = sv.all_types() or {}

        class_edges = {
            name: ([definition.is_a] if definition.is_a else [])
            for name, definition in classes.items()
        }
        mixin_edges = {
            name: list(definition.mixins or [])
            for name, definition in classes.items()
        }
        for cycle in find_cycles(class_edges):
            errors.append("is_a cycle: " + " -> ".join(cycle))
        for cycle in find_cycles(mixin_edges):
            errors.append("mixin cycle: " + " -> ".join(cycle))

        for name, definition in classes.items():
            if definition.is_a and definition.is_a not in classes:
                errors.append(f"{name}: dangling is_a '{definition.is_a}'")
            for mixin in definition.mixins or []:
                if mixin not in classes:
                    errors.append(f"{name}: dangling mixin '{mixin}'")

        allowed_ranges = set(classes) | set(enums) | set(slots) | set(types)
        for class_name, definition in classes.items():
            for slot_name, slot in (definition.attributes or {}).items():
                if slot.range and slot.range not in allowed_ranges:
                    errors.append(
                        f"{class_name}.{slot_name}: unresolved range '{slot.range}'"
                    )
            for slot_name, usage in (definition.slot_usage or {}).items():
                if usage.range and usage.range not in allowed_ranges:
                    errors.append(
                        f"{class_name}.{slot_name} (slot_usage): unresolved range '{usage.range}'"
                    )

        class_uris = Counter(
            definition.class_uri for definition in classes.values() if definition.class_uri
        )
        for uri, count in class_uris.items():
            if count > 1:
                owners = [
                    name for name, definition in classes.items() if definition.class_uri == uri
                ]
                errors.append(f"duplicate class_uri '{uri}': {', '.join(owners)}")

        slot_uris = Counter(slot.slot_uri for slot in slots.values() if slot.slot_uri)
        for uri, count in slot_uris.items():
            if count > 1:
                owners = [name for name, slot in slots.items() if slot.slot_uri == uri]
                errors.append(f"duplicate slot_uri '{uri}': {', '.join(owners)}")

        # The same attribute name must denote the same property everywhere.
        # Otherwise generated JSON-LD contexts (one IRI per term) silently map
        # all but one of the definitions to the wrong predicate.
        attribute_uris: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
        attribute_ranges: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
        for class_name, definition in classes.items():
            for slot_name, slot in (definition.attributes or {}).items():
                attribute_uris[slot_name][str(slot.slot_uri or "")].append(class_name)
                attribute_ranges[slot_name][str(slot.range or "")].append(class_name)
        for slot_name, by_uri in sorted(attribute_uris.items()):
            if len(by_uri) > 1:
                detail = "; ".join(f"{uri or '<none>'} ({', '.join(sorted(owners))})" for uri, owners in sorted(by_uri.items()))
                errors.append(f"attribute '{slot_name}' has conflicting slot_uri values: {detail}")
        for slot_name, by_range in sorted(attribute_ranges.items()):
            if len(by_range) > 1:
                detail = "; ".join(f"{rng or '<none>'} ({', '.join(sorted(owners))})" for rng, owners in sorted(by_range.items()))
                errors.append(f"attribute '{slot_name}' has conflicting ranges: {detail}")

        # Guideline 5.4.2: mixin classes are only used as mixins.
        for class_name, definition in sorted(classes.items()):
            for mixin in definition.mixins or []:
                if mixin in classes and not classes[mixin].mixin:
                    errors.append(f"{class_name}: lists '{mixin}' in mixins, but it is not a mixin class (guideline 5.4.2)")
            parent = definition.is_a
            if parent in classes and classes[parent].mixin and not definition.mixin:
                errors.append(f"{class_name}: inherits (is_a) from the mixin '{parent}' (guideline 5.4.2)")

        # Guideline 6.1.2: an attribute reused in unrelated classes is defined
        # once, in a mixin. The registries of the package root (tree_root)
        # repeat some names on purpose: they hold the records themselves.
        local_definitions: dict[str, list[str]] = defaultdict(list)
        for class_name, definition in classes.items():
            for slot_name in definition.attributes or {}:
                local_definitions[slot_name].append(class_name)
        for slot_name, owners in sorted(local_definitions.items()):
            defining = sorted(owner for owner in owners if not classes[owner].tree_root)
            if len(defining) > 1:
                errors.append(
                    f"attribute '{slot_name}' is defined in {', '.join(defining)}; define it once, in a mixin "
                    f"used by those classes (guideline 6.1.2)"
                )

        # Guideline 8.1: references are class-typed, not identifier strings.
        for class_name, definition in sorted(classes.items()):
            for slot_name, slot in (definition.attributes or {}).items():
                slot_range = slot.range or sv.schema.default_range
                if re.search(r"_references?$", slot_name) and slot_range not in classes:
                    errors.append(
                        f"{class_name}.{slot_name}: a reference needs a class range, not '{slot_range}' "
                        f"(guideline 8.1)"
                    )

        # Project rule: a reference that can point to a record embedding this one is either a
        # back-reference (its value must be that record's id; mim_schema.integrity checks it on data
        # only when the attribute is annotated must_match_embedding_parent: true) or a reference to
        # another record (false). Each must say which, so that no back-reference goes unchecked.
        # The annotation is never forbidden: classes outside any embedding may inherit it.
        unstated: dict[tuple[str, str], tuple[set[str], set[str]]] = {}
        for (class_name, slot_name), targets in back_reference_candidates(sv).items():
            slot = sv.induced_slot(slot_name, class_name)
            if getattr(slot.annotations, "must_match_embedding_parent", None) is not None:
                continue
            defined_in = (slot.domain_of or [class_name])[0]
            users, embedders = unstated.setdefault((defined_in, slot_name), (set(), set()))
            users.add(class_name)
            embedders.update(targets)
        for (defined_in, slot_name), (users, embedders) in sorted(unstated.items()):
            errors.append(
                f"{defined_in}.{slot_name}: in {', '.join(sorted(users))} it can refer to a record that embeds "
                f"it ({', '.join(sorted(embedders))}); state must_match_embedding_parent: true (a back-reference, "
                f"checked on data) or false (a reference to another record)"
            )

        # Project policy: every class accepts additional, user-defined slots.
        for class_name, definition in sorted(classes.items()):
            extra = definition.extra_slots
            if not (extra is not None and getattr(extra, "allowed", None) is True):
                errors.append(f"{class_name}: missing 'extra_slots: {{allowed: true}}' (project policy)")

        # Project rule: every record that has an identifier can carry comments.
        for class_name, definition in sorted(classes.items()):
            if definition.mixin:
                continue
            induced = sv.class_induced_slots(class_name)
            if any(slot.identifier for slot in induced) and not any(slot.name == "comments" for slot in induced):
                errors.append(f"{class_name}: has an identifier but no comments; add MIMCommentedMixin (project rule)")

        # Project rule: a type designator is required where its class is abstract, and defaults to the
        # class where the class is concrete, so that a record of the class itself may leave it out.
        for class_name, definition in sorted(classes.items()):
            for slot_name, slot in (definition.attributes or {}).items():
                if not slot.designates_type:
                    continue
                default = f"string({class_name})"
                if definition.abstract and (not slot.required or slot.ifabsent):
                    errors.append(
                        f"{class_name}.{slot_name}: the type designator of an abstract class is required and has "
                        f"no ifabsent (project rule)"
                    )
                elif not definition.abstract and (slot.required or slot.ifabsent != default):
                    errors.append(
                        f"{class_name}.{slot_name}: the type designator of a concrete class is not required and "
                        f"defaults to the class (ifabsent: {default}) (project rule)"
                    )

        tree_roots = [name for name, definition in classes.items() if definition.tree_root]
        if len(tree_roots) > 1:
            warnings.append("multiple tree roots: " + ", ".join(tree_roots))

        def range_has_identifier(class_name: str) -> bool:
            return any(slot.identifier for slot in sv.class_induced_slots(class_name))

        induced_issues: set[str] = set()
        for class_name in classes:
            for slot in sv.class_induced_slots(class_name):
                if slot.multivalued and slot.inlined is True and slot.inlined_as_list is None:
                    induced_issues.add(
                        f"{class_name}.{slot.name}: multivalued inlined: true without inlined_as_list"
                    )
                if not slot.multivalued and slot.inlined_as_list is not None:
                    induced_issues.add(
                        f"{class_name}.{slot.name}: single-valued slot should not set inlined_as_list"
                    )
                if slot.inlined is False and slot.inlined_as_list is not None:
                    induced_issues.add(
                        f"{class_name}.{slot.name}: inlined: false with inlined_as_list"
                    )
                if (
                    slot.inlined is True
                    and slot.inlined_as_list is False
                    and slot.range in classes
                    and not range_has_identifier(slot.range)
                ):
                    induced_issues.add(
                        f"{class_name}.{slot.name}: identifier-less range "
                        f"'{slot.range}' cannot use inlined_as_list: false"
                    )
        for issue in sorted(induced_issues):
            errors.append(issue)

        print(
            f"Loaded {len(files)} files: "
            f"{len(classes)} classes, {len(enums)} enums, {len(slots)} slots"
        )
        print(
            f"Import graph: {sum(len(v) for v in imports_out.values())} edges, "
            f"{len(import_cycles)} cycles; {len(reachable)}/{len(files)} reachable"
        )

    if warnings:
        print("Warnings:")
        for warning in warnings:
            print(f"  - {warning}")

    if errors:
        print("Errors:")
        for error in errors:
            print(f"  - {error}")
        return 1

    print("Schema dependency checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
