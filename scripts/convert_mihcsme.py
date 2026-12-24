#!/usr/bin/env python3
"""Convert a filled MIHCSME workbook (template v3) into a MIM HCS package (YAML).

    python scripts/convert_mihcsme.py MIHCSME.xlsx PACKAGE.yaml [options]

The converter writes only what the workbook states. A value the workbook does not have is left out
rather than guessed (for example a screen stage). Identifiers are built from names as
mim_schema/workbook.py builds them, so the HCS workbook written from the package reads back to the
same identifiers. Ontology terms that the workbook gives as text (dose unit, library type, taxon)
come from the tables below, each term checked in OLS; an unknown value stops the conversion.

It was written for, and so far run on, one workbook:
20230120_V3h_LEI-MIHCSME_iMV01sMV03aMV01.xlsx (the test package in tests/data comes from it).
It handles one cell line per workbook.
"""

from __future__ import annotations

import argparse
import datetime
import re
import shutil
import tempfile
import textwrap
from collections import Counter, OrderedDict
from dataclasses import dataclass
from pathlib import Path

import openpyxl
import yaml

SCHEMA_ROOT = Path(__file__).resolve().parents[1] / "schemas"
NAMESPACE = "https://example.org/"

# Ontology terms, each checked in OLS (https://www.ebi.ac.uk/ols4).
DOSE_UNITS = {
    "uM": {"curie": "UO:0000064", "label": "micromolar"},
    "µM": {"curie": "UO:0000064", "label": "micromolar"},
}
# Keyed by the workbook's "Library Type" value, in lower case.
LIBRARY_TYPES = {"compound library": {"curie": "EFO:0007569", "label": "compound library"}}
# Protocol roles with an exact EFO term. The workbook's "Sample preparation protocol" has none.
PROTOCOL_TYPES = {
    "library": {"curie": "EFO:0007571", "label": "HCS library protocol"},
    "growth": {"curie": "EFO:0003789", "label": "growth protocol"},
    "treatment": {"curie": "EFO:0003969", "label": "treatment protocol"},
    "data_analysis": {"curie": "EFO:0007573", "label": "HCS data analysis protocol"},
    "imaging": {"curie": "EFO:0920094", "label": "imaging protocol"},
}
# NCBITaxon labels by taxon number.
TAXON_LABELS = {"9606": "Homo sapiens"}
# Well roles by the AssayConditions "remarks" value. Other remarks (FDA, KI) name a sub-library, not a role.
WELL_ROLES = {"Control": {"curie": "EFO:0001461", "label": "control"}}


def schema_release() -> tuple[str, str]:
    """The schema version and the HCS profile's publication URI, read from the schema itself."""
    version = yaml.safe_load((SCHEMA_ROOT / "mim.yaml").read_text(encoding="utf-8"))["version"]
    hcs = yaml.safe_load((SCHEMA_ROOT / "profiles" / "bioimaging" / "hcs" / "hcs.yaml").read_text(encoding="utf-8"))
    return str(version), str(hcs["id"])


def as_text(value) -> str:
    if value is None:
        return ""
    # An Excel date cell reads as a datetime at midnight: write the date alone.
    if isinstance(value, datetime.datetime) and value.time() == datetime.time(0, 0):
        return value.date().isoformat()
    return str(value).strip()


def slug(value: str) -> str:
    text = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return text or "item"


# Control wells name their compound with a position label: DMSO_1, Mitomycin_3, Tunicamycin_c5b.
CONTROL_LABEL = re.compile(r"^(?P<compound>.+?)_(?:c\d+[a-z]?|\d+)$")


def compound_name(treatment: str, remarks: str) -> str:
    """The compound a treatment label names: a control well's label loses its position suffix."""
    if remarks == "Control":
        match = CONTROL_LABEL.match(treatment)
        if match:
            return match.group("compound")
    return treatment


def curie(uri: str) -> str:
    if "FBbi_" in uri:
        return "FBbi:" + uri.rsplit("FBbi_", 1)[1]
    if "EFO_" in uri:
        return "EFO:" + uri.rsplit("EFO_", 1)[1]
    return uri


@dataclass
class Field:
    """One row of a MIHCSME key/value sheet: Annotation_groups, Key, Value and Comments_User."""

    sheet: str
    group: str
    key: str
    value: str
    comment: str


def read_fields(worksheet) -> list[Field]:
    fields = []
    for row in worksheet.iter_rows(values_only=True):
        row = list(row) + [None] * 4
        group, key = as_text(row[0]), as_text(row[1])
        if not group or group.startswith("#") or group == "Annotation_groups" or not key:
            continue
        fields.append(Field(worksheet.title, group, key, as_text(row[2]), as_text(row[3])))
    return fields


def first_values(fields: list[Field]) -> dict[str, str]:
    """The first filled value of each key."""
    values: dict[str, str] = {}
    for item in fields:
        if item.value and item.key not in values:
            values[item.key] = item.value
    return values


