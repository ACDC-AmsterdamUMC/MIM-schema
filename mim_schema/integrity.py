"""Instance-level integrity checks for MIM metadata packages.

``linkml-validate`` (JSON Schema) checks the shape of every object, but it
cannot check relationships *between* objects. The MIM serialization embeds the
project hierarchy and declares reusable entities once in registries that are
referenced by identifier, so these relationships must be checked separately.

Errors
    DUPLICATE_ID             one identifier is declared by two objects whose content differs
    DANGLING_REFERENCE       a reference to an identifier that no object in the package declares
    REFERENCE_TYPE           a reference to an object of a class the slot does not accept
    BACK_REFERENCE_MISMATCH  a back-reference slot (annotated ``must_match_embedding_parent``)
                             disagrees with the object it is embedded in; for a process declared
                             in a registry, with the object that references it (a process is part
                             of one assay, so a screen treatment's ``assay_reference`` must name the
                             screen of every well that references it)
    REGISTRY_PLACEMENT       a record declared outside the one registry a package keeps for it: a
                             ``MIMInstitution`` outside ``institutions`` (for example in ``agents``); in an
                             HCS package also a ``MIMImageData`` outside ``image_data_files``, or a
                             ``MIMScreenTreatment`` outside ``screen_treatments`` (for example in a screen's
                             ``processes``)
    WELL_COORDINATES         ``well_address`` disagrees with ``row_coordinate``/``column_coordinate``
    LINK_MISMATCH            a link stored in both directions disagrees: an acquisition lists an image data
                             file in ``output_data`` that names another ``acquisition``, or an image data file
                             names an acquisition whose ``output_data`` leaves it out; a well's image file names
                             an acquisition other than the well's ``image_acquisition``; a well's
                             ``sample_reference`` is not among the ``samples`` of its assay

Warnings
    DUPLICATE_ID_IDENTICAL   one identifier is declared twice with identical content. Not reported when
                             every declaration is of one class annotated ``identical_repeats_allowed``
                             (MIMExternalReference, MIMFileFormat): the same web page or file format is
                             often cited in several places, and keeps its identifier there.
    UNDECLARED_SLOT          a key the schema does not define. Every MIM class allows extra slots,
                             so this is valid data; it is reported so that typos stay visible.

With ``strict=True`` every warning is reported as an error.
"""

from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass, field, replace
from typing import Any

from linkml_runtime import SchemaView

ERROR = "error"
WARNING = "warning"
BACK_REFERENCE_ANNOTATION = "must_match_embedding_parent"
REPEATS_ANNOTATION = "identical_repeats_allowed"

_WELL_ADDRESS = re.compile(r"^([A-Za-z]+)0*([0-9]+)$")

# Records that a package declares in one registry only (see the descriptions of MIMPackage and
# MIMHCSPackage): (package class, record class, registry, what refers to the records).
_REGISTRIES = (
    ("MIMPackage", "MIMInstitution", "institutions", "affiliations, funders, projects and contributors"),
    ("MIMHCSPackage", "MIMImageData", "image_data_files", "wells and acquisition processes"),
    ("MIMHCSPackage", "MIMScreenTreatment", "screen_treatments", "wells"),
)


@dataclass(frozen=True)
class IntegrityIssue:
    """One problem found in an instance."""

    level: str
    code: str
    path: str
    message: str

    def __str__(self) -> str:
        return f"[{self.level.upper()}] {self.code} at {self.path or '/'}: {self.message}"


@dataclass(frozen=True)
class _Slot:
    name: str
    range: str
    range_is_class: bool
    multivalued: bool
    back_reference: bool


@dataclass(frozen=True)
class _Reference:
    path: str
    value: str
    slot: _Slot
    owner_class: str
    ancestors: tuple[tuple[str, str], ...]
    # ``ancestors`` plus the referencing object itself, when it has an identifier
    chain: tuple[tuple[str, str], ...] = ()


@dataclass
class _State:
    declarations: dict[str, list[tuple[str, str, dict]]] = field(default_factory=dict)
    references: list[_Reference] = field(default_factory=list)
    issues: list[IntegrityIssue] = field(default_factory=list)
    # (well, path, identified ancestors) of every well, for the checks of links stored in both directions
    wells: list[tuple[dict, str, tuple[tuple[str, str], ...]]] = field(default_factory=list)


