#!/usr/bin/env python3
"""Export a MIMHCSPackage YAML instance to an Excel workbook.

The workbook contains normalized MIM sheets plus a MIHCSME-style flat
AssayConditions sheet for direct comparison with the original MIHCSME Excel.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import openpyxl
import yaml
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def value(cell):
    """Normalize a Python value for an Excel cell."""
    if cell is None:
        return ""
    if isinstance(cell, (dict, list)):
        return json.dumps(cell, ensure_ascii=False)
    return cell


def label(term) -> str:
    if not isinstance(term, dict):
        return ""
    return term.get("label", "")


def term_id(term) -> str:
    if not isinstance(term, dict):
        return ""
    return term.get("curie", "")


def ids(values) -> str:
    if not values:
        return ""
    return "; ".join(str(v) for v in values)


def resolve_definition(characteristic: dict, definitions_by_id: dict) -> dict:
    """Return the characteristic definition record for a characteristic value.

    ``definition`` is a reference (id) into the package registry
    ``sample_characteristic_definitions``; an embedded mapping (pre-registry
    instances) is returned unchanged.
    """
    definition = characteristic.get("definition")
    if isinstance(definition, dict):
        return definition
    if isinstance(definition, str):
        return definitions_by_id.get(definition, {"id": definition})
    return {}


def add_sheet(workbook, title: str, headers: list[str], rows: list[list]) -> None:
    worksheet = workbook.create_sheet(title=title)
    worksheet.append(headers)
    for row in rows:
        worksheet.append([value(cell) for cell in row])

    header_fill = PatternFill("solid", fgColor="D9EAF7")
    bold = Font(bold=True)
    for cell in worksheet[1]:
        cell.font = bold
        cell.fill = header_fill
        cell.alignment = Alignment(vertical="top", wrap_text=True)

    worksheet.freeze_panes = "A2"
    if worksheet.max_row > 1:
        worksheet.auto_filter.ref = worksheet.dimensions
    for index, header in enumerate(headers, start=1):
        width = min(max(len(str(header)) + 2, 14), 45)
        worksheet.column_dimensions[get_column_letter(index)].width = width


def export_mim_to_excel(input_path: Path, output_path: Path) -> None:
    data = yaml.safe_load(input_path.read_text(encoding="utf-8"))
    project = data.get("project", {})
    investigations = project.get("investigations", []) or []
    agents = data.get("agents", []) or []
    institutions = data.get("institutions", []) or []
    protocols = data.get("protocols", []) or []
    samples = data.get("samples", []) or []
    organisms = data.get("organisms", []) or []
    data_files = data.get("data_files", []) or []
    image_data_files = data.get("image_data_files", []) or []
    imaging_instruments = data.get("imaging_instruments", []) or []
    libraries = data.get("screening_libraries", []) or []
    reagents = data.get("screening_reagents", []) or []
    screen_treatments = data.get("screen_treatments", []) or []
    treatment_by_id = {item.get("id", ""): item for item in screen_treatments if isinstance(item, dict)}
    profile_metadata = data.get("profile_specific_metadata", []) or []

    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)

    # Overview
    screens = []
    studies = []
    acquisitions = []
    for investigation in investigations:
        for study in investigation.get("studies", []) or []:
            studies.append((investigation, study))
            for screen in study.get("assays", []) or []:
                screens.append((investigation, study, screen))
                for process in screen.get("processes", []) or []:
                    acquisitions.append((screen, process))

    plates = []
    wells = []
    well_treatments = []  # one entry per (well, treatment); wells reference the screen_treatments registry
    channels = []
    for investigation, study, screen in screens:
        for plate in screen.get("plates", []) or []:
            plates.append((investigation, study, screen, plate))
            for well in plate.get("wells", []) or []:
                wells.append((investigation, study, screen, plate, well))
                for item in well.get("treatments", []) or []:
                    treatment = treatment_by_id.get(item, {"id": item}) if isinstance(item, str) else item
                    well_treatments.append((investigation, study, screen, plate, well, treatment))
    wells_per_treatment = Counter(treatment.get("id", "") for *_, treatment in well_treatments)
    for image_data in image_data_files:
        for channel in image_data.get("channels", []) or []:
            channels.append((image_data, channel))

    overview_rows = [
        ["Source YAML", str(input_path)],
        ["Root class", "MIMHCSPackage"],
        ["Package id", data.get("id", "")],
        ["Title", data.get("title", "")],
        ["Description", data.get("description", "")],
        ["Package version", data.get("version", "")],
        ["Comments", ids(data.get("comments", []))],
        ["MIM schema version", profile_metadata[0].get("mim_schema_version", "") if profile_metadata else ""],
        ["Profile version", profile_metadata[0].get("profile_version", "") if profile_metadata else ""],
        ["Investigations", len(investigations)],
        ["Studies", len(studies)],
        ["Screens", len(screens)],
        ["Plates", len(plates)],
        ["Wells", len(wells)],
        ["Treatments", len(screen_treatments)],
        ["Well treatments", len(well_treatments)],
        ["Screening reagents", len(reagents)],
        ["Protocols", len(protocols)],
        ["Image data records", len(image_data_files)],
        ["Imaging channels", len(channels)],
        ["Agents", len(agents)],
        ["Institutions", len(institutions)],
        ["Samples", len(samples)],
        ["Organisms", len(organisms)],
        ["Data files", len(data_files)],
        ["Screening libraries", len(libraries)],
        ["Imaging instruments", len(imaging_instruments)],
    ]
    add_sheet(workbook, "Overview", ["Field", "Value"], overview_rows)

    # Package summary
    add_sheet(
        workbook,
        "MIM_Package",
        ["id", "title", "description", "version", "comments"],
        [
            [
                data.get("id", ""),
                data.get("title", ""),
                data.get("description", ""),
                data.get("version", ""),
                ids(data.get("comments", [])),
            ]
        ],
    )

    # Project
    add_sheet(
        workbook,
        "MIM_Project",
        ["id", "title", "description", "institutions", "members", "investigation_count"],
        [
            [
                project.get("id", ""),
                project.get("title", ""),
                project.get("description", ""),
                ids(project.get("institutions", [])),
                ids(project.get("members", [])),
                len(investigations),
            ]
        ],
    )

    # Investigations
    add_sheet(
        workbook,
        "MIM_Investigations",
        ["id", "title", "description", "project_id", "contact_person", "contributors", "study_count"],
        [
            [
                investigation.get("id", ""),
                investigation.get("title", ""),
                investigation.get("description", ""),
                project.get("id", ""),
                investigation.get("contact_person", ""),
                ids(investigation.get("contributors", [])),
                len(investigation.get("studies", []) or []),
            ]
            for investigation in investigations
        ],
    )

    # Studies
    add_sheet(
        workbook,
        "MIM_Studies",
        [
            "id", "title", "description", "investigation_id", "keywords",
            "study_type_curie", "study_type_label", "assay_count",
        ],
        [
            [
                study.get("id", ""),
                study.get("title", ""),
                study.get("description", ""),
                investigation.get("id", ""),
                ids(study.get("keywords", [])),
                term_id(study.get("study_type")),
                label(study.get("study_type")),
                len(study.get("assays", []) or []),
            ]
            for investigation, study in studies
        ],
    )

    # Screens
    add_sheet(
        workbook,
        "MIM_Screens",
        [
            "id", "study_reference", "assay_category", "internal_id", "title", "description",
            "assay_type_curie", "assay_type_label", "technology_type_curie", "technology_type_label",
            "declared_number_of_biological_replicates", "declared_number_of_plates",
            "sites_per_well", "omero_screen_url", "library", "samples", "processes",
            "external_references", "plate_count",
        ],
        [
            [
                screen.get("id", ""),
                screen.get("study_reference", ""),
                screen.get("assay_category", ""),
                screen.get("internal_id", ""),
                screen.get("title", ""),
                screen.get("description", ""),
                term_id(screen.get("assay_type")),
                label(screen.get("assay_type")),
                term_id(screen.get("technology_type")),
                label(screen.get("technology_type")),
                screen.get("declared_number_of_biological_replicates", ""),
                screen.get("declared_number_of_plates", ""),
                screen.get("sites_per_well", ""),
                screen.get("omero_screen_url", ""),
                screen.get("library", ""),
                ids(screen.get("samples", [])),
                ids([p.get("id", "") for p in (screen.get("processes", []) or [])]),
                ids([r.get("id", "") for r in (screen.get("external_references", []) or [])]),
                len(screen.get("plates", []) or []),
            ]
            for investigation, study, screen in screens
        ],
    )

    # Protocols
    add_sheet(
        workbook,
        "MIM_Protocols",
        ["id", "asset_type", "title", "description", "protocol_type_curie", "protocol_type_label", "assay_reference"],
        [
            [
                protocol.get("id", ""),
                protocol.get("asset_type", ""),
                protocol.get("title", ""),
                protocol.get("description", ""),
                term_id(protocol.get("protocol_type")),
                label(protocol.get("protocol_type")),
                protocol.get("assay_reference", ""),
            ]
            for protocol in protocols
        ],
    )

    # Agents
    add_sheet(
        workbook,
        "MIM_Agents",
        ["id", "agent_type", "title", "first_name", "middle_name", "last_name", "email", "orcid", "affiliations", "roles"],
        [
            [
                agent.get("id", ""),
                agent.get("agent_type", ""),
                agent.get("title", ""),
                agent.get("first_name", ""),
                agent.get("middle_name", ""),
                agent.get("last_name", ""),
                agent.get("email", ""),
                agent.get("orcid", ""),
                ids(agent.get("affiliations", [])),
                ids([f"{term_id(r)}:{label(r)}" if term_id(r) or label(r) else "" for r in (agent.get("roles", []) or [])]),
            ]
            for agent in agents
        ],
    )

    # Institutions
    add_sheet(
        workbook,
        "MIM_Institutions",
        ["id", "title", "description", "ror", "web_page", "address"],
        [
            [
                institution.get("id", ""),
                institution.get("title", ""),
                institution.get("description", ""),
                institution.get("ror", ""),
                institution.get("web_page", ""),
                institution.get("address", ""),
            ]
            for institution in institutions
        ],
    )

    # Samples
    add_sheet(
        workbook,
        "MIM_Samples",
        ["id", "title", "description", "material_type_curie", "material_type_label", "organism", "characteristic_count"],
        [
            [
                sample.get("id", ""),
                sample.get("title", ""),
                sample.get("description", ""),
                term_id(sample.get("material_type")),
                label(sample.get("material_type")),
                sample.get("organism", ""),
                len(sample.get("characteristics", []) or []),
            ]
            for sample in samples
        ],
    )

    # Sample characteristics
    definitions_by_id = {
        item.get("id", ""): item
        for item in data.get("sample_characteristic_definitions", []) or []
        if isinstance(item, dict)
    }
    characteristic_rows = []
    for sample in samples:
        for characteristic in sample.get("characteristics", []) or []:
            definition = resolve_definition(characteristic, definitions_by_id)
            assigned = characteristic.get("assigned_value", {}) or {}
            unit = assigned.get("unit", {}) or {}
            characteristic_rows.append(
                [
                    sample.get("id", ""),
                    definition.get("id", ""),
                    definition.get("title", ""),
                    assigned.get("value_type", ""),
                    assigned.get("text_value", ""),
                    assigned.get("numeric_value", ""),
                    term_id(unit),
                    label(unit),
                ]
            )
    add_sheet(
        workbook,
        "MIM_SampleCharacteristics",
        ["sample_id", "definition_id", "definition_title", "value_type", "text_value", "numeric_value", "unit_curie", "unit_label"],
        characteristic_rows,
    )

    # Organisms
    add_sheet(
        workbook,
        "MIM_Organisms",
        ["id", "title", "description", "taxon_curie", "taxon_label", "strains"],
        [
            [
                organism.get("id", ""),
                organism.get("title", ""),
                organism.get("description", ""),
                term_id(organism.get("taxon")),
                label(organism.get("taxon")),
                ids(organism.get("strains", [])),
            ]
            for organism in organisms
        ],
    )

    # Libraries
    add_sheet(
        workbook,
        "MIM_Libraries",
        [
            "id", "title", "version", "library_type_curie", "library_type_label", "manufacturer",
            "experimental_conditions", "quality_control_description", "library_file",
        ],
        [
            [
                library.get("id", ""),
                library.get("title", ""),
                library.get("version", ""),
                term_id(library.get("library_type")),
                label(library.get("library_type")),
                library.get("manufacturer", ""),
                library.get("experimental_conditions", ""),
                library.get("quality_control_description", ""),
                library.get("library_file", ""),
            ]
            for library in libraries
        ],
    )

    # Data files
    add_sheet(
        workbook,
        "MIM_DataFiles",
        ["id", "asset_type", "title", "description", "assay_reference", "format_id", "format_title"],
        [
            [
                data_file.get("id", ""),
                data_file.get("asset_type", ""),
                data_file.get("title", ""),
                data_file.get("description", ""),
                data_file.get("assay_reference", ""),
                (data_file.get("format") or {}).get("id", "") if isinstance(data_file.get("format"), dict) else "",
                (data_file.get("format") or {}).get("title", "") if isinstance(data_file.get("format"), dict) else "",
            ]
            for data_file in data_files
        ],
    )

    # Image data
    add_sheet(
        workbook,
        "MIM_ImageData",
        [
            "id", "asset_type", "title", "assay_reference", "acquisition", "location",
            "size_x", "size_y", "size_z", "size_c", "size_t", "channel_count", "comments",
        ],
        [
            [
                image_data.get("id", ""),
                image_data.get("asset_type", ""),
                image_data.get("title", ""),
                image_data.get("assay_reference", ""),
                image_data.get("acquisition", ""),
                image_data.get("location", ""),
                image_data.get("size_x", ""),
                image_data.get("size_y", ""),
                image_data.get("size_z", ""),
                image_data.get("size_c", ""),
                image_data.get("size_t", ""),
                len(image_data.get("channels", []) or []),
                ids(image_data.get("comments", [])),
            ]
            for image_data in image_data_files
        ],
    )

    # Image acquisitions
    add_sheet(
        workbook,
        "MIM_ImageAcquisitions",
        [
            "screen_id", "id", "process_type", "title", "description", "assay_reference",
            "protocol", "imaging_method_curie", "imaging_method_label", "instrument",
            "input_materials", "output_data", "time_interval_value_type",
            "time_interval_numeric", "time_interval_unit_curie", "time_interval_unit_label",
        ],
        [
            [
                screen.get("id", ""),
                process.get("id", ""),
                process.get("process_type", ""),
                process.get("title", ""),
                process.get("description", ""),
                process.get("assay_reference", ""),
                process.get("protocol", ""),
                term_id(process.get("imaging_method")),
                label(process.get("imaging_method")),
                process.get("instrument", ""),
                ids(process.get("input_materials", [])),
                ids(process.get("output_data", [])),
                (process.get("time_interval") or {}).get("value_type", "") if isinstance(process.get("time_interval"), dict) else "",
                (process.get("time_interval") or {}).get("numeric_value", "") if isinstance(process.get("time_interval"), dict) else "",
                term_id((process.get("time_interval") or {}).get("unit")) if isinstance(process.get("time_interval"), dict) else "",
                label((process.get("time_interval") or {}).get("unit")) if isinstance(process.get("time_interval"), dict) else "",
            ]
            for screen, process in acquisitions
        ],
    )

    # Channels
    add_sheet(
        workbook,
        "MIM_Channels",
        [
            "image_data_id", "id", "channel_index", "is_transmission_channel",
            "visualization_method_curie", "visualization_method_label", "visualized_entity",
            "channel_label", "title",
        ],
        [
            [
                image_data.get("id", ""),
                channel.get("id", ""),
                channel.get("channel_index", ""),
                channel.get("is_transmission_channel", ""),
                term_id(channel.get("visualization_method")),
                label(channel.get("visualization_method")),
                channel.get("visualized_entity", ""),
                channel.get("channel_label", ""),
                channel.get("title", ""),
            ]
            for image_data, channel in channels
        ],
    )

    # Imaging instruments
    add_sheet(
        workbook,
        "MIM_ImagingInstruments",
        ["id", "component_type", "title", "microscope_type_curie", "microscope_type_label", "manufacturer", "model_number"],
        [
            [
                instrument.get("id", ""),
                instrument.get("component_type", ""),
                instrument.get("title", ""),
                term_id(instrument.get("microscope_type")),
                label(instrument.get("microscope_type")),
                instrument.get("manufacturer", ""),
                instrument.get("model_number", ""),
            ]
            for instrument in imaging_instruments
        ],
    )

    # Plates
    add_sheet(
        workbook,
        "MIM_Plates",
        [
            "screen_id", "id", "title", "description", "plate_type", "plate_format",
            "replicate_id", "manufacturer", "catalog_number", "well_count",
        ],
        [
            [
                screen.get("id", ""),
                plate.get("id", ""),
                plate.get("title", ""),
                plate.get("description", ""),
                plate.get("plate_type", ""),
                plate.get("plate_format", ""),
                plate.get("replicate_id", ""),
                plate.get("manufacturer", ""),
                plate.get("catalog_number", ""),
                len(plate.get("wells", []) or []),
            ]
            for investigation, study, screen, plate in plates
        ],
    )

    # Wells
    add_sheet(
        workbook,
        "MIM_Wells",
        [
            "screen_id", "plate_id", "plate_title", "id", "title", "well_address", "row_coordinate",
            "column_coordinate", "replicate_id", "sample_reference", "image_acquisition",
            "comments", "treatments",
        ],
        [
            [
                screen.get("id", ""),
                plate.get("id", ""),
                plate.get("title", ""),
                well.get("id", ""),
                well.get("title", ""),
                well.get("well_address", ""),
                well.get("row_coordinate", ""),
                well.get("column_coordinate", ""),
                well.get("replicate_id", ""),
                well.get("sample_reference", ""),
                well.get("image_acquisition", ""),
                ids(well.get("comments", [])),
                ids(well.get("treatments", [])),
            ]
            for investigation, study, screen, plate, well in wells
        ],
    )

    # Treatments (the screen_treatments registry: each treatment once)
    add_sheet(
        workbook,
        "MIM_Treatments",
        [
            "id", "process_type",
            "assay_reference", "title", "treatment_type_curie", "treatment_type_label",
            "reagent", "protocol", "dose_value_type", "dose_numeric", "dose_unit_curie",
            "dose_unit_label", "duration_value_type", "duration_numeric", "duration_unit_curie",
            "duration_unit_label", "well_count",
        ],
        [
            [
                treatment.get("id", ""),
                treatment.get("process_type", ""),
                treatment.get("assay_reference", ""),
                treatment.get("title", ""),
                term_id(treatment.get("treatment_type")),
                label(treatment.get("treatment_type")),
                treatment.get("reagent", ""),
                treatment.get("protocol", ""),
                (treatment.get("dose") or {}).get("value_type", "") if isinstance(treatment.get("dose"), dict) else "",
                (treatment.get("dose") or {}).get("numeric_value", "") if isinstance(treatment.get("dose"), dict) else "",
                term_id((treatment.get("dose") or {}).get("unit")) if isinstance(treatment.get("dose"), dict) else "",
                label((treatment.get("dose") or {}).get("unit")) if isinstance(treatment.get("dose"), dict) else "",
                (treatment.get("duration") or {}).get("value_type", "") if isinstance(treatment.get("duration"), dict) else "",
                (treatment.get("duration") or {}).get("numeric_value", "") if isinstance(treatment.get("duration"), dict) else "",
                term_id((treatment.get("duration") or {}).get("unit")) if isinstance(treatment.get("duration"), dict) else "",
                label((treatment.get("duration") or {}).get("unit")) if isinstance(treatment.get("duration"), dict) else "",
                wells_per_treatment.get(treatment.get("id", ""), 0),
            ]
            for treatment in screen_treatments
        ],
    )

    # Reagents
    add_sheet(
        workbook,
        "MIM_Reagents",
        ["id", "component_type", "title", "reagent_modality_curie", "reagent_modality_label", "comments"],
        [
            [
                reagent.get("id", ""),
                reagent.get("component_type", ""),
                reagent.get("title", ""),
                term_id(reagent.get("reagent_modality")),
                label(reagent.get("reagent_modality")),
                ids(reagent.get("comments", [])),
            ]
            for reagent in reagents
        ],
    )

    # Profile metadata
    add_sheet(
        workbook,
        "MIM_ProfileMetadata",
        ["id", "profile_uri", "profile_version", "mim_schema_version", "conforms_to"],
        [
            [
                item.get("id", ""),
                item.get("profile_uri", ""),
                item.get("profile_version", ""),
                item.get("mim_schema_version", ""),
                item.get("conforms_to", ""),
            ]
            for item in profile_metadata
        ],
    )

    # MIHCSME-style flat AssayConditions sheet
    assay_conditions = []
    sample_titles = {sample.get("id", ""): sample.get("title", "") for sample in samples}
    for investigation, study, screen, plate, well, treatment in well_treatments:
        dose = treatment.get("dose", {}) if isinstance(treatment.get("dose"), dict) else {}
        duration = treatment.get("duration", {}) if isinstance(treatment.get("duration"), dict) else {}
        assay_conditions.append(
            [
                screen.get("id", ""),
                plate.get("title", ""),
                well.get("well_address", ""),
                treatment.get("title", ""),
                dose.get("numeric_value", ""),
                label(dose.get("unit")),
                sample_titles.get(well.get("sample_reference", ""), well.get("sample_reference", "")),
                duration.get("numeric_value", ""),
                well.get("replicate_id", ""),
                ids(well.get("comments", [])),
                plate.get("id", ""),
                well.get("id", ""),
                treatment.get("id", ""),
                treatment.get("reagent", ""),
                well.get("sample_reference", ""),
                duration.get("value_type", ""),
                dose.get("value_type", ""),
            ]
        )
    add_sheet(
        workbook,
        "MIHCSME_AssayConditions",
        [
            "ScreenID", "Plate", "Well", "Treatment", "Dose", "DoseUnit", "CellLine",
            "TimeTreatment", "ReplID", "remarks", "PlateID", "WellID", "TreatmentID",
            "ReagentID", "SampleReference", "DurationValueType", "DoseValueType",
        ],
        assay_conditions,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output_path)
    print(
        f"Wrote {output_path}: {len(plates)} plates, {len(wells)} wells, "
        f"{len(screen_treatments)} treatments ({len(well_treatments)} well treatments), {len(reagents)} reagents"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    export_mim_to_excel(args.input, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