ORCID_ID = re.compile(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]")


def orcid_iri(value: str) -> str:
    """An ORCID as its IRI; MIHCSME asks for the URL, and a bare ORCID iD gets the https://orcid.org/ prefix."""
    return f"https://orcid.org/{value}" if ORCID_ID.fullmatch(value) else value


def read_lookup(worksheet) -> dict[str, str]:
    lookup: dict[str, str] = {}
    for row in worksheet.iter_rows(values_only=True):
        if len(row) < 2:
            continue
        label, uri = as_text(row[0]), as_text(row[1])
        if not label or label.startswith("#") or not uri:
            continue
        lookup[label] = curie(uri)
    return lookup


def read_template_info(worksheet) -> dict[str, str]:
    """The '#' rows of InvestigationInformation: the template's name, date and author, and a note on each."""
    template: dict[str, str] = {}
    for row in worksheet.iter_rows(values_only=True):
        row = list(row) + [None] * 3
        group, key, note = as_text(row[0]), as_text(row[1]), as_text(row[2])
        if group.startswith("#") and key:
            template[group[1:].strip()] = key
            if note:
                template[f"{group[1:].strip()} note"] = note
    return template


def term(label: str, lookup: dict[str, str]) -> dict | None:
    """A term from one of the workbook's lookup sheets; a label the sheet lacks gets a placeholder identifier."""
    if not label:
        return None
    identifier = lookup.get(label) or f"{NAMESPACE}term/{slug(label)}"
    return {"curie": identifier, "label": label}


def taxon_term(value: str) -> dict:
    """The workbook writes taxa as NCBITAXON:<n>; the ontology's prefix is NCBITaxon."""
    match = re.fullmatch(r"ncbitaxon:(\d+)", value.strip(), flags=re.IGNORECASE)
    if match is None or match.group(1) not in TAXON_LABELS:
        raise SystemExit(f"Unknown Biosample Taxon {value!r}: add its NCBITaxon label to TAXON_LABELS")
    number = match.group(1)
    return {"curie": f"NCBITaxon:{number}", "label": TAXON_LABELS[number]}


def given_term(text: str | None, option: str) -> dict | None:
    """A term given on the command line as 'label [CURIE]', as in the HCS workbook."""
    if not text:
        return None
    match = re.fullmatch(r"\s*(?P<label>.*?)\s*\[(?P<curie>[A-Za-z][A-Za-z0-9_.+-]*:\S+)\]\s*", text)
    if match is None or not match.group("label"):
        raise SystemExit(f"{option} takes 'label [CURIE]', for example 'hour [UO:0000032]', not {text!r}")
    return {"curie": match.group("curie"), "label": match.group("label")}


def library_type_term(value: str) -> dict | None:
    if not value:
        return None
    if value.lower() not in LIBRARY_TYPES:
        raise SystemExit(f"Unknown Library Type {value!r}: add its term to LIBRARY_TYPES")
    return LIBRARY_TYPES[value.lower()]


def correct_swapped_rows(rows: list[dict]) -> int:
    """Swap back the rows whose Plate and CellLine values are exchanged; return how many there were.

    A row counts as swapped when its Plate value cannot be a plate, because two rows with that Plate
    value have the same well address, and is the CellLine value of other rows. After the swap every
    plate must list each of its wells once.
    """
    addresses = Counter((row["plate"], row["well"]) for row in rows)
    repeated = {plate for (plate, _well), count in addresses.items() if count > 1}
    cell_lines = {row["cell_line"] for row in rows if row["plate"] not in repeated}
    swapped = [row for row in rows if row["plate"] in repeated and row["plate"] in cell_lines and row["cell_line"]]
    for row in swapped:
        row["plate"], row["cell_line"] = row["cell_line"], row["plate"]
    twice = [key for key, count in Counter((row["plate"], row["well"]) for row in rows).items() if count > 1]
    if twice:
        plate, well = twice[0]
        raise SystemExit(f"AssayConditions lists well {well} of plate {plate} more than once")
    return len(swapped)


def dose_unit_term(unit: str) -> dict:
    if unit not in DOSE_UNITS:
        raise SystemExit(f"Unknown dose unit {unit!r}: add its UO term to DOSE_UNITS")
    return DOSE_UNITS[unit]


def without_none(value):
    """The record with every key whose value is None left out, at every depth."""
    if isinstance(value, dict):
        return {key: without_none(item) for key, item in value.items() if item is not None}
    if isinstance(value, list):
        return [without_none(item) for item in value]
    return value


def text_value(value: str) -> dict:
    return {"value_type": "MIMTextValue", "text_value": str(value)}