class IntegrityChecker:
    """Schema-driven integrity checker; reuse one instance for many documents."""

    def __init__(self, schema_view: SchemaView) -> None:
        self.sv = schema_view
        self._classes = set(schema_view.all_classes())
        self._default_range = schema_view.schema.default_range or "string"
        self._slots: dict[str, dict[str, _Slot]] = {}
        self._identifier: dict[str, str | None] = {}
        self._designator: dict[str, str | None] = {}
        self._descendants: dict[str, frozenset[str]] = {}
        self._repeats_allowed: dict[str, bool] = {}

    # ------------------------------------------------------------------ schema helpers
    def descendants(self, class_name: str) -> frozenset[str]:
        if class_name not in self._descendants:
            if class_name in self._classes:
                found = frozenset(self.sv.class_descendants(class_name, reflexive=True))
            else:
                found = frozenset()
            self._descendants[class_name] = found
        return self._descendants[class_name]

    def identifier_slot(self, class_name: str) -> str | None:
        if class_name not in self._identifier:
            slot = self.sv.get_identifier_slot(class_name) if class_name in self._classes else None
            self._identifier[class_name] = slot.name if slot is not None else None
        return self._identifier[class_name]

    def identical_repeats_allowed(self, class_name: str) -> bool:
        """Whether records of the class may declare one identifier more than once with identical content.

        The nearest class of the is_a chain (the class itself first) that carries the annotation decides.
        """
        if class_name not in self._repeats_allowed:
            allowed = False
            if class_name in self._classes:
                for ancestor in self.sv.class_ancestors(class_name, mixins=False):
                    value = _annotation_value(self.sv.get_class(ancestor).annotations, REPEATS_ANNOTATION)
                    if value is not None:
                        allowed = str(value).lower() == "true"
                        break
            self._repeats_allowed[class_name] = allowed
        return self._repeats_allowed[class_name]

    def designator_slot(self, class_name: str) -> str | None:
        if class_name not in self._designator:
            self._designator[class_name] = next(
                (s.name for s in self.sv.class_induced_slots(class_name) if s.designates_type),
                None,
            )
        return self._designator[class_name]

    def slots(self, class_name: str) -> dict[str, _Slot]:
        if class_name not in self._slots:
            slots = {}
            for induced in self.sv.class_induced_slots(class_name):
                slot_range = induced.range or self._default_range
                flag = _annotation_value(induced.annotations, BACK_REFERENCE_ANNOTATION)
                slots[induced.name] = _Slot(
                    name=induced.name,
                    range=slot_range,
                    range_is_class=slot_range in self._classes,
                    multivalued=bool(induced.multivalued),
                    back_reference=str(flag).lower() == "true",
                )
            self._slots[class_name] = slots
        return self._slots[class_name]

    def resolve_class(self, obj: dict, range_class: str) -> str:
        """Return the concrete class of ``obj`` using the range's type designator."""
        designator = self.designator_slot(range_class)
        if designator:
            value = obj.get(designator)
            if isinstance(value, str):
                name = value if value in self._classes else re.split(r"[:/#]", value)[-1]
                if name in self.descendants(range_class):
                    return name
        return range_class

    # ------------------------------------------------------------------ public API
    def check(self, data: Any, target_class: str, strict: bool = False) -> list[IntegrityIssue]:
        if target_class not in self._classes:
            raise ValueError(f"Unknown target class: {target_class}")
        if not isinstance(data, dict):
            raise ValueError("The instance must be a mapping (one object of the target class).")
        state = _State()
        self._walk(data, self.resolve_class(data, target_class), "", (), state)
        issues = state.issues
        issues.extend(self._check_declarations(state))
        issues.extend(self._check_references(state))
        issues.extend(self._check_referenced_processes(state))
        issues.extend(self._check_registry_placement(state, target_class))
        issues.extend(self._check_links(state))
        if strict:
            issues = [replace(issue, level=ERROR) for issue in issues]
        return issues

    # ------------------------------------------------------------------ traversal
    def _walk(self, obj: dict, class_name: str, path: str, ancestors: tuple, state: _State) -> None:
        id_slot = self.identifier_slot(class_name)
        own_id = obj.get(id_slot) if id_slot else None
        if isinstance(own_id, str):
            state.declarations.setdefault(own_id, []).append((class_name, path, obj))
            chain = ancestors + ((class_name, own_id),)
        else:
            chain = ancestors

        if "MIMWell" in self._classes and class_name in self.descendants("MIMWell"):
            state.issues.extend(_check_well_coordinates(obj, path))
            state.wells.append((obj, path, ancestors))

        slots = self.slots(class_name)
        for key, value in obj.items():
            slot = slots.get(key)
            if slot is None:
                state.issues.append(self._undeclared(key, class_name, obj, path))
                continue
            if value is None or not slot.range_is_class:
                continue
            target_id_slot = self.identifier_slot(slot.range)
            for item_path, item in self._items(value, slot, target_id_slot, f"{path}/{key}"):
                if isinstance(item, dict):
                    self._walk(item, self.resolve_class(item, slot.range), item_path, chain, state)
                elif isinstance(item, str) and target_id_slot:
                    state.references.append(_Reference(item_path, item, slot, class_name, ancestors, chain))

    @staticmethod
    def _items(value: Any, slot: _Slot, id_slot: str | None, path: str):
        if isinstance(value, list):
            return [(f"{path}/{index}", item) for index, item in enumerate(value)]
        if slot.multivalued and isinstance(value, dict) and id_slot and id_slot not in value:
            # inlined as a dictionary keyed by identifier
            items = []
            for key, item in value.items():
                if isinstance(item, dict):
                    items.append((f"{path}/{key}", {id_slot: key, **item}))
                else:
                    items.append((f"{path}/{key}", {id_slot: key}))
            return items
        return [(path, value)]

    def _undeclared(self, key: str, class_name: str, obj: dict, path: str) -> IntegrityIssue:
        known = sorted(self.slots(class_name))
        hint = ""
        close = difflib.get_close_matches(key, known, n=1, cutoff=0.75)
        if close:
            hint = f" Did you mean '{close[0]}'?"
        else:
            designator = self.designator_slot(class_name)
            defining = sorted(
                sub for sub in self.descendants(class_name)
                if sub != class_name and key in self.slots(sub)
            )
            if defining and designator:
                hint = (
                    f" '{key}' is defined on {', '.join(defining)}; "
                    f"set {designator}: {defining[0]} to use it."
                )
        return IntegrityIssue(
            WARNING,
            "UNDECLARED_SLOT",
            f"{path}/{key}",
            f"'{key}' is not defined for {class_name} (accepted as an extra slot).{hint}",
        )

    # ------------------------------------------------------------------ cross-object checks
    def _check_declarations(self, state: _State) -> list[IntegrityIssue]:
        issues = []
        for identifier, declared in state.declarations.items():
            if len(declared) < 2:
                continue
            paths = ", ".join(path or "/" for _, path, _ in declared)
            payloads = {json.dumps(obj, sort_keys=True, default=str) for _, _, obj in declared}
            classes = {class_name for class_name, _, _ in declared}
            repeatable = len(classes) == 1 and self.identical_repeats_allowed(declared[0][0])
            if len(payloads) == 1:
                if repeatable:
                    continue
                issues.append(IntegrityIssue(
                    WARNING, "DUPLICATE_ID_IDENTICAL", declared[1][1],
                    f"'{identifier}' is declared {len(declared)} times with identical content ({paths}); "
                    "declare it once and reference it by id.",
                ))
            else:
                hint = f" A {declared[0][0]} may be repeated only with identical content." if repeatable else ""
                issues.append(IntegrityIssue(
                    ERROR, "DUPLICATE_ID", declared[1][1],
                    f"'{identifier}' is declared {len(declared)} times with different content ({paths}).{hint}",
                ))
        return issues

    def _check_references(self, state: _State) -> list[IntegrityIssue]:
        issues = []
        for ref in state.references:
            allowed = self.descendants(ref.slot.range)
            declared = state.declarations.get(ref.value)
            if not declared:
                issues.append(IntegrityIssue(
                    ERROR, "DANGLING_REFERENCE", ref.path,
                    f"'{ref.value}' is referenced by {ref.owner_class}.{ref.slot.name} "
                    f"but no {ref.slot.range} with that id is declared in the package.",
                ))
            else:
                classes = sorted({cls for cls, _, _ in declared})
                if not any(cls in allowed for cls in classes):
                    issues.append(IntegrityIssue(
                        ERROR, "REFERENCE_TYPE", ref.path,
                        f"'{ref.value}' is a {', '.join(classes)} but {ref.owner_class}.{ref.slot.name} "
                        f"expects {ref.slot.range}.",
                    ))
            if ref.slot.back_reference:
                parent = next(
                    (parent_id for parent_class, parent_id in reversed(ref.ancestors) if parent_class in allowed),
                    None,
                )
                if parent is not None and parent != ref.value:
                    issues.append(IntegrityIssue(
                        ERROR, "BACK_REFERENCE_MISMATCH", ref.path,
                        f"{ref.owner_class}.{ref.slot.name} is '{ref.value}' but the object is embedded "
                        f"in {ref.slot.range} '{parent}'.",
                    ))
        return issues

    def _check_referenced_processes(self, state: _State) -> list[IntegrityIssue]:
        """A process is part of one assay, also when it is declared once in a registry and referenced by id.

        For each reference to a process, every back-reference of the process (such as ``assay_reference``) must
        equal the referencing object's nearest embedding parent of the back-reference's range. Research assets
        (protocols, data files) may be shared between assays, so references to them are not checked.
        """
        if "MIMProcess" not in self._classes:
            return []
        processes = self.descendants("MIMProcess")
        issues = []
        for ref in state.references:
            declared = next(
                ((cls, obj) for cls, _, obj in state.declarations.get(ref.value, []) if cls in processes), None
            )
            if declared is None:
                continue
            process_class, process = declared
            for slot in self.slots(process_class).values():
                value = process.get(slot.name)
                if not slot.back_reference or not isinstance(value, str):
                    continue
                allowed = self.descendants(slot.range)
                parent = next((pid for pcls, pid in reversed(ref.chain) if pcls in allowed), None)
                if parent is not None and parent != value:
                    issues.append(IntegrityIssue(
                        ERROR, "BACK_REFERENCE_MISMATCH", ref.path,
                        f"{ref.owner_class}.{ref.slot.name} references {process_class} '{ref.value}', whose "
                        f"{slot.name} is '{value}', from inside {slot.range} '{parent}'.",
                    ))
        return issues

    def _check_registry_placement(self, state: _State, target_class: str) -> list[IntegrityIssue]:
        """A package declares institutions in institutions; an HCS package also keeps MIMImageData in
        image_data_files and MIMScreenTreatment in screen_treatments (see _REGISTRIES)."""
        issues = []
        for package_class, record_class, registry, referrers in _REGISTRIES:
            if package_class not in self._classes or record_class not in self._classes:
                continue
            if target_class not in self.descendants(package_class):
                continue
            record_classes = self.descendants(record_class)
            for identifier, declared in state.declarations.items():
                for class_name, path, _ in declared:
                    if class_name in record_classes and not path.startswith(f"/{registry}/"):
                        issues.append(IntegrityIssue(
                            ERROR, "REGISTRY_PLACEMENT", path,
                            f"{record_class} '{identifier}' is declared at {path}; a {package_class} declares it "
                            f"in {registry}, and {referrers} reference it by id.",
                        ))
        return issues


    def _check_links(self, state: _State) -> list[IntegrityIssue]:
        """Links that are stored in both directions must agree where both are given.

        An acquisition's ``output_data`` and the ``acquisition`` of each image data file; a well's
        ``image_acquisition`` and the ``acquisition`` of each of its ``image_files``; a well's
        ``sample_reference`` and the ``samples`` of the assay it is in. A side that is left out is not checked.
        """
        names = ("MIMProcess", "MIMDataFile", "MIMImageData", "MIMAssay")
        if any(name not in self._classes for name in names):
            return []
        processes, data_files, images, assays = (self.descendants(name) for name in names)

        def declared(identifier: str | None, classes: frozenset[str]) -> dict | None:
            return next((obj for cls, _, obj in state.declarations.get(identifier or "", []) if cls in classes), None)

        issues = []
        for identifier, records in state.declarations.items():
            for class_name, path, obj in records:
                if class_name in processes:
                    for index, data_id in enumerate(_ids(obj.get("output_data"))):
                        acquisition = _id((declared(data_id, images) or {}).get("acquisition"))
                        if acquisition and acquisition != identifier:
                            issues.append(IntegrityIssue(
                                ERROR, "LINK_MISMATCH", f"{path}/output_data/{index}",
                                f"{class_name} '{identifier}' lists '{data_id}' in output_data, but that image data "
                                f"names '{acquisition}' as its acquisition.",
                            ))
                elif class_name in images:
                    acquisition = _id(obj.get("acquisition"))
                    outputs = _ids((declared(acquisition, processes) or {}).get("output_data"))
                    if outputs and identifier not in outputs:
                        issues.append(IntegrityIssue(
                            ERROR, "LINK_MISMATCH", f"{path}/acquisition",
                            f"{class_name} '{identifier}' names '{acquisition}' as its acquisition, but the "
                            "acquisition's output_data does not list it.",
                        ))
        for well, path, ancestors in state.wells:
            acquisition = _id(well.get("image_acquisition"))
            if acquisition:
                for index, file_id in enumerate(_ids(well.get("image_files"))):
                    file_acquisition = _id((declared(file_id, data_files) or {}).get("acquisition"))
                    if file_acquisition and file_acquisition != acquisition:
                        issues.append(IntegrityIssue(
                            ERROR, "LINK_MISMATCH", f"{path}/image_files/{index}",
                            f"The well's image_acquisition is '{acquisition}', but its image file '{file_id}' "
                            f"names '{file_acquisition}' as its acquisition.",
                        ))
            sample = _id(well.get("sample_reference"))
            assay_id = next((pid for pcls, pid in reversed(ancestors) if pcls in assays), None)
            samples = _ids((declared(assay_id, assays) or {}).get("samples"))
            if sample and samples and sample not in samples:
                issues.append(IntegrityIssue(
                    ERROR, "LINK_MISMATCH", f"{path}/sample_reference",
                    f"The well's sample '{sample}' is not among the samples of its assay '{assay_id}'.",
                ))
        return issues


