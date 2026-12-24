#!/usr/bin/env python3
"""Generate multiple Excel views of a MIMHCSPackage YAML instance.

Views produced:
- *_MIHCSME_view.xlsx          MIHCSME-style key/value sheets + flat AssayConditions + Reagents + Registries
- *_flat_view.xlsx             Metadata + AssayConditions + OntologyTerms
- *_registries_view.xlsx       Metadata + AssayConditions + Registries + OntologyTerms
- *_EAV_view.xlsx              One long entity-attribute-value sheet
- *_RDF_triples_view.xlsx      Subject-predicate-object triple table
- *_JSON_payload_view.xlsx     Entity JSON payloads + well/treatment JSON table
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import openpyxl
import yaml
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

# Reuse the normalized sheet writer/helpers from the main exporter.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_mim_to_excel import add_sheet, ids, label, resolve_definition, term_id, value  # noqa: E402


def collect(data: dict) -> dict:
    project = data.get("project", {}) or {}
    investigations = project.get("investigations", []) or []
    studies = []
    screens = []
    acquisitions = []
    plates = []
    wells = []
    treatments = []  # one entry per (well, treatment); wells reference the screen_treatments registry
    screen_treatments = data.get("screen_treatments", []) or []
    treatment_by_id = {item.get("id", ""): item for item in screen_treatments if isinstance(item, dict)}
    for investigation in investigations:
        for study in investigation.get("studies", []) or []:
            studies.append((investigation, study))
            for screen in study.get("assays", []) or []:
                screens.append((investigation, study, screen))
                for process in screen.get("processes", []) or []:
                    acquisitions.append((screen, process))
                for plate in screen.get("plates", []) or []:
                    plates.append((investigation, study, screen, plate))
                    for well in plate.get("wells", []) or []:
                        wells.append((investigation, study, screen, plate, well))
                        for item in well.get("treatments", []) or []:
                            treatment = treatment_by_id.get(item, {"id": item}) if isinstance(item, str) else item
                            treatments.append((investigation, study, screen, plate, well, treatment))
    channels = []
    for image_data in data.get("image_data_files", []) or []:
        for channel in image_data.get("channels", []) or []:
            channels.append((image_data, channel))
    return {
        "project": project,
        "investigations": investigations,
        "studies": studies,
        "screens": screens,
        "acquisitions": acquisitions,
        "plates": plates,
        "wells": wells,
        "treatments": treatments,
        "screen_treatments": screen_treatments,
        "channels": channels,
        "agents": data.get("agents", []) or [],
        "institutions": data.get("institutions", []) or [],
        "protocols": data.get("protocols", []) or [],
        "samples": data.get("samples", []) or [],
        "characteristic_definitions": data.get("sample_characteristic_definitions", []) or [],
        "organisms": data.get("organisms", []) or [],
        "data_files": data.get("data_files", []) or [],
        "image_data_files": data.get("image_data_files", []) or [],
        "imaging_instruments": data.get("imaging_instruments", []) or [],
        "libraries": data.get("screening_libraries", []) or [],
        "reagents": data.get("screening_reagents", []) or [],
        "profile_metadata": data.get("profile_specific_metadata", []) or [],
    }


def flatten_kv(rows, section: str, group: str, obj, prefix: str, exclude=()) -> None:
    if not isinstance(obj, dict):
        return
    for key, val in obj.items():
        if key in exclude:
            continue
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(val, dict):
            flatten_kv(rows, section, group, val, path)
        elif isinstance(val, list):
            if all(not isinstance(item, (dict, list)) for item in val):
                rows.append([section, group, key, ids(val), path])
            elif all(isinstance(item, dict) and item.get("id") for item in val):
                rows.append([section, group, key, ids([item.get("id") for item in val]), path])
            else:
                rows.append([section, group, key, value(val), path])
        else:
            rows.append([section, group, key, value(val), path])


def metadata_rows(collected: dict, data: dict) -> list[list]:
    rows = []
    package = data
    flatten_kv(
        rows,
        "Package",
        package.get("id", "package"),
        package,
        "",
        exclude={
            "project", "agents", "institutions", "protocols", "samples",
            "sample_characteristic_definitions", "organisms",
            "data_files", "documents", "models", "presentations", "workflows",
            "ontology_sources", "factors", "publications", "funding", "licenses",
            "profile_specific_metadata", "imaging_instruments", "image_data_files",
            "screening_libraries", "screening_reagents", "screen_treatments",
        },
    )
    flatten_kv(rows, "Project", collected["project"].get("id", "project"), collected["project"], "project", exclude={"investigations"})
    for investigation in collected["investigations"]:
        flatten_kv(rows, "Investigation", investigation.get("id", "investigation"), investigation, "project.investigations", exclude={"studies"})
    for agent in collected["agents"]:
        flatten_kv(rows, "Agent", agent.get("id", "agent"), agent, "agents")
    for institution in collected["institutions"]:
        flatten_kv(rows, "Institution", institution.get("id", "institution"), institution, "institutions")
    for item in collected["profile_metadata"]:
        flatten_kv(rows, "ProfileMetadata", item.get("id", "profile"), item, "profile_specific_metadata")

    for _, study in collected["studies"]:
        flatten_kv(rows, "Study", study.get("id", "study"), study, "project.investigations.studies", exclude={"assays"})
    definitions_by_id = {
        item.get("id", ""): item for item in collected["characteristic_definitions"] if isinstance(item, dict)
    }
    for sample in collected["samples"]:
        flatten_kv(rows, "Sample", sample.get("id", "sample"), sample, "samples", exclude={"characteristics"})
        for characteristic in sample.get("characteristics", []) or []:
            definition = resolve_definition(characteristic, definitions_by_id)
            assigned = characteristic.get("assigned_value", {}) or {}
            unit = assigned.get("unit", {}) or {}
            char_value = assigned.get("text_value")
            if char_value is None:
                char_value = assigned.get("numeric_value", "")
            rows.append(
                [
                    "SampleCharacteristic",
                    sample.get("id", ""),
                    definition.get("title", definition.get("id", "characteristic")),
                    f"{char_value} {label(unit)}".strip(),
                    f"samples.characteristics.{definition.get('id', '')}",
                ]
            )
    for organism in collected["organisms"]:
        flatten_kv(rows, "Organism", organism.get("id", "organism"), organism, "organisms")
    for library in collected["libraries"]:
        flatten_kv(rows, "Library", library.get("id", "library"), library, "screening_libraries")
    for data_file in collected["data_files"]:
        flatten_kv(rows, "DataFile", data_file.get("id", "datafile"), data_file, "data_files")
    for protocol in collected["protocols"]:
        flatten_kv(rows, "Protocol", protocol.get("id", "protocol"), protocol, "protocols")

    for _, _, screen in collected["screens"]:
        flatten_kv(rows, "Screen", screen.get("id", "screen"), screen, "project.investigations.studies.assays", exclude={"plates", "processes"})
    for _, process in collected["acquisitions"]:
        flatten_kv(rows, "ImageAcquisition", process.get("id", "acquisition"), process, "screen.processes")
    for image_data in collected["image_data_files"]:
        flatten_kv(rows, "ImageData", image_data.get("id", "imagedata"), image_data, "image_data_files", exclude={"channels"})
    for _, channel in collected["channels"]:
        flatten_kv(rows, "Channel", channel.get("id", "channel"), channel, "image_data_files.channels")
    for instrument in collected["imaging_instruments"]:
        flatten_kv(rows, "ImagingInstrument", instrument.get("id", "instrument"), instrument, "imaging_instruments")
    return rows


def assay_condition_table(collected: dict) -> tuple[list[str], list[list]]:
    headers = [
        "ScreenID", "PlateID", "Plate", "PlateType", "PlateFormat", "PlateManufacturer",
        "PlateCatalogNumber", "WellID", "Well", "Row", "Column", "ReplicateID",
        "SampleID", "CellLine", "ImageAcquisitionID", "TreatmentID", "Treatment",
        "ReagentID", "ReagentModalityCurie", "ReagentModalityLabel", "Dose", "DoseUnitCurie",
        "DoseUnitLabel", "Duration", "DurationUnitID", "DurationUnitLabel", "Remarks",
    ]
    reagent_by_id = {reagent.get("id", ""): reagent for reagent in collected["reagents"]}
    sample_title = {sample.get("id", ""): sample.get("title", "") for sample in collected["samples"]}
    rows = []
    for _, _, screen, plate, well, treatment in collected["treatments"]:
        dose = treatment.get("dose", {}) if isinstance(treatment.get("dose"), dict) else {}
        duration = treatment.get("duration", {}) if isinstance(treatment.get("duration"), dict) else {}
        reagent = reagent_by_id.get(treatment.get("reagent", ""), {})
        modality = reagent.get("reagent_modality", {}) if isinstance(reagent.get("reagent_modality"), dict) else {}
        rows.append(
            [
                screen.get("id", ""),
                plate.get("id", ""),
                plate.get("title", ""),
                plate.get("plate_type", ""),
                plate.get("plate_format", ""),
                plate.get("manufacturer", ""),
                plate.get("catalog_number", ""),
                well.get("id", ""),
                well.get("well_address", ""),
                well.get("row_coordinate", ""),
                well.get("column_coordinate", ""),
                well.get("replicate_id", ""),
                well.get("sample_reference", ""),
                sample_title.get(well.get("sample_reference", ""), well.get("sample_reference", "")),
                well.get("image_acquisition", ""),
                treatment.get("id", ""),
                treatment.get("title", ""),
                treatment.get("reagent", ""),
                term_id(modality),
                label(modality),
                dose.get("numeric_value", ""),
                term_id(dose.get("unit")),
                label(dose.get("unit")),
                duration.get("numeric_value", ""),
                term_id(duration.get("unit")),
                label(duration.get("unit")),
                ids(well.get("comments", [])),
            ]
        )
    return headers, rows


def ontology_terms(data: dict) -> tuple[list[str], list[list]]:
    counts = Counter()
    labels = {}
    def walk(obj):
        if isinstance(obj, dict):
            if isinstance(obj.get("curie"), str) and "label" in obj:
                ident = obj["curie"]
                counts[(ident, str(obj.get("label", "")))] += 1
            for val in obj.values():
                walk(val)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)
    walk(data)
    rows = [[ident, lbl, count] for (ident, lbl), count in sorted(counts.items())]
    return ["Curie", "Label", "OccurrenceCount"], rows


def registry_rows(collected: dict, data: dict) -> tuple[list[str], list[list]]:
    rows = []

    def add(entity_type: str, item: dict):
        if not isinstance(item, dict):
            return
        rows.append(
            [
                entity_type,
                item.get("id", ""),
                item.get("title", ""),
                json.dumps(item, ensure_ascii=False),
            ]
        )

    for agent in collected["agents"]:
        add("MIMAgent", agent)
    for institution in collected["institutions"]:
        add("MIMInstitution", institution)
    for protocol in collected["protocols"]:
        add("MIMProtocol", protocol)
    for sample in collected["samples"]:
        add("MIMSample", sample)
    for definition in collected["characteristic_definitions"]:
        add("MIMSampleCharacteristicDefinition", definition)
    for organism in collected["organisms"]:
        add("MIMOrganism", organism)
    for library in collected["libraries"]:
        add("MIMScreeningLibrary", library)
    for data_file in collected["data_files"]:
        add("MIMDataFile", data_file)
    for image_data in collected["image_data_files"]:
        add("MIMImageData", image_data)
    for _, acquisition in collected["acquisitions"]:
        add("MIMImageAcquisition", acquisition)
    for _, channel in collected["channels"]:
        add("MIMImagingChannel", channel)
    for instrument in collected["imaging_instruments"]:
        add("MIMImagingInstrument", instrument)
    for reagent in collected["reagents"]:
        add("MIMScreeningReagent", reagent)
    for treatment in collected["screen_treatments"]:
        add("MIMScreenTreatment", treatment)
    for metadata in collected["profile_metadata"]:
        add("MIMProfileSpecificMetadata", metadata)
    return ["EntityType", "ID", "Title", "AttributesJSON"], rows


def eav_rows(metadata: list[list], condition_headers: list[str], conditions: list[list]) -> tuple[list[str], list[list]]:
    rows = []
    for section, group, key, val, path in metadata:
        rows.append([group, section, key, val, type(val).__name__, "", path])
    for condition in conditions:
        screen_id, plate_id, plate, *rest = condition
        # condition order matches assay_condition_table headers
        mapping = dict(zip(condition_headers, condition))
        entity_id = mapping.get("WellID", "") or mapping.get("TreatmentID", "")
        for field, val in mapping.items():
            if val in ("", None):
                continue
            rows.append(
                [
                    entity_id,
                    "MIMWell",
                    field,
                    val,
                    type(val).__name__,
                    "",
                    f"AssayConditions.{mapping.get('Plate', '')}/{mapping.get('Well', '')}",
                ]
            )
    return ["EntityID", "EntityType", "FieldName", "Value", "ValueType", "Unit", "SourcePath"], rows


def rdf_rows(data: dict) -> tuple[list[str], list[list]]:
    rows = []
    seen_subjects = set()

    def datatype(val):
        if isinstance(val, bool):
            return "xsd:boolean"
        if isinstance(val, int):
            return "xsd:integer"
        if isinstance(val, float):
            return "xsd:decimal"
        return "xsd:string"

    def emit(subject: str, predicate: str, obj, path: str):
        rows.append([subject, predicate, value(obj), datatype(obj), path])

    def walk(obj, subject: str, prefix: str, path: str, root=False):
        if not isinstance(obj, dict):
            return
        # Dicts with an id are entities; other dicts are composite fields.
        if not root and isinstance(obj.get("id"), str):
            entity_id = obj["id"]
            # Link is emitted by the parent; here only expand once.
            if entity_id in seen_subjects:
                return
            seen_subjects.add(entity_id)
            subject = entity_id
        for key, val in obj.items():
            if key == "id" and not root:
                continue
            field_path = f"{path}.{key}" if path else key
            predicate = f"mim:{prefix + '.' if prefix else ''}{key}"
            if isinstance(val, dict):
                if isinstance(val.get("id"), str):
                    emit(subject, predicate, val["id"], field_path)
                    walk(val, val["id"], "", field_path)
                else:
                    walk(val, subject, f"{prefix + '.' if prefix else ''}{key}", field_path)
            elif isinstance(val, list):
                for index, item in enumerate(val):
                    item_path = f"{field_path}[{index}]"
                    if isinstance(item, dict):
                        if isinstance(item.get("id"), str):
                            emit(subject, predicate, item["id"], item_path)
                            walk(item, item["id"], "", item_path)
                        else:
                            walk(item, subject, f"{prefix + '.' if prefix else ''}{key}", item_path)
                    else:
                        emit(subject, predicate, item, item_path)
            else:
                emit(subject, predicate, val, field_path)

    root_id = data.get("id", "_:package")
    seen_subjects.add(root_id)
    walk(data, root_id, "", "", root=True)
    return ["Subject", "Predicate", "Object", "ObjectDatatype", "SourcePath"], rows


def json_entities(collected: dict, data: dict) -> tuple[list[str], list[list]]:
    def copy_without(obj: dict, keys) -> dict:
        return {k: v for k, v in (obj or {}).items() if k not in keys}

    rows = []
    package_summary = copy_without(
        data,
        {
            "project", "agents", "institutions", "protocols", "samples",
            "sample_characteristic_definitions", "organisms",
            "data_files", "documents", "models", "presentations", "workflows",
            "ontology_sources", "factors", "publications", "funding", "licenses",
            "profile_specific_metadata", "imaging_instruments", "image_data_files",
            "screening_libraries", "screening_reagents", "screen_treatments",
        },
    )
    rows.append(["MIMHCSPackage", package_summary.get("id", ""), json.dumps(package_summary, ensure_ascii=False)])
    project_summary = copy_without(collected["project"], {"investigations"})
    rows.append(["MIMProject", project_summary.get("id", ""), json.dumps(project_summary, ensure_ascii=False)])
    for investigation in collected["investigations"]:
        obj = copy_without(investigation, {"studies"})
        rows.append(["MIMInvestigation", obj.get("id", ""), json.dumps(obj, ensure_ascii=False)])
    for _, study in collected["studies"]:
        obj = copy_without(study, {"assays"})
        rows.append(["MIMStudy", obj.get("id", ""), json.dumps(obj, ensure_ascii=False)])
    for _, _, screen in collected["screens"]:
        obj = copy_without(screen, {"plates"})
        rows.append(["MIMScreen", obj.get("id", ""), json.dumps(obj, ensure_ascii=False)])
    for _, _, _, plate in collected["plates"]:
        obj = copy_without(plate, {"wells"})
        rows.append(["MIMPlate", obj.get("id", ""), json.dumps(obj, ensure_ascii=False)])
    for entity_type, key in [
        ("MIMAgent", "agents"), ("MIMInstitution", "institutions"), ("MIMProtocol", "protocols"),
        ("MIMSample", "samples"), ("MIMSampleCharacteristicDefinition", "characteristic_definitions"),
        ("MIMOrganism", "organisms"), ("MIMScreeningLibrary", "libraries"),
        ("MIMDataFile", "data_files"), ("MIMImageData", "image_data_files"),
        ("MIMImagingInstrument", "imaging_instruments"), ("MIMScreeningReagent", "reagents"),
        ("MIMScreenTreatment", "screen_treatments"), ("MIMProfileSpecificMetadata", "profile_metadata"),
    ]:
        for item in collected[key]:
            rows.append([entity_type, item.get("id", ""), json.dumps(item, ensure_ascii=False)])
    for _, acquisition in collected["acquisitions"]:
        rows.append(["MIMImageAcquisition", acquisition.get("id", ""), json.dumps(acquisition, ensure_ascii=False)])
    for _, channel in collected["channels"]:
        rows.append(["MIMImagingChannel", channel.get("id", ""), json.dumps(channel, ensure_ascii=False)])
    return ["EntityType", "ID", "AttributesJSON"], rows


def json_condition_rows(collected: dict) -> tuple[list[str], list[list]]:
    rows = []
    for _, _, screen, plate, well, treatment in collected["treatments"]:
        well_summary = {k: v for k, v in well.items() if k != "treatments"}
        rows.append(
            [
                screen.get("id", ""),
                plate.get("id", ""),
                plate.get("title", ""),
                well.get("id", ""),
                well.get("well_address", ""),
                treatment.get("id", ""),
                treatment.get("title", ""),
                json.dumps(well_summary, ensure_ascii=False),
                json.dumps(treatment, ensure_ascii=False),
            ]
        )
    return [
        "ScreenID", "PlateID", "Plate", "WellID", "Well", "TreatmentID",
        "Treatment", "WellJSON", "TreatmentJSON",
    ], rows


def write_workbook(path: Path, sheets: list[tuple[str, list[str], list[list]]]) -> None:
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for title, headers, rows in sheets:
        add_sheet(workbook, title, headers, rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    print(f"Wrote {path} ({len(sheets)} sheets)")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output_prefix", type=str, help="Path prefix, without .xlsx")
    args = parser.parse_args()

    data = yaml.safe_load(args.input.read_text(encoding="utf-8"))
    collected = collect(data)
    metadata = metadata_rows(collected, data)
    condition_headers, conditions = assay_condition_table(collected)
    term_headers, terms = ontology_terms(data)
    registry_headers, registries = registry_rows(collected, data)
    eav_headers, eav = eav_rows(metadata, condition_headers, conditions)
    triple_headers, triples = rdf_rows(data)
    entity_headers, entities = json_entities(collected, data)
    json_headers, json_conditions = json_condition_rows(collected)

    meta_headers = ["Section", "Group", "Key", "Value", "MIM_path"]

    # A. MIHCSME-style view
    investigation_rows = [row for row in metadata if row[0] in {"Package", "Project", "Investigation", "Agent", "Institution", "ProfileMetadata"}]
    study_rows = [row for row in metadata if row[0] in {"Study", "Sample", "SampleCharacteristic", "Organism", "Library", "DataFile", "Protocol"}]
    assay_rows = [row for row in metadata if row[0] in {"Screen", "ImageAcquisition", "ImageData", "Channel", "ImagingInstrument"}]
    reagent_headers = ["ReagentID", "ComponentType", "Title", "ReagentModalityCurie", "ReagentModalityLabel"]
    reagent_rows = [
        [
            r.get("id", ""), r.get("component_type", ""), r.get("title", ""),
            term_id(r.get("reagent_modality")), label(r.get("reagent_modality")),
        ]
        for r in collected["reagents"]
    ]
    write_workbook(
        Path(f"{args.output_prefix}_MIHCSME_view.xlsx"),
        [
            ("InvestigationInformation", ["Section", "Group", "Key", "Value", "MIM_path"], investigation_rows),
            ("StudyInformation", ["Section", "Group", "Key", "Value", "MIM_path"], study_rows),
            ("AssayInformation", ["Section", "Group", "Key", "Value", "MIM_path"], assay_rows),
            ("AssayConditions", condition_headers, conditions),
            ("Reagents", reagent_headers, reagent_rows),
            ("Registries", registry_headers, registries),
            ("OntologyTerms", term_headers, terms),
        ],
    )

    # B. Flat view
    write_workbook(
        Path(f"{args.output_prefix}_flat_view.xlsx"),
        [
            ("Metadata", meta_headers, metadata),
            ("AssayConditions", condition_headers, conditions),
            ("OntologyTerms", term_headers, terms),
        ],
    )

    # C. Registries view
    write_workbook(
        Path(f"{args.output_prefix}_registries_view.xlsx"),
        [
            ("Metadata", meta_headers, metadata),
            ("AssayConditions", condition_headers, conditions),
            ("Registries", registry_headers, registries),
            ("OntologyTerms", term_headers, terms),
        ],
    )

    # D. EAV view
    write_workbook(
        Path(f"{args.output_prefix}_EAV_view.xlsx"),
        [("EAV", eav_headers, eav)],
    )

    # E. RDF triples view
    write_workbook(
        Path(f"{args.output_prefix}_RDF_triples_view.xlsx"),
        [("RDF_Triples", triple_headers, triples)],
    )

    # F. JSON payload view
    write_workbook(
        Path(f"{args.output_prefix}_JSON_payload_view.xlsx"),
        [
            ("Entities", entity_headers, entities),
            ("Wells_Treatments", json_headers, json_conditions),
        ],
    )

    print(
        f"Counts: {len(metadata)} metadata rows, {len(conditions)} conditions, "
        f"{len(terms)} ontology terms, {len(entities)} JSON entities"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
