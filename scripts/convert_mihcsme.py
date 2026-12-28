#!/usr/bin/env python3
"""Convert a filled MIHCSME workbook (template v3) into a MIM HCS package (YAML).

    python scripts/convert_mihcsme.py MIHCSME.xlsx PACKAGE.yaml [options]

The converter writes only what the workbook states. A value the workbook does not have is left out
rather than guessed (for example a screen stage). Identifiers are built from names as
mim_schema/workbook.py builds them, so the HCS workbook written from the package reads back to the
same identifiers.

Ontology terms for the values the workbook gives as text (library type, taxon, units, well roles,
protocol types) come from the term lists of the HCS workbook: mim_schema/data/foundation_terms.yaml,
bioimaging_terms.yaml and hcs_terms.yaml. The assay type, technology type and visualization methods
also come from the workbook's own lookup sheets. A cell may give its term as 'label [CURIE]'. A
value without a term, like any other problem of the workbook, is listed with its cell, and the
conversion stops once with the whole list.
Fields and AssayConditions columns that the converter does not read are reported as warnings.

The test package in tests/data comes from 20230120_V3h_LEI-MIHCSME_iMV01sMV03aMV01.xlsx.
"""

from __future__ import annotations

import argparse
import copy
import datetime
import re
import shutil
import sys
import tempfile
import textwrap
from collections import Counter, OrderedDict
from dataclasses import dataclass
from pathlib import Path

import openpyxl
import yaml
from openpyxl.utils import get_column_letter

SCHEMA_ROOT = Path(__file__).resolve().parents[1] / "schemas"
NAMESPACE = "https://example.org/"

# The term lists of the HCS workbook, each term checked in OLS (https://www.ebi.ac.uk/ols4): the foundation lists,
# then those of the bioimaging and HCS profiles. A list that more than one file has is joined in this order.
TERMS_DIR = Path(__file__).resolve().parents[1] / "mim_schema" / "data"
TERMS_FILES = [TERMS_DIR / name for name in ("foundation_terms.yaml", "bioimaging_terms.yaml", "hcs_terms.yaml")]
# The MIHCSME protocol fields with a protocol type, and its label in the protocol_types list. The workbook's
# "Sample preparation protocol" has none: no ontology has a term for it.
PROTOCOL_TYPE_LABELS = {
    "library": "HCS library protocol",
    "growth": "growth protocol",
    "treatment": "treatment protocol",
    "data_analysis": "HCS data analysis protocol",
    "imaging": "imaging protocol",
}
# The AssayConditions columns of the template, by the name the converter gives them.
CONDITION_COLUMNS = {
    "plate": "Plate",
    "well": "Well",
    "treatment": "Treatment",
    "dose": "Dose",
    "dose_unit": "DoseUnit",
    "cell_line": "CellLine",
    "duration": "TimeTreatment",
    "replicate": "ReplID",
    "remarks": "remarks",
}
# A TimeTreatment header may give the unit, as in TimeTreatment(h).
DURATION_WITH_UNIT = re.compile(r"TimeTreatment\s*\((?P<unit>[^()]+)\)", re.IGNORECASE)
# A term written as 'label [CURIE]', as in the HCS workbook.
TERM_TEXT = re.compile(r"\s*(?P<label>.*?)\s*\[(?P<curie>[A-Za-z][A-Za-z0-9_.+-]*:\S+)\]\s*")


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
    cell: str  # the cell of the value, for example StudyInformation!C16


def read_fields(worksheet) -> list[Field]:
    fields = []
    for number, row in enumerate(worksheet.iter_rows(values_only=True), start=1):
        row = list(row) + [None] * 4
        group, key = as_text(row[0]), as_text(row[1])
        if not group or group.startswith("#") or group == "Annotation_groups" or not key:
            continue
        fields.append(Field(worksheet.title, group, key, as_text(row[2]), as_text(row[3]), f"{worksheet.title}!C{number}"))
    return fields