def quantity_value(value: str, unit: dict | None) -> dict:
    return {
        "value_type": "MIMQuantityValue",
        "numeric_value": float(value),
        "unit": unit,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("workbook", type=Path, help="the filled MIHCSME workbook")
    parser.add_argument("output", type=Path, help="the MIM HCS package (YAML) to write")
    parser.add_argument(
        "--source-name",
        default=None,
        help="Source workbook name to record in the package (default: the workbook's file name).",
    )
    parser.add_argument(
        "--limit-wells",
        type=int,
        default=None,
        help="Write only the first N well rows (useful for review).",
    )
    parser.add_argument(
        "--wells",
        default=None,
        help="Write only these wells, as comma-separated PLATE:WELL pairs (for example 20190207-p1-KIN1:K09), "
        "in source order. Plate names are read after the Plate/CellLine swap is corrected.",
    )
    # Values MIHCSME has no field for. The converter does not guess them: without the option the value is
    # left out (the HCS workbook marks these fields as recommended).
    parser.add_argument(
        "--material-type",
        metavar="'LABEL [CURIE]'",
        help="Material type of the cell line, for example 'cell line [CLO:0000031]'.",
    )
    parser.add_argument("--plate-format", type=int, metavar="WELLS", help="Number of wells per plate, for example 384.")
    parser.add_argument(
        "--duration-unit",
        metavar="'LABEL [CURIE]'",
        help="Unit of the AssayConditions TimeTreatment values, for example 'hour [UO:0000032]'.",
    )
    parser.add_argument(
        "--replace-email",
        default=None,
        metavar="ADDRESS",
        help="Write this address instead of the data owner's email (for test data).",
    )
    args = parser.parse_args()
    source_name = args.source_name or args.workbook.name

    # The workbook may be locked by Excel/OneDrive; read a copy.
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as handle:
        temp_path = Path(handle.name)
    shutil.copy2(args.workbook, temp_path)

    wb = openpyxl.load_workbook(temp_path, read_only=True, data_only=True)
    try:
        template_info = read_template_info(wb["InvestigationInformation"])
        fields = [item for sheet in ("InvestigationInformation", "StudyInformation", "AssayInformation")
                  for item in read_fields(wb[sheet])]
        investigation = first_values([item for item in fields if item.sheet == "InvestigationInformation"])
        study = first_values([item for item in fields if item.sheet == "StudyInformation"])
        assay = first_values([item for item in fields if item.sheet == "AssayInformation"])
        fbbi_visualization = read_lookup(wb["_fbbiVisualizationMethods"])
        fbbi_imaging = read_lookup(wb["_fbbiImagingMethods"])
        efo_study = read_lookup(wb["_efo_studytypes"])
        efo_assay = read_lookup(wb["_efo_assaytypes"])

        condition_rows = []
        for row in wb["AssayConditions"].iter_rows(min_row=6, values_only=True):
            values = [as_text(value) for value in row[:9]]
            if not any(values):
                continue
            plate, well, treatment, dose, dose_unit, cell_line, duration, replicate, remarks = values
            condition_rows.append(
                {
                    "plate": plate,
                    "well": well,
                    "treatment": treatment,
                    "dose": dose,
                    "dose_unit": dose_unit,
                    "cell_line": cell_line,
                    "duration": duration,
                    "replicate": replicate,
                    "remarks": remarks,
                }
            )
    finally:
        wb.close()
        temp_path.unlink(missing_ok=True)

    source_well_count = len(condition_rows)
    if not condition_rows:
        raise SystemExit("No AssayConditions rows found")
    swapped_rows = correct_swapped_rows(condition_rows)
    source_plates = list(dict.fromkeys(row["plate"] for row in condition_rows))
    cell_line_names = list(dict.fromkeys(row["cell_line"] for row in condition_rows if row["cell_line"]))
    if len(cell_line_names) != 1:
        raise SystemExit(f"The converter handles one cell line; AssayConditions names {len(cell_line_names)}")
    if not assay.get("Assay internal ID"):
        raise SystemExit("AssayInformation has no Assay internal ID; the screen's identifiers are built from it")
    if args.limit_wells is not None:
        condition_rows = condition_rows[: args.limit_wells]
    selected_wells: list[str] = []
    if args.wells:
        wanted = [item.strip() for item in args.wells.split(",") if item.strip()]
        present = {f"{row['plate']}:{row['well']}" for row in condition_rows}
        missing = [item for item in wanted if item not in present]
        if missing:
            raise SystemExit(f"Wells not found in AssayConditions: {', '.join(missing)}")
        condition_rows = [row for row in condition_rows if f"{row['plate']}:{row['well']}" in wanted]
        selected_wells = [f"{row['plate']}:{row['well']}" for row in condition_rows]
    is_subset = len(condition_rows) < source_well_count

    # Identifiers. Each one is built from a name in the workbook (see mim_schema/workbook.py),
    # so a workbook written from this package can be read back to the same identifiers.
    ns = NAMESPACE
    person_name = " ".join(value for value in (investigation.get("First Name", ""), investigation.get("Middle Name(s)", ""),
                                                investigation.get("Last Name", "")) if value)
    package_key = slug(Path(source_name).stem)
    assay_slug = slug(assay["Assay internal ID"])
    project_id = f"{ns}project/{slug(investigation.get('Project ID', ''))}"
    investigation_id = (f"{ns}investigation/"
                        f"{slug(investigation.get('Investigation internal ID') or investigation.get('Investigation Title', ''))}")
    study_id = f"{ns}study/{slug(study.get('Study internal ID') or study.get('Study Title', ''))}"
    screen_id = f"{ns}screen/{assay_slug}"
    acquisition_id = f"{ns}acquisition/{assay_slug}"
    imagedata_id = f"{ns}imagedata/{assay_slug}"
    agent_id = f"{ns}agent/{slug(investigation.get('User name') or person_name)}"
    institution_id = f"{ns}institution/{slug(investigation.get('Institute', ''))}"
    library_id = f"{ns}library/{assay_slug}"
    library_file_id = f"{ns}datafile/{slug(study.get('Library File Name', ''))}"
    instrument_id = f"{ns}instrument/{slug(assay.get('Microscope id', ''))}"
    sample_id = f"{ns}sample/{slug(cell_line_names[0])}"

    # Common ontology terms
    technology_type = term(assay.get("Assay Technology Type", ""), fbbi_imaging)
    assay_type = term(assay.get("Assay Type", ""), efo_assay)
    # MIHCSME has no study-type field. The study type is fixed: high content screen, from the template's
    # _efo_studytypes sheet.
    study_type = term("high content screen", efo_study)
    cell_line_type = given_term(args.material_type, "--material-type")
    taxon = taxon_term(study.get("Biosample Taxon", ""))
    organism_id = f"{ns}organism/{slug(taxon['curie'])}"
    duration_unit = given_term(args.duration_unit, "--duration-unit")
    # The workbook states no treatment type and no reagent modality, so neither is written.

    # Protocols: one SOP per MIHCSME protocol field, named by the field and identified by the screen and
    # that name (as mim_schema/workbook.py builds it). The field's value names the SOP document, a data file.
    protocol_fields = {
        "library": ("HCS library protocol", study.get("HCS library protocol", "")),
        "growth": ("growth protocol", study.get("growth protocol", "")),
        "treatment": ("treatment protocol", study.get("treatment protocol", "")),
        "data_analysis": ("HCS data analysis protocol", study.get("HCS data analysis protocol", "")),
        "imaging": ("Imaging protocol", assay.get("Imaging protocol", "")),
        "sample_prep": ("Sample preparation protocol", assay.get("Sample preparation protocol", "")),
    }
    protocol_ids = {
        key: f"{ns}protocol/{assay_slug}/{slug(name)}" for key, (name, document) in protocol_fields.items() if document
    }
    protocols = []
    sop_files: dict[str, dict] = {}
    for key, (name, document) in protocol_fields.items():
        if not document:
            continue
        if document not in sop_files:
            sop_files[document] = {
                "id": f"{ns}datafile/{slug(document)}",
                "asset_type": "MIMDataFile",
                "title": document,
                "assay_reference": screen_id,
            }
        protocol = {"id": protocol_ids[key], "asset_type": "MIMSOP", "title": name}
        if key in PROTOCOL_TYPES:
            protocol["protocol_type"] = PROTOCOL_TYPES[key]
        protocol["file"] = sop_files[document]["id"]
        protocol["assay_reference"] = screen_id
        protocols.append(protocol)

    # Agents / institutions
    institution = {
        "id": institution_id,
        "agent_type": "MIMInstitution",
        "title": investigation.get("Institute", ""),
    }
    agent = {
        "id": agent_id,
        "agent_type": "MIMPerson",
        "first_name": investigation.get("First Name", ""),
        "middle_name": investigation.get("Middle Name(s)"),
        "last_name": investigation.get("Last Name", ""),
        "title": person_name,
        "email": args.replace_email or investigation.get("E-Mail Address", ""),
        "affiliations": [institution_id],
        # No role is written: no ontology has a term for "data owner".
    }
    if investigation.get("ORCID investigator"):
        agent["orcid"] = orcid_iri(investigation["ORCID investigator"])
    # Data collaborators: MIHCSME gives only their ORCID, which is also their name in the HCS workbook.
    collaborators = []
    collaborator_by_field: dict[int, dict] = {}
    for index, item in enumerate(fields):
        if item.group == "DataCollaborator" and item.value:
            orcid = orcid_iri(item.value)
            name = orcid.rsplit("/", 1)[-1]
            collaborator = next((person for person in collaborators if person["orcid"] == orcid), None)
            if collaborator is None:
                collaborator = {"id": f"{ns}agent/{slug(name)}", "agent_type": "MIMPerson", "title": name,
                                "orcid": orcid}
                collaborators.append(collaborator)
            collaborator_by_field[index] = collaborator

    # Organism / sample
    organism = {
        "id": organism_id,
        # The HCS workbook builds the organism record from its taxon, so the title is the taxon's label;
        # the workbook's organism name is the common name.
        "title": taxon["label"],
        "common_name": study.get("Biosample Organism"),
        "taxon": taxon,
    }
    # Characteristic definitions are declared once in the package registry
    # sample_characteristic_definitions and referenced by id from each value.
    characteristic_definitions = []
    characteristics = []
    for label, value in [
        ("clone number", assay.get("Cell lines clone number", "")),
        ("passage number", assay.get("Cell lines Passage number", "")),
        ("storage location", assay.get("Cell lines storage location", "")),
        ("number of cell lines used", study.get("Number of cell lines used", "")),
    ]:
        if value:
            definition_id = f"{ns}chardef/{slug(label)}"
            characteristic_definitions.append({"id": definition_id, "title": label})
            characteristics.append(
                {
                    "definition": definition_id,
                    "assigned_value": text_value(value),
                }
            )
    sample = {
        "id": sample_id,
        "title": cell_line_names[0],
        "description": study.get("Biosample description", ""),
        "material_type": cell_line_type,
        "organism": organism_id,
        "characteristics": characteristics,
    }

    # Library and library data file
    library_file = {
        "id": library_file_id,
        "asset_type": "MIMDataFile",
        "title": study.get("Library File Name", ""),
        "assay_reference": screen_id,
        "format": {
            "id": f"{ns}format/{slug(study.get('Library File Format', ''))}",
            "title": study.get("Library File Format", ""),
        }
        if study.get("Library File Format")
        else None,
    }
    if library_file["format"] is None:
        del library_file["format"]
    library = {
        "id": library_id,
        "title": study.get("Library File Name", ""),
        "version": study.get("Library Version", ""),
        "library_type": library_type_term(study.get("Library Type", "")),
        "manufacturer": study.get("Library Manufacturer", ""),
        "experimental_conditions": study.get("Library Experimental Conditions", ""),
        "quality_control_description": study.get("Quality Control Description", ""),
        "library_file": library_file_id,
    }
    if library["library_type"] is None:
        del library["library_type"]

    # Imaging instrument, acquisition, image data
    instrument = {
        "id": instrument_id,
        "component_type": "MIMImagingInstrument",
        "title": assay.get("Microscope id", ""),
        "microscope_type": technology_type,
    }
    acquisition = {
        "id": acquisition_id,
        "process_type": "MIMImageAcquisition",
        "title": assay.get("Assay Title", ""),
        "assay_reference": screen_id,
        "protocol": protocol_ids.get("imaging"),
        "imaging_method": technology_type,
        "instrument": instrument_id,
        "input_materials": [sample_id],
        "output_data": [imagedata_id],
    }
    if acquisition["protocol"] is None:
        del acquisition["protocol"]

    # "Channel Transmission id" names the transmission channel; the template says to state NA when none
    # is acquired. When it is empty, the workbook does not say, and no channel is marked either way.
    transmission_stated = assay.get("Channel Transmission id", "")
    transmission_id = "" if transmission_stated.upper() == "NA" else transmission_stated
    channels = []
    for index in range(1, 5):
        method = assay.get(f"Channel {index} visualization method", "")
        entity = assay.get(f"Channel {index} entity", "")
        label = assay.get(f"Channel {index} label", "")
        channel_id = assay.get(f"Channel {index} id", "")
        if not any([method, entity, label, channel_id]):
            continue
        channels.append(
            {
                "id": f"{ns}channel/{assay_slug}/ch-{index}",
                "channel_index": int(channel_id) if channel_id.isdigit() else index,
                "is_transmission_channel": transmission_id == channel_id if transmission_stated else None,
                "visualization_method": term(method, fbbi_visualization),
                "visualized_entity": entity,
                "channel_label": label,
                "title": label or entity or method,
            }
        )
    if transmission_id and not any(channel["is_transmission_channel"] for channel in channels):
        raise SystemExit(f"Channel Transmission id {transmission_id!r} names no described channel")

    declared_channels = int(assay.get("Image number of channels", 0) or 0)
    described_channels = [str(channel["channel_index"]) for channel in channels]
    image_data = {
        "id": imagedata_id,
        "asset_type": "MIMImageData",
        "title": f"{assay.get('Assay Title', '')} image data",
        "assay_reference": screen_id,
        "acquisition": acquisition_id,
        "location": assay.get("Assay data URL", ""),
        "size_x": int(assay.get("Image number of pixelsX", 0) or 0),
        "size_y": int(assay.get("Image number of pixelsY", 0) or 0),
        "size_z": int(assay.get("Image number of  z-stacks", 0) or 0),
        "size_c": len(channels) if channels else declared_channels,
        "size_t": int(assay.get("Image number of timepoints", 0) or 0),
        "channels": channels,
    }
    if channels and declared_channels != len(channels):
        described = (f"{', '.join(described_channels[:-1])} and {described_channels[-1]}" if len(channels) > 1
                     else described_channels[0])
        image_data["comments"] = [
            f"Source workbook reports Image number of channels = {declared_channels}; Size C is {len(channels)}, "
            f"the channels it describes (Channel {described})."
        ]

    # Reagents: one per compound. Control labels (DMSO_1, Tunicamycin_c5b) name their compound.
    labels_by_compound: dict[str, list[str]] = {}
    for row in condition_rows:
        labels = labels_by_compound.setdefault(compound_name(row["treatment"], row["remarks"]), [])
        if row["treatment"] not in labels:
            labels.append(row["treatment"])
    reagent_titles = sorted(labels_by_compound)
    reagent_ids = {}
    used_reagent_ids = set()
    for title in reagent_titles:
        candidate = f"{ns}reagent/{assay_slug}/{slug(title)}"
        unique = candidate
        counter = 2
        while unique in used_reagent_ids:
            unique = f"{candidate}-{counter}"
            counter += 1
        reagent_ids[title] = unique
        used_reagent_ids.add(unique)

    reagents = []
    for title in reagent_titles:
        reagent = {
            "id": reagent_ids[title],
            "component_type": "MIMScreeningReagent",
            "title": title,
        }
        labels = sorted(labels_by_compound[title])
        if labels != [title] and len(labels) == 1:
            reagent["comments"] = [
                f"Control compound. The source workbook names its wells with the position label {labels[0]}, "
                "kept as the treatment title."
            ]
        elif labels != [title]:
            reagent["comments"] = [
                f"Control compound. The source workbook names its wells with {len(labels)} position labels "
                f"({labels[0]} … {labels[-1]}), kept as treatment titles."
            ]
        reagents.append(reagent)

    # Treatments: each distinct (label, dose, dose unit, duration) once, referenced from its wells.
    treatments: list[dict] = []
    treatment_ids: dict[tuple, str] = {}
    used_treatment_ids: set[str] = set()
    for row in condition_rows:
        key = (row["treatment"], row["dose"], row["dose_unit"], row["duration"])
        if key in treatment_ids:
            continue
        candidate = f"{ns}treatment/{assay_slug}/{slug(row['treatment'])}"
        unique = candidate
        counter = 2
        while unique in used_treatment_ids:
            unique = f"{candidate}-{counter}"
            counter += 1
        treatment_ids[key] = unique
        used_treatment_ids.add(unique)
        treatments.append(
            {
                "id": unique,
                "process_type": "MIMScreenTreatment",
                "assay_reference": screen_id,
                "title": row["treatment"],
                "reagent": reagent_ids[compound_name(row["treatment"], row["remarks"])],
                "protocol": protocol_ids.get("treatment"),
                "dose": quantity_value(row["dose"], dose_unit_term(row["dose_unit"])),
                "duration": quantity_value(row["duration"], duration_unit),
            }
        )
        if treatments[-1]["protocol"] is None:
            del treatments[-1]["protocol"]

    plate_order: list[str] = []
    plate_rows: dict[str, list[dict]] = OrderedDict()
    for row in condition_rows:
        if row["plate"] not in plate_rows:
            plate_order.append(row["plate"])
            plate_rows[row["plate"]] = []
        plate_rows[row["plate"]].append(row)

    plates = []
    for plate_number, plate_name in enumerate(plate_order, start=1):
        rows = plate_rows[plate_name]
        plate_slug = slug(plate_name)
        wells = []
        for row in rows:
            well_address = row["well"]
            row_coordinate = re.sub(r"[^A-Za-z]", "", well_address).upper()
            column_text = re.sub(r"[^0-9]", "", well_address)
            column_coordinate = int(column_text) if column_text else None
            treatment_key = (row["treatment"], row["dose"], row["dose_unit"], row["duration"])
            well = {
                "id": f"{ns}well/{assay_slug}/{plate_slug}/{slug(well_address)}",
                "title": well_address,
                "well_address": well_address,
                "row_coordinate": row_coordinate,
                "column_coordinate": column_coordinate,
                "replicate_id": row["replicate"],
                "sample_reference": sample_id,
                "image_acquisition": acquisition_id,
                "treatments": [treatment_ids[treatment_key]],
            }
            if row["remarks"] in WELL_ROLES:
                well["well_role"] = WELL_ROLES[row["remarks"]]
            if row["remarks"]:
                well["comments"] = [row["remarks"]]
            wells.append(well)

        plate = {
            "id": f"{ns}plate/{assay_slug}/{plate_slug}",
            "title": plate_name,
            "description": f"{len(wells)} well{'' if len(wells) == 1 else 's'} recorded in the source workbook.",
            "plate_type": study.get("Plate type", ""),
            "plate_format": args.plate_format,
            "replicate_id": rows[0]["replicate"],
            "manufacturer": study.get("Plate type Manufacturer", ""),
            "catalog_number": study.get("Plate type Catalog number", ""),
            "wells": wells,
        }
        plates.append(plate)

    # Assay / screen. "Assay data URL" is the OMERO screen; "Assay External URL" (NA here) is an external reference.
    external_url = assay.get("Assay External URL", "")
    external_references = [{"id": external_url}] if external_url and external_url.upper() != "NA" else []
    screen = {
        "id": screen_id,
        "study_reference": study_id,
        "assay_category": "MIMScreen",
        "internal_id": assay.get("Assay internal ID", ""),
        "title": assay.get("Assay Title", ""),
        "description": assay.get("Assay Description", ""),
        "assay_type": assay_type,
        "technology_type": technology_type,
        "declared_number_of_biological_replicates": int(assay.get("Assay number of biological replicates", 0) or 0),
        "declared_number_of_plates": int(assay.get("Number of plates", 0) or 0),
        "sites_per_well": int(assay.get("Image sites per well", 0) or 0),
        "omero_screen_url": assay.get("Assay data URL", ""),
        **({"external_references": external_references} if external_references else {}),
        **({"comments": ["Assay External URL is NA in the source workbook: the screen has no external reference."]}
           if external_url.upper() == "NA" else {}),
        "library": library_id,
        "samples": [sample_id],
        "processes": [acquisition],
        "plates": plates,
    }

    study_record = {
        "id": study_id,
        "internal_id": study.get("Study internal ID"),
        "title": study.get("Study Title", ""),
        "description": study.get("Study Description", ""),
        "keywords": [part.strip() for part in study.get("Study Key Words", "").split(",") if part.strip()],
        "study_type": study_type,
        "assays": [screen],
    }
    investigation_record = {
        "id": investigation_id,
        "internal_id": investigation.get("Investigation internal ID"),
        "title": investigation.get("Investigation Title", ""),
        "description": investigation.get("Investigation description", ""),
        "contact_person": agent_id,
        "contributors": [agent_id, *(person["id"] for person in collaborators)],
        "studies": [study_record],
    }
    project = {
        "id": project_id,
        "title": investigation.get("Project ID", ""),
        "description": investigation.get("Investigation description", ""),
        "institutions": [institution_id],
        "members": [agent_id],
        "investigations": [investigation_record],
    }

    schema_version, hcs_uri = schema_release()
    profile_metadata = {
        "id": f"{ns}profile-metadata/{package_key}",
        "profile_uri": "https://w3id.org/mim/profiles/bioimaging/hcs",
        "profile_version": schema_version,
        "mim_schema_version": schema_version,
        "conforms_to": hcs_uri,
    }

    package = {
        "id": f"{ns}package/{package_key}",
        "title": "MIM HCS metadata package",
        "description": f"MIM {schema_version} HCS metadata bundle serialized with the MIM bioimaging/HCS profile {schema_version}",
        "version": "0.1.0",
        "comments": [
            f"Source workbook: {source_name}",
            f"Source template: {template_info.get('TemplateVersion', '')}; "
            f"generated: {template_info.get('DateTemplateGenerated', '')}; "
            f"created by: {template_info.get('CreatedBy', '')}",
            *([f"Source template note: {template_info['TemplateVersion note']}"]
              if template_info.get("TemplateVersion note") else []),
            f"Source workbook declares {study.get('Number of cell lines used', '')} cell line(s) used"
            + (f"; sample preparation protocol: {protocol_ids['sample_prep']}" if "sample_prep" in protocol_ids else ""),
        ],
        "project": project,
        "agents": [agent, *collaborators],
        "institutions": [institution],
        "protocols": protocols,
        "samples": [sample],
        "sample_characteristic_definitions": characteristic_definitions,
        "organisms": [organism],
        "data_files": [library_file, *sop_files.values()],
        "imaging_instruments": [instrument],
        "image_data_files": [image_data],
        "screening_libraries": [library],
        "screening_reagents": reagents,
        "screen_treatments": treatments,
        "profile_specific_metadata": [profile_metadata],
    }

    # Comments_User: each user comment goes to the record that holds its field. The plate fields, which every
    # plate shares, and a data collaborator without an ORCID iD have no one record: their comments (and any
    # other) go to the package.
    comment_targets = {
        ("InvestigationInformation", "DataOwner"): agent,
        ("InvestigationInformation", "InvestigationInformation"): investigation_record,
        ("StudyInformation", "Study"): study_record,
        ("StudyInformation", "Biosample"): sample,
        ("StudyInformation", "Library"): library,
        ("AssayInformation", "Assay"): screen,
        ("AssayInformation", "Biosample"): sample,
        ("AssayInformation", "ImageData"): image_data,
        ("AssayInformation", "Specimen"): image_data,
        ("AssayInformation", "ImageAcquisition"): instrument,
    }
    protocols_by_title = {protocol["title"]: protocol for protocol in protocols}
    user_comments = 0
    for index, item in enumerate(fields):
        if not item.comment:
            continue
        user_comments += 1
        record = (
            collaborator_by_field.get(index)
            or (protocols_by_title.get(item.key) if item.group in ("Protocols", "AssayComponent") else None)
            or (project if item.key == "Project ID" else None)
            or comment_targets.get((item.sheet, item.group))
            or package
        )
        record.setdefault("comments", []).append(f"MIHCSME comment on {item.key}: {item.comment}")

    # Values that MIHCSME has no field for, as given on the command line.
    given_notes = []
    for option, what, value in (
        ("--duration-unit", "the unit of TimeTreatment", duration_unit),
        ("--material-type", "the material type", cell_line_type),
        ("--plate-format", "the plate format", args.plate_format),
    ):
        if isinstance(value, dict):
            value = f"{value['label']} ({value['curie']})"
        given_notes.append(f"MIHCSME has no field for {what}: {value}, given with {option}." if value else
                           f"MIHCSME has no field for {what}, and {option} was not given: it is left out.")

    # Notes on what the workbook says and how it is read; the facts are counted from the workbook.
    notes = []
    if swapped_rows:
        notes.append(f"The source workbook has {swapped_rows:,} rows where the Plate and CellLine columns are swapped "
                     "(the Plate value repeats well addresses and is the cell line of other rows); they are read "
                     "swapped back.")
    declared_plates = int(assay.get("Number of plates", 0) or 0)
    if declared_plates and declared_plates != len(source_plates):
        notes.append(f"The workbook declares {declared_plates} plates while {len(source_plates)} plates are present "
                     "in AssayConditions.")
    if channels and declared_channels != len(channels):
        notes.append(f"The workbook reports Image number of channels = {declared_channels} while {len(channels)} "
                     f"channels are described; size_c is {len(channels)}, and a comment keeps the declared number.")
    notes += [
        "screen_stage is not populated because the workbook has no explicit screen-stage field.",
        "Each distinct treatment is declared once in screen_treatments; wells reference it by id.",
        "Each MIHCSME protocol field is an SOP named by the field, with an EFO protocol type where one exists "
        "(none for the sample preparation protocol). The field's value is the SOP document, a data file.",
        "Control wells name their compound with a position label (DMSO_1, Mitomycin_3, Tunicamycin_c5b). Each label "
        "is kept as a treatment title and linked to one reagent per compound.",
        "Wells whose remarks are 'Control' get well_role control (EFO:0001461); the source has no well-role column.",
        *given_notes,
        f"Channel {transmission_id} is the transmission channel (Channel Transmission id)." if transmission_id
        else "Channel Transmission id is NA in the source: no channel is a transmission channel." if transmission_stated
        else "Channel Transmission id is empty in the source, so is_transmission_channel is not written.",
        "The source states no treatment type, reagent modality or data-owner role, so none is written.",
        "'Assay data URL' is the OMERO screen (omero_screen_url, image data location). "
        + ("'Assay External URL' is NA in the source, so the screen has no external_references."
           if external_url.upper() == "NA" else "'Assay External URL' is the screen's external reference."
           if external_url else "'Assay External URL' is empty in the source."),
    ]
    if user_comments:
        notes.append(f"The {user_comments} user comment{'' if user_comments == 1 else 's'} (Comments_User) are "
                     "comments on the record that holds the field. Comments on the plate fields, which every plate "
                     "shares, and on a data collaborator without an ORCID iD are package comments.")
    note_lines = "".join("# - " + "\n#   ".join(textwrap.wrap(note, 104)) + "\n" for note in notes)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "# MIM HCS metadata instance generated from the MIHCSME workbook.\n"
        f"# Source workbook: {source_name}\n"
        "# Schema entry point: schemas/mim.yaml\n"
        "# Target class: MIMHCSPackage\n"
        f"# Plates: {len(plates)} | Wells: {len(condition_rows)} | Reagents: {len(reagents)} | "
        f"Treatments: {len(treatments)}\n"
        + (
            f"# Review subset: only {len(condition_rows)} of {source_well_count} source wells are included.\n"
            "# Declared screen totals remain the source-workbook totals.\n"
            if is_subset
            else ""
        )
        + (f"# Wells: {', '.join(selected_wells)}\n" if selected_wells else "")
        + ("# The data owner's email is replaced.\n" if args.replace_email else "")
        + "#\n"
        "# Notes:\n"
        + note_lines
        + "#\n"
    )
    class NoAliasDumper(yaml.SafeDumper):
        def ignore_aliases(self, data):
            return True

    body = yaml.dump(
        without_none(package),
        Dumper=NoAliasDumper,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=120,
    )
    args.output.write_text(header + body, encoding="utf-8", newline="\n")
    print(
        f"Wrote {args.output} ({len(plates)} plates, {len(condition_rows)} wells, {len(reagents)} reagents, "
        f"{len(treatments)} treatments)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