def _id(value: Any) -> str | None:
    """The identifier of a reference: the string itself, or the id of an inlined record."""
    if isinstance(value, dict):
        value = value.get("id")
    return value if isinstance(value, str) and value else None


def _ids(value: Any) -> list[str]:
    """The identifiers of a reference or a list of references."""
    items = value if isinstance(value, list) else [value]
    return [identifier for identifier in (_id(item) for item in items) if identifier]


def _annotation_value(annotations: Any, tag: str) -> Any:
    """Read an annotation value from a dict or a JsonObj (induced slots use the latter)."""
    if not annotations:
        return None
    if isinstance(annotations, dict):
        annotation = annotations.get(tag)
    else:
        annotation = getattr(annotations, tag, None)
    return getattr(annotation, "value", annotation)


def _check_well_coordinates(obj: dict, path: str) -> list[IntegrityIssue]:
    address = obj.get("well_address")
    if not isinstance(address, str):
        return []
    match = _WELL_ADDRESS.match(address)
    if not match:
        return []  # the schema pattern on well_address reports malformed addresses
    row = obj.get("row_coordinate")
    column = obj.get("column_coordinate")
    problems = []
    if isinstance(row, str) and row and row.upper() != match.group(1).upper():
        problems.append(f"row_coordinate '{row}'")
    if isinstance(column, int) and not isinstance(column, bool) and column != int(match.group(2)):
        problems.append(f"column_coordinate {column}")
    if not problems:
        return []
    return [IntegrityIssue(
        ERROR, "WELL_COORDINATES", path,
        f"well_address '{address}' disagrees with {' and '.join(problems)}.",
    )]


def summarize(issues: list[IntegrityIssue]) -> tuple[int, int]:
    """Return (error_count, warning_count)."""
    errors = sum(1 for issue in issues if issue.level == ERROR)
    return errors, len(issues) - errors