class Values(dict):
    """The first filled value of each key of one sheet, with its cell. It remembers which keys the converter
    read, so that the fields it does not read can be reported."""

    def __init__(self, fields: list[Field]) -> None:
        super().__init__()
        self.cells: dict[str, str] = {}
        self.read: set[str] = set()
        for item in fields:
            if item.value and item.key not in self:
                dict.__setitem__(self, item.key, item.value)
                self.cells[item.key] = item.cell

    def get(self, key, default=None):
        self.read.add(key)
        return super().get(key, default)

    def __getitem__(self, key):
        self.read.add(key)
        return super().__getitem__(key)

    def cell(self, key: str) -> str:
        return self.cells.get(key, key)

    def unread(self) -> list[str]:
        return [key for key in self if key not in self.read]


class Terms:
    """Ontology terms for the values the workbook gives as text.

    A value matches a term of the term lists (TERMS_FILES) by its label (case ignored) or one of its synonyms
    (case kept: mM is not MM), or a term of one of the workbook's own lookup sheets by its label.
    A value written as 'label [CURIE]' is that term. A value without a term is collected with its cells.
    """

    def __init__(self, paths: list[Path] | None = None) -> None:
        self.lists: dict[str, list[dict]] = {}
        for path in paths or TERMS_FILES:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            for key, block in (data.get("lists") or {}).items():
                self.lists.setdefault(key, []).extend(block.get("terms") or [])
        self.unknown: dict[tuple[str, str], list[str]] = {}

    def find(self, key: str, value: str, where: str, lookup: dict[str, str] | None = None,
             required: bool = True) -> dict | None:
        if not value:
            return None
        given = TERM_TEXT.fullmatch(value)
        if given and given.group("label"):
            return {"curie": given.group("curie"), "label": given.group("label")}
        wanted = value.casefold()
        for label, identifier in (lookup or {}).items():
            if label.casefold() == wanted:
                return {"curie": identifier, "label": label}
        for term in self.lists.get(key, []):
            if str(term["label"]).casefold() == wanted or value in [str(s) for s in term.get("synonyms") or []]:
                return {"curie": str(term["curie"]), "label": str(term["label"])}
        if required:
            self.unknown.setdefault((key, value), []).append(where)
        return None

    def taxon(self, value: str, where: str) -> dict | None:
        """The Biosample Taxon, which MIHCSME writes as NCBITAXON:<number>; the ontology's prefix is NCBITaxon."""
        match = re.fullmatch(r"ncbitaxon[:_](\d+)", value.strip(), flags=re.IGNORECASE)
        if match is None:
            return self.find("taxa", value, where)
        identifier = f"NCBITaxon:{match.group(1)}"
        for term in self.lists.get("taxa", []):
            if term["curie"] == identifier:
                return {"curie": identifier, "label": str(term["label"])}
        self.unknown.setdefault(("taxa", value), []).append(where)
        return None

    def problems(self) -> list[str]:
        lines = []
        for (key, value), cells in self.unknown.items():
            where = cells[0] + (f" and {len(cells) - 1:,} more cell{'' if len(cells) == 2 else 's'}"
                                if len(cells) > 1 else "")
            lines.append(f"{where}: {value!r} is not in the {key} list")
        return lines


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


def given_term(text: str | None, option: str) -> dict | None:
    """A term given on the command line as 'label [CURIE]', as in the HCS workbook."""
    if not text:
        return None
    match = TERM_TEXT.fullmatch(text)
    if match is None or not match.group("label"):
        raise SystemExit(f"{option} takes 'label [CURIE]', for example 'hour [UO:0000032]', not {text!r}")
    return {"curie": match.group("curie"), "label": match.group("label")}


@dataclass
class Conditions:
    """The AssayConditions sheet, read by the names of its columns."""

    rows: list[dict]  # one per well: the CONDITION_COLUMNS values as text, and "row", the row number
    letters: dict[str, str]  # column letter of each CONDITION_COLUMNS name present
    header_row: int
    duration_unit: str  # the unit a TimeTreatment(...) header gives, or ""
    unread: list[str]  # headers of the columns the converter does not read


def read_conditions(worksheet) -> Conditions:
    rows = [list(row) for row in worksheet.iter_rows(values_only=True)]
    start = next((index for index, row in enumerate(rows) if row and as_text(row[0]).casefold() == "plate"), None)
    if start is None:
        raise SystemExit("AssayConditions has no header row: no row starts with Plate")
    by_title = {title.casefold(): name for name, title in CONDITION_COLUMNS.items()}
    columns: dict[str, int] = {}
    duration_unit = ""
    unread = []
    for index, value in enumerate(rows[start]):
        header = as_text(value)
        if not header:
            continue
        with_unit = DURATION_WITH_UNIT.fullmatch(header)
        name = "duration" if with_unit else by_title.get(header.casefold())
        if name is None or name in columns:
            unread.append(header)
            continue
        columns[name] = index
        if with_unit:
            duration_unit = with_unit.group("unit").strip()
    for name in ("plate", "well"):
        if name not in columns:
            raise SystemExit(f"AssayConditions has no {CONDITION_COLUMNS[name]} column")
    data = []
    for number, row in enumerate(rows[start + 1 :], start=start + 2):
        values = {name: (as_text(row[index]) if index < len(row) else "") for name, index in columns.items()}
        if not any(values.values()):
            continue
        data.append({**{name: "" for name in CONDITION_COLUMNS}, **values, "row": number})
    letters = {name: get_column_letter(index + 1) for name, index in columns.items()}
    return Conditions(data, letters, start + 1, duration_unit, unread)


def correct_swapped_rows(rows: list[dict]) -> tuple[int, list[tuple[str, str]]]:
    """Swap back the rows whose Plate and CellLine values are exchanged. Returns how many there were, and the
    plate and well of each well that AssayConditions still lists more than once.

    A row counts as swapped when its Plate value cannot be a plate, because two rows with that Plate
    value have the same well address, and is the CellLine value of other rows.
    """
    addresses = Counter((row["plate"], row["well"]) for row in rows)
    repeated = {plate for (plate, _well), count in addresses.items() if count > 1}
    cell_lines = {row["cell_line"] for row in rows if row["plate"] not in repeated}
    swapped = [row for row in rows if row["plate"] in repeated and row["plate"] in cell_lines and row["cell_line"]]
    for row in swapped:
        row["plate"], row["cell_line"] = row["cell_line"], row["plate"]
    twice = [key for key, count in Counter((row["plate"], row["well"]) for row in rows).items() if count > 1]
    return len(swapped), twice


def without_none(value):
    """The record with every key whose value is None or empty text left out, at every depth."""
    if isinstance(value, dict):
        return {key: without_none(item) for key, item in value.items() if item is not None and item != ""}
    if isinstance(value, list):
        return [without_none(item) for item in value]
    return value


def text_value(value: str) -> dict:
    return {"value_type": "MIMTextValue", "text_value": str(value)}


NUMBER = re.compile(r"[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?")


def quantity(value: float | None, unit: dict | None) -> dict | None:
    if value is None:
        return None
    return {"value_type": "MIMQuantityValue", "numeric_value": value, "unit": unit}


def main(argv: list[str] | None = None) -> int:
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
    args = parser.parse_args(argv)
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
        investigation = Values([item for item in fields if item.sheet == "InvestigationInformation"])
        study = Values([item for item in fields if item.sheet == "StudyInformation"])
        assay = Values([item for item in fields if item.sheet == "AssayInformation"])
        fbbi_visualization = read_lookup(wb["_fbbiVisualizationMethods"])
        fbbi_imaging = read_lookup(wb["_fbbiImagingMethods"])
        efo_study = read_lookup(wb["_efo_studytypes"])
        efo_assay = read_lookup(wb["_efo_assaytypes"])
        conditions = read_conditions(wb["AssayConditions"])
    finally:
        wb.close()
        temp_path.unlink(missing_ok=True)

    # Problems of the workbook are collected, with the terms it lacks, and reported together before writing.
    problems: list[str] = []
    terms = Terms()
    condition_rows = conditions.rows
    letters = conditions.letters

    def cell_of(row: dict, name: str) -> str:
        return f"AssayConditions!{letters.get(name, '?')}{row['row']}"

    source_well_count = len(condition_rows)
    if not condition_rows:
        raise SystemExit("No AssayConditions rows found")
    for row in condition_rows:
        for name in ("plate", "well"):
            if not row[name]:
                problems.append(f"{cell_of(row, name)}: the row has no {CONDITION_COLUMNS[name]}")
    swapped_rows, repeated_wells = correct_swapped_rows(condition_rows)
    if repeated_wells:
        shown = ", ".join(f"{well} of {plate}" for plate, well in repeated_wells[:5])
        problems.append(f"AssayConditions lists {len(repeated_wells):,} well{'' if len(repeated_wells) == 1 else 's'} "
                        f"more than once: {shown}{', …' if len(repeated_wells) > 5 else ''}")
    source_plates = list(dict.fromkeys(row["plate"] for row in condition_rows))
    if not assay.get("Assay internal ID"):
        problems.append("AssayInformation has no Assay internal ID; the screen's identifiers are built from it")
    if not investigation.get("Project ID"):
        problems.append("InvestigationInformation has no Project ID; the project's title and identifier are built "
                        "from it")

    na_numbers: list[str] = []

    def integer(values: Values, key: str) -> int | None:
        """A whole number of a key/value sheet. NA is left out (and noted); other text is a problem."""
        text = values.get(key, "")
        if not text:
            return None
        if re.fullmatch(r"\d+(\.0+)?", text):
            return int(float(text))
        if text.upper() == "NA":
            na_numbers.append(key)
            return None
        problems.append(f"{values.cell(key)}: {key} must be a whole number, not {text!r}")
        return None

    def number(row: dict, name: str) -> float | None:
        """A number of AssayConditions; other text is a problem."""
        text = row[name]
        if not text:
            return None
        if NUMBER.fullmatch(text):
            return float(text)
        problems.append(f"{cell_of(row, name)}: {CONDITION_COLUMNS[name]} must be a number, not {text!r}")
        return None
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
    # Each CellLine of the wells written is a sample.
    first_row_of_cell_line: dict[str, dict] = {}
    for row in condition_rows:
        if row["cell_line"]:
            first_row_of_cell_line.setdefault(row["cell_line"], row)
    cell_line_names = list(first_row_of_cell_line)

    # Identifiers. Each one is built from a name in the workbook (see mim_schema/workbook.py),
    # so a workbook written from this package can be read back to the same identifiers.
    ns = NAMESPACE
    person_name = " ".join(value for value in (investigation.get("First Name", ""), investigation.get("Middle Name(s)", ""),
                                                investigation.get("Last Name", "")) if value)
    package_key = slug(Path(source_name).stem)
    assay_slug = slug(assay.get("Assay internal ID", ""))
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
    instrument_id = f"{ns}instrument/{slug(assay.get('Microscope id') or 'microscope')}"
    sample_ids = {name: f"{ns}sample/{slug(name)}" for name in cell_line_names}
    names_by_sample: dict[str, list[str]] = {}
    for name in cell_line_names:
        names_by_sample.setdefault(sample_ids[name], []).append(name)
    for identifier, names in names_by_sample.items():
        if len(names) > 1:
            problems.append(f"{', '.join(cell_of(first_row_of_cell_line[name], 'cell_line') for name in names)}: "
                            f"the CellLine values {' and '.join(map(repr, names))} give one sample identifier, "
                            f"{identifier}")

    # Common ontology terms
    technology_type = terms.find("imaging_methods", assay.get("Assay Technology Type", ""),
                                 assay.cell("Assay Technology Type"), fbbi_imaging)
    assay_type = terms.find("assay_types", assay.get("Assay Type", ""), assay.cell("Assay Type"), efo_assay)
    # MIHCSME has no study-type field. The study type is fixed: high content screen, from the template's
    # _efo_studytypes sheet.
    study_type = terms.find("study_types", "high content screen", "the study type", efo_study)
    cell_line_type = given_term(args.material_type, "--material-type")
    taxon = terms.taxon(study.get("Biosample Taxon", ""), study.cell("Biosample Taxon"))
    organism_id = f"{ns}organism/{slug(taxon['curie'])}" if taxon else None
    # The unit of TimeTreatment: from its header, as in TimeTreatment(h), or else given with --duration-unit.
    duration_unit = given_term(args.duration_unit, "--duration-unit")
    header_unit = None
    if conditions.duration_unit:
        header_unit = terms.find("units", conditions.duration_unit,
                                 f"AssayConditions!{letters['duration']}{conditions.header_row}")
        if duration_unit and header_unit and duration_unit["curie"] != header_unit["curie"]:
            problems.append(f"--duration-unit gives {duration_unit['label']}, but the TimeTreatment header gives "
                            f"{conditions.duration_unit} ({header_unit['label']})")
        duration_unit = header_unit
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
        if key in PROTOCOL_TYPE_LABELS:
            protocol["protocol_type"] = terms.find("protocol_types", PROTOCOL_TYPE_LABELS[key],
                                                   f"the protocol type of {name}")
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
        "email": investigation.get("E-Mail Address", "") and (args.replace_email or investigation["E-Mail Address"]),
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
            investigation.read.add(item.key)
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
        "title": taxon["label"] if taxon else None,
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
    # MIHCSME gives the Biosample fields once for the whole workbook, so every sample gets them.
    samples = [
        {
            "id": sample_ids[name],
            "title": name,
            "description": study.get("Biosample description", ""),
            "material_type": cell_line_type,
            "organism": organism_id,
            "characteristics": copy.deepcopy(characteristics),
        }
        for name in cell_line_names
    ]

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
        "library_type": terms.find("library_types", study.get("Library Type", ""), study.cell("Library Type")),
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
        "input_materials": list(sample_ids.values()) or None,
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
                "visualization_method": terms.find("visualization_methods", method,
                                                   assay.cell(f"Channel {index} visualization method"),
                                                   fbbi_visualization),
                "visualized_entity": entity,
                "channel_label": label,
                "title": label or entity or method,
            }
        )
    if transmission_id and not any(channel["is_transmission_channel"] for channel in channels):
        problems.append(f"{assay.cell('Channel Transmission id')}: Channel Transmission id {transmission_id!r} "
                        "names no described channel")

    declared_channels = integer(assay, "Image number of channels")
    described_channels = [str(channel["channel_index"]) for channel in channels]
    image_data = {
        "id": imagedata_id,
        "asset_type": "MIMImageData",
        "title": f"{assay.get('Assay Title', '')} image data",
        "assay_reference": screen_id,
        "acquisition": acquisition_id,
        "location": assay.get("Assay data URL", ""),
        "size_x": integer(assay, "Image number of pixelsX"),
        "size_y": integer(assay, "Image number of pixelsY"),
        "size_z": integer(assay, "Image number of  z-stacks"),
        "size_c": len(channels) if channels else declared_channels,
        "size_t": integer(assay, "Image number of timepoints"),
        "channels": channels,
    }
    if channels and declared_channels is not None and declared_channels != len(channels):
        described = (f"{', '.join(described_channels[:-1])} and {described_channels[-1]}" if len(channels) > 1
                     else described_channels[0])
        image_data["comments"] = [
            f"Source workbook reports Image number of channels = {declared_channels}; Size C is {len(channels)}, "
            f"the channels it describes (Channel {described})."
        ]

    # Reagents: one per compound. Control labels (DMSO_1, Tunicamycin_c5b) name their compound.
    labels_by_compound: dict[str, list[str]] = {}
    treated_rows = [row for row in condition_rows if row["treatment"]]
    for row in treated_rows:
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
    dose_units: dict[str, dict | None] = {}
    for row in treated_rows:
        # Every row is looked up, so that a unit without a term is listed with all its cells.
        dose_units[row["dose_unit"]] = terms.find("units", row["dose_unit"], cell_of(row, "dose_unit"))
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
                "dose": quantity(number(row, "dose"), dose_units[row["dose_unit"]]),
                "duration": quantity(number(row, "duration"), duration_unit),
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
    roles_given: Counter = Counter()
    mixed_replicates = 0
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
                "sample_reference": sample_ids.get(row["cell_line"]),
                "image_acquisition": acquisition_id,
                "treatments": [treatment_ids[treatment_key]] if row["treatment"] else None,
            }
            # A remark that is the label of a well role gives the well that role; other remarks (FDA, KI) name
            # a sub-library. Either way the remark is the well's comment.
            role = terms.find("well_roles", row["remarks"], cell_of(row, "remarks"), required=False)
            if role:
                well["well_role"] = role
                roles_given[(row["remarks"], role["label"], role["curie"])] += 1
            if row["remarks"]:
                well["comments"] = [row["remarks"]]
            if not row["treatment"] and any(row[name] for name in ("dose", "dose_unit", "duration")):
                # A dose or duration without a treatment has no record to go to: the well's comment keeps it.
                stated = [f"{CONDITION_COLUMNS[name]} {row[name]}" for name in ("dose", "dose_unit", "duration")
                          if row[name]]
                well.setdefault("comments", []).append(f"Given without a Treatment: {', '.join(stated)}.")
            wells.append(well)

        # The plate's replicate is the ReplID of its wells, when they all have the same one.
        replicates = {row["replicate"] for row in rows}
        plate = {
            "id": f"{ns}plate/{assay_slug}/{plate_slug}",
            "title": plate_name,
            "description": f"{len(wells)} well{'' if len(wells) == 1 else 's'} recorded in the source workbook.",
            "plate_type": study.get("Plate type", ""),
            "plate_format": args.plate_format,
            "replicate_id": next(iter(replicates)) if len(replicates) == 1 else None,
            "manufacturer": study.get("Plate type Manufacturer", ""),
            "catalog_number": study.get("Plate type Catalog number", ""),
            "wells": wells,
        }
        plates.append(plate)
        mixed_replicates += plate["replicate_id"] is None and any(row["replicate"] for row in rows)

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
        "declared_number_of_biological_replicates": integer(assay, "Assay number of biological replicates"),
        "declared_number_of_plates": integer(assay, "Number of plates"),
        "sites_per_well": integer(assay, "Image sites per well"),
        "omero_screen_url": assay.get("Assay data URL", ""),
        **({"external_references": external_references} if external_references else {}),
        **({"comments": ["Assay External URL is NA in the source workbook: the screen has no external reference."]}
           if external_url.upper() == "NA" else {}),
        "library": library_id,
        "samples": list(sample_ids.values()) or None,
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

    template_parts = [part for part in (
        template_info.get("TemplateVersion", ""),
        f"generated: {template_info['DateTemplateGenerated']}" if template_info.get("DateTemplateGenerated") else "",
        f"created by: {template_info['CreatedBy']}" if template_info.get("CreatedBy") else "",
    ) if part]
    package = {
        "id": f"{ns}package/{package_key}",
        "title": "MIM HCS metadata package",
        "description": f"MIM {schema_version} HCS metadata bundle serialized with the MIM bioimaging/HCS profile {schema_version}",
        "version": "0.1.0",
        "comments": [
            f"Source workbook: {source_name}",
            *([f"Source template: {'; '.join(template_parts)}"] if template_parts else []),
            *([f"Source template note: {template_info['TemplateVersion note']}"]
              if template_info.get("TemplateVersion note") else []),
            f"Source workbook declares {study.get('Number of cell lines used', '')} cell line(s) used"
            + (f"; sample preparation protocol: {protocol_ids['sample_prep']}" if "sample_prep" in protocol_ids else ""),
        ],
        "project": project,
        "agents": [agent, *collaborators],
        "institutions": [institution],
        "protocols": protocols,
        "samples": samples,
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
    # plate shares, the Biosample fields when there are several samples, and a data collaborator without an
    # ORCID iD have no one record: their comments (and any other) go to the package.
    sample = samples[0] if len(samples) == 1 else None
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

    # Control labels and well roles, as the wells give them.
    position_labels = [label for title in reagent_titles for label in sorted(labels_by_compound[title])
                       if label != title]
    control_notes = []
    if position_labels:
        examples = list(dict.fromkeys(sorted(labels_by_compound[title])[0] for title in reagent_titles
                                      if labels_by_compound[title] != [title]))[:3]
        control_notes.append(f"Control wells name their compound with a position label ({', '.join(examples)}). "
                             "Each label is kept as a treatment title and linked to one reagent per compound.")
    role_notes = [
        "Wells whose remarks are " + "; ".join(f"'{remark}' get well_role {label} ({identifier})"
                                               for remark, label, identifier in roles_given)
        + "; the source has no well-role column."
    ] if roles_given else []

    # Values that MIHCSME has no field for, as given on the command line.
    given_notes = []
    if header_unit:
        given_notes.append(f"The TimeTreatment header gives its unit: {header_unit['label']} ({header_unit['curie']}).")
    for option, what, value in (
        *((("--duration-unit", "the unit of TimeTreatment", duration_unit),) if not header_unit else ()),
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
    declared_plates = screen["declared_number_of_plates"]
    if declared_plates and declared_plates != len(source_plates):
        notes.append(f"The workbook declares {declared_plates} plates while {len(source_plates)} plates are present "
                     "in AssayConditions.")
    if channels and declared_channels is not None and declared_channels != len(channels):
        notes.append(f"The workbook reports Image number of channels = {declared_channels} while {len(channels)} "
                     f"channels are described; size_c is {len(channels)}, and a comment keeps the declared number.")
    notes += [
        "screen_stage is not populated because the workbook has no explicit screen-stage field.",
        "Each distinct treatment is declared once in screen_treatments; wells reference it by id.",
        "Each MIHCSME protocol field is an SOP named by the field, with an EFO protocol type where one exists "
        "(none for the sample preparation protocol). The field's value is the SOP document, a data file.",
        *control_notes,
        *role_notes,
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
    untreated = [row for row in condition_rows if not row["treatment"]]
    if untreated:
        kept = sum(1 for row in untreated if any(row[name] for name in ("dose", "dose_unit", "duration")))
        notes.append(f"{len(untreated):,} well{'' if len(untreated) == 1 else 's'} have no Treatment, so no treatment "
                     "record" + (f"; the dose or duration given for {kept:,} of them is kept in the well's comment."
                                 if kept else "."))
    if len(samples) > 1:
        named = ", ".join(cell_line_names[:5]) + (", …" if len(cell_line_names) > 5 else "")
        notes.append(f"AssayConditions names {len(samples)} cell lines ({named}), each a sample. The workbook gives "
                     "its Biosample fields once for all of them, so each sample gets them.")
    without_cell_line = sum(1 for row in condition_rows if not row["cell_line"])
    if without_cell_line:
        notes.append(f"{without_cell_line:,} well{'' if without_cell_line == 1 else 's'} have no CellLine, so no sample.")
    if mixed_replicates:
        notes.append(f"The wells of {mixed_replicates:,} plate{'' if mixed_replicates == 1 else 's'} have different "
                     "ReplIDs, so these plates have no replicate_id; each well keeps its own.")
    for key in dict.fromkeys(na_numbers):
        notes.append(f"{key} is NA in the source; it is left out.")
    if user_comments:
        shared = ("the plate fields, which every plate shares," if len(samples) < 2 else
                  "the plate and Biosample fields, which every plate and every sample share,")
        notes.append(f"The {user_comments} user comment{'' if user_comments == 1 else 's'} (Comments_User) are "
                     f"comments on the record that holds the field. Comments on {shared} and on a data collaborator "
                     "without an ORCID iD are package comments.")
    # Fields and AssayConditions columns that the converter does not read: reported, so that nothing is lost unseen.
    unread_fields = [f"{key} ({values.cell(key)})" for values in (investigation, study, assay) for key in values.unread()]
    for item in unread_fields:
        print(f"warning: field not read: {item}", file=sys.stderr)
    if conditions.unread:
        print(f"warning: AssayConditions columns not read: {', '.join(conditions.unread)}", file=sys.stderr)
    if unread_fields or conditions.unread:
        notes.append("Not read: " + "; ".join(part for part in (
            "the fields " + ", ".join(unread_fields) if unread_fields else "",
            "the AssayConditions columns " + ", ".join(conditions.unread) if conditions.unread else "",
        ) if part) + ".")

    problems += terms.problems()
    if problems:
        raise SystemExit(
            f"Cannot convert {args.workbook.name}: {len(problems)} problem{'' if len(problems) == 1 else 's'}.\n"
            + "".join(f"  - {problem}\n" for problem in problems)
            + ("A missing term is added to its term list in mim_schema/data (foundation_terms.yaml, "
               "bioimaging_terms.yaml or hcs_terms.yaml) after checking it in OLS, or written in its cell as "
               "'label [CURIE]'." if terms.unknown else "")
        )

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
