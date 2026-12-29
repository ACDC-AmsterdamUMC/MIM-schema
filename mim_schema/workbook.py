"""Write and read the MIM HCS workbook: one Excel workbook that describes one screen.

The workbook is meant to be filled in by hand, starting from the project. It has no identifier
columns: rows refer to each other by name (a well names its plate, treatment and cell line; the
Project sheet names people and their institutions), and the reader builds every identifier from those
names under the identifier namespace (on the hidden Package sheet, or given to the reader). Column
descriptions, required marks (``*``) and recommended marks (``(recommended)``) come from the schema.
Ontology terms are offered as dropdowns from the hidden Terms sheet.

    write_workbook(package, path)    a package (a dict shaped like the example YAML) -> workbook
    read_workbook(path, warnings=None, namespace=None)
                                     workbook -> package; raises WorkbookError listing every problem
                                     (empty recommended fields are warnings, not problems)
    check_round_trip(package)        what writing and reading back would lose or change
    write_template(path)             an empty workbook

Command line::

    python -m mim_schema.workbook write PACKAGE.yaml WORKBOOK.xlsx
    python -m mim_schema.workbook read WORKBOOK.xlsx PACKAGE.yaml [--namespace IRI]
    python -m mim_schema.workbook check PACKAGE.yaml [PACKAGE.yaml ...]
    python -m mim_schema.workbook template WORKBOOK.xlsx

Sheets
    Start here       how to fill in the workbook
    Project          project, investigation and study: one field per row
    People, Samples, Protocols
                     one row per person (with the institutions of the person), sample and protocol
                     (with its document); these foundation sheets are shared by every domain
    Screen           the screen, its library (with the library file), image acquisition, microscope,
                     image data and the defaults for its treatments: one field per row
    Channels, Library, Plates, Wells
                     one row per imaging channel, reagent, plate and well
    Terms (hidden)   the ontology term lists behind the dropdowns
    Package (hidden) the package itself: identifier namespace, name, version, comments and the schema it
                     conforms to

Identifiers (``ns`` is the identifier namespace, ``screen`` the slug of the screen's internal ID;
a slug is the lower-cased name with every run of other characters replaced by ``-``; a second
record whose slug is already taken gets ``-2``, ``-3`` and so on)

    package            ns + package/<package name, or else the screen's internal ID>
    profile metadata   ns + profile-metadata/<package name>
    project            ns + project/<title>
    investigation      ns + investigation/<internal ID, or title>  (the internal ID itself is kept as written)
    study              ns + study/<internal ID, or title>
    person             ns + agent/<user name, or name>
    institution        ns + institution/<name>
    sample             ns + sample/<name>
    characteristic     ns + chardef/<name>
    organism           ns + organism/<taxon CURIE>
    file               ns + datafile/<name> (the library file or a protocol's document);
                       its format ns + format/<format>
    protocol           ns + protocol/<screen>/<name>
    screen             ns + screen/<internal ID>
    library, image acquisition, image data
                       ns + library/<screen>, acquisition/<screen>, imagedata/<screen>
    microscope         ns + instrument/<name>
    channel            ns + channel/<screen>/ch-<index>
    reagent            ns + reagent/<screen>/<name>
    plate              ns + plate/<screen>/<name>
    well               ns + well/<screen>/<plate>/<well>
    treatment          ns + treatment/<screen>/<treatment name>

The workbook holds one project, investigation, study and screen, one image acquisition, microscope
and image data record, and, per well, at most one treatment. :func:`check_round_trip` reports
anything in a package that the workbook cannot hold.
"""

from __future__ import annotations

import argparse
import io
import re
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from importlib.resources import files
from pathlib import Path
from typing import Any

import openpyxl
import yaml
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

from mim_schema import SCHEMA_VERSION, load_schema_view

DEFAULT_NAMESPACE = "https://example.org/"
MIM_NAMESPACE = "https://w3id.org/mim/"
HCS_SCHEMA_URI = "https://w3id.org/mim/schemas/{version}/profiles/bioimaging/hcs"

# Term lists on the Terms sheet: key -> title. The reader finds a list by its title.
TERM_LISTS = {
    "study_types": "Study types",
    "assay_types": "Assay types",
    "imaging_methods": "Imaging methods",
    "visualization_methods": "Visualization methods",
    "library_types": "Library types",
    "reagent_modalities": "Reagent modalities",
    "treatment_types": "Treatment types",
    "units": "Units",
    "material_types": "Material types",
    "taxa": "Taxa",
    "roles": "Roles",
    "protocol_types": "Protocol types",
    "well_roles": "Well roles",
}
# The files of the term lists, in mim_schema/data: the foundation lists that every domain can use, then the
# lists of the bioimaging profile and of the HCS profile. A list that more than one file has is joined in
# this order.
TERM_FILES = ("foundation_terms.yaml", "bioimaging_terms.yaml", "hcs_terms.yaml")

SEPARATOR = "; "
SPARE_ROWS = 1000  # rows below the data that keep the dropdowns, so that rows can be added
DATA_START = 3  # tables: row 1 headers, row 2 descriptions, data from row 3

_TERM_CELL = re.compile(r"^(?P<label>.*?)\s*\[(?P<curie>[^\[\]\s]+)\]$")
_CURIE = re.compile(r"^[A-Za-z][A-Za-z0-9_.+-]*:\S+$")
_MULTIVALUED = {"terms", "refs", "list", "lines", "xrefs"}

# ----------------------------------------------------------------------------- columns


@dataclass(frozen=True)
class Column:
    """One column of a table sheet, or one field of a key/value sheet.

    kind: text, int, float, bool, term (a term from the ``terms`` list), ref (the name of a record
    on another sheet, ``target``), xrefs (external reference URLs), or the multivalued terms, refs,
    list (separated by ``; ``) and lines (one value per line). On key/value sheets a multivalued
    field takes one value per row.
    """

    header: str
    kind: str = "text"
    slot: str | None = None
    cls: str | None = None
    terms: str | None = None
    target: str | None = None
    required: bool = False
    recommended: bool = False
    recommended_with: str | None = None  # the header of the column whose value makes this one recommended
    note: str = ""
    width: int = 22

    @property
    def multivalued(self) -> bool:
        return self.kind in _MULTIVALUED

    @property
    def key(self) -> str:
        return _header_key(self.header)


RECOMMENDED_MARK = "(recommended)"


def _header_key(header: Any) -> str:
    text = str(header or "").replace("*", "").replace(RECOMMENDED_MARK, "")
    return re.sub(r"\s+", " ", text).strip().lower()


def _col(header, kind="text", slot=None, cls=None, **extra) -> Column:
    return Column(header, kind, slot, cls, **extra)


_PERSON_NOTE = "Name from the People sheet."
_PROTOCOL_NOTE = "Name from the Protocols sheet."

PACKAGE, PROJECT, INVESTIGATION, STUDY = "Package", "Project", "Investigation", "Study"
SCREEN, LIBRARY, ACQUISITION, MICROSCOPE, IMAGE_DATA, TREATMENTS = (
    "Screen",
    "Library",
    "Image acquisition",
    "Microscope",
    "Image data",
    "Treatments",
)

# The hidden Package sheet: the package that holds the workbook's records, which a researcher does not fill in.
PACKAGE_SECTIONS: list[tuple[str, list[Column]]] = [
    (
        PACKAGE,
        [
            _col(
                "Identifier namespace",
                note="A namespace that you control, for example https://example.org/ (the default) or your "
                "institute's own w3id. Every identifier in the package is built under it from the names in this "
                "workbook. Never https://w3id.org/mim/, the namespace of the schema's own terms. The reader's "
                "namespace option overrides it.",
            ),
            _col(
                "Package name",
                note="Short name of this package; its identifier is <namespace>package/<package name>. Defaults to "
                "the screen's internal ID.",
            ),
            _col("Title", slot="title", cls="MIMHCSPackage"),
            _col("Description", slot="description", cls="MIMHCSPackage"),
            _col("Version", slot="version", cls="MIMHCSPackage"),
            _col("Comment", "lines", "comments", "MIMHCSPackage"),
            _col("Conforms to", slot="conforms_to", cls="MIMProfileSpecificMetadata",
                 note="Publication URI of the schema that the package follows, with its version. mim_schema.workbook "
                 "write fills it in."),
        ],
    ),
]

PROJECT_SECTIONS: list[tuple[str, list[Column]]] = [
    (
        PROJECT,
        [
            _col("Title", slot="title", cls="MIMProject", required=True, note="The project identifier is built from it."),
            _col("Description", slot="description", cls="MIMProject"),
            _col("Web link", slot="web_link", cls="MIMProject"),
            _col("Institution", "refs", "institutions", "MIMProject", target="institution",
                 note="Name from the Institution column of the People sheet."),
            _col("Member", "refs", "members", "MIMProject", target="person", note=_PERSON_NOTE),
            _col("Comment", "lines", "comments", "MIMProject"),
        ],
    ),
    (
        INVESTIGATION,
        [
            _col("Internal ID", slot="internal_id", cls="MIMInvestigation",
                 note="The investigation identifier is built from it (in lower case), or from the title when it is "
                 "empty."),
            _col("Title", slot="title", cls="MIMInvestigation"),
            _col("Description", slot="description", cls="MIMInvestigation"),
            _col("Contact person", "ref", "contact_person", "MIMInvestigation", target="person", note=_PERSON_NOTE),
            _col("Contributor", "refs", "contributors", "MIMInvestigation", target="person",
                 note=_PERSON_NOTE + " The Roles column of the People sheet gives each contributor's roles."),
            _col("Comment", "lines", "comments", "MIMInvestigation"),
        ],
    ),
    (
        STUDY,
        [
            _col("Internal ID", slot="internal_id", cls="MIMStudy",
                 note="The study identifier is built from it (in lower case), or from the title when it is empty."),
            _col("Title", slot="title", cls="MIMStudy"),
            _col("Description", slot="description", cls="MIMStudy"),
            _col("Keyword", "list", "keywords", "MIMStudy"),
            _col("Study type", "term", "study_type", "MIMStudy", terms="study_types"),
            _col("Comment", "lines", "comments", "MIMStudy"),
        ],
    ),
]

SCREEN_SECTIONS: list[tuple[str, list[Column]]] = [
    (
        SCREEN,
        [
            _col("Internal ID", slot="internal_id", cls="MIMScreen", required=True,
                 note="The identifiers of the screen's plates, wells, reagents, treatments, protocols and channels "
                 "are built from it."),
            _col("Title", slot="title", cls="MIMScreen"),
            _col("Description", slot="description", cls="MIMScreen"),
            _col("Assay type", "term", "assay_type", "MIMScreen", terms="assay_types"),
            _col("Technology type", "term", "technology_type", "MIMScreen", terms="imaging_methods"),
            _col("Number of biological replicates", "int", "declared_number_of_biological_replicates", "MIMScreen"),
            _col("Number of plates", "int", "declared_number_of_plates", "MIMScreen"),
            _col("Sites per well", "int", "sites_per_well", "MIMScreen"),
            _col("External reference", "xrefs", "external_references", "MIMScreen", note="URL or CURIE."),
            _col("Sample", "refs", "samples", "MIMScreen", target="sample",
                 note="Name from the Samples sheet. The image acquisition takes these samples as its input."),
            _col("Comment", "lines", "comments", "MIMScreen"),
        ],
    ),
    (
        LIBRARY,
        [
            _col("Title", slot="title", cls="MIMScreeningLibrary"),
            _col("Description", slot="description", cls="MIMScreeningLibrary"),
            _col("Version", slot="version", cls="MIMScreeningLibrary"),
            _col("Library type", "term", "library_type", "MIMScreeningLibrary", terms="library_types"),
            _col("Manufacturer", slot="manufacturer", cls="MIMScreeningLibrary"),
            _col("Experimental conditions", slot="experimental_conditions", cls="MIMScreeningLibrary"),
            _col("Quality control description", slot="quality_control_description", cls="MIMScreeningLibrary"),
            _col("Library file", note="Name of the library file, the manifest or annotation file of the library, "
                 "for example its file name. The file's identifier is built from it."),
            _col("Library file format", slot="format", cls="MIMDataFile", recommended_with="Library file",
                 note="Name of the file format, for example xlsx; recommended when a library file is given."),
            _col("Library file location", slot="location", cls="MIMDataFile"),
            _col("Comment", "lines", "comments", "MIMScreeningLibrary"),
        ],
    ),
    (
        ACQUISITION,
        [
            _col("Title", slot="title", cls="MIMImageAcquisition"),
            _col("Description", slot="description", cls="MIMImageAcquisition"),
            _col("Protocol", "ref", "protocol", "MIMImageAcquisition", target="protocol", note=_PROTOCOL_NOTE),
            _col("Imaging method", "term", "imaging_method", "MIMImageAcquisition", terms="imaging_methods"),
        ],
    ),
    (
        MICROSCOPE,
        [
            _col("Name", slot="title", cls="MIMImagingInstrument",
                 note="The microscope identifier is built from it. The image acquisition uses this microscope."),
            _col("Manufacturer", slot="manufacturer", cls="MIMImagingInstrument"),
            _col("Model number", slot="model_number", cls="MIMImagingInstrument"),
            _col("Description", slot="description", cls="MIMImagingInstrument"),
            _col("Comment", "lines", "comments", "MIMImagingInstrument"),
        ],
    ),
    (
        IMAGE_DATA,
        [
            _col("Title", slot="title", cls="MIMImageData"),
            _col("Description", slot="description", cls="MIMImageData"),
            _col("Location", slot="location", cls="MIMImageData"),
            _col("Size X", "int", "size_x", "MIMImageData"),
            _col("Size Y", "int", "size_y", "MIMImageData"),
            _col("Size Z", "int", "size_z", "MIMImageData"),
            _col("Size C", "int", "size_c", "MIMImageData"),
            _col("Size T", "int", "size_t", "MIMImageData"),
            _col("Comment", "lines", "comments", "MIMImageData"),
        ],
    ),
    (
        TREATMENTS,
        [
            _col("Treatment type", "term", "treatment_type", "MIMScreenTreatment", terms="treatment_types",
                 note="Applies to every treatment on the Wells sheet."),
            _col("Treatment protocol", "ref", "protocol", "MIMScreenTreatment", target="protocol",
                 note=_PROTOCOL_NOTE + " Applies to every treatment on the Wells sheet."),
        ],
    ),
]

PEOPLE = [
    _col("Name", slot="title", cls="MIMPerson", width=26,
         note="Other sheets refer to the person by this name. Defaults to the first, middle and last name."),
    _col("User name", note="Short name that the person's identifier is built from. Defaults to the name."),
    _col("First name", slot="first_name", cls="MIMPerson"),
    _col("Middle name", slot="middle_name", cls="MIMPerson"),
    _col("Last name", slot="last_name", cls="MIMPerson"),
    _col("ORCID", slot="orcid", cls="MIMPerson"),
    _col("Email", slot="email", cls="MIMPerson", width=30),
    _col("Institution", "list", "affiliations", "MIMPerson", width=30,
         note="Name of each institution, separated by '; '. The institution's identifier is built from its name, "
         "and the Project sheet refers to it by this name."),
    _col("Institution ROR", slot="ror", cls="MIMInstitution", width=30,
         note="One for each institution, in the same order, separated by '; '. An institution that several "
         "people share needs it only once."),
    _col("Roles", "terms", "roles", "MIMContribution", terms="roles",
         note="The person's roles in the investigation, separated by '; '. Only for a person named as a Contributor "
         "on the Project sheet."),
    _col("Description", slot="description", cls="MIMPerson", width=40),
    _col("Comments", "lines", "comments", "MIMPerson", width=40, note="One per line."),
]
CHARACTERISTIC_PREFIX = "Characteristic:"
SAMPLES = [
    _col("Name", slot="title", cls="MIMSample", required=True, width=26,
         note="Other sheets refer to the sample by this name (the Wells sheet calls it Cell line)."),
    _col("Description", slot="description", cls="MIMSample", width=40),
    _col("Material type", "term", "material_type", "MIMSample", terms="material_types"),
    _col("Organism", "term", "organism", "MIMSample", terms="taxa",
         note="Taxon of the organism; the organism record is built from it."),
    _col("Organism common name", slot="common_name", cls="MIMOrganism",
         note="Samples of one organism give it the same common name."),
    _col("Comments", "lines", "comments", "MIMSample", width=40, note="One per line."),
]
PROTOCOLS = [
    _col("Name", slot="title", cls="MIMProtocol", required=True, width=30,
         note="Other sheets refer to the protocol by this name, for example Imaging protocol."),
    _col("Protocol type", "term", "protocol_type", "MIMProtocol", terms="protocol_types", width=30),
    _col("Document", width=40,
         note="Name of the protocol's document, a data file, for example its file name. A protocol with a document "
         "is a standard operating procedure (SOP). Protocols may share a document; the first row that names it "
         "gives its format and location."),
    _col("Document format", slot="format", cls="MIMDataFile", recommended_with="Document",
         note="Name of the file format, for example docx; recommended when a document is given."),
    _col("Document location", slot="location", cls="MIMDataFile", width=40),
    _col("Description", slot="description", cls="MIMProtocol", width=40),
    _col("Version", slot="version", cls="MIMProtocol"),
    _col("Comments", "lines", "comments", "MIMProtocol", width=40, note="One per line."),
]
CHANNELS = [
    _col("Index", "int", "channel_index", "MIMImagingChannel"),
    _col("Label", slot="title", cls="MIMImagingChannel"),
    _col("Visualization method", "term", "visualization_method", "MIMImagingChannel", terms="visualization_methods",
         width=30),
    _col("Visualized entity", slot="visualized_entity", cls="MIMImagingChannel"),
    _col("Transmission channel", "bool", "is_transmission_channel", "MIMImagingChannel"),
    _col("Comments", "lines", "comments", "MIMImagingChannel", width=40, note="One per line."),
]
REAGENTS = [
    _col("Name", slot="title", cls="MIMScreeningReagent", required=True, width=26,
         note="The Wells sheet refers to the reagent by this name."),
    _col("Reagent modality", "term", "reagent_modality", "MIMScreeningReagent", terms="reagent_modalities"),
    _col("Manufacturer", slot="manufacturer", cls="MIMScreeningReagent"),
    _col("Catalog number", slot="catalog_number", cls="MIMScreeningReagent"),
    _col("Lot number", slot="lot_number", cls="MIMScreeningReagent"),
    _col("Target gene symbol", slot="target_gene_symbol", cls="MIMScreeningReagent"),
    _col("Target gene identifier", slot="target_gene_identifier", cls="MIMScreeningReagent"),
    _col("Description", slot="description", cls="MIMScreeningReagent", width=40),
    _col("Comments", "lines", "comments", "MIMScreeningReagent", width=60, note="One per line."),
]
PLATES = [
    _col("Name", slot="title", cls="MIMPlate", required=True, width=26,
         note="The Wells sheet refers to the plate by this name."),
    _col("Description", slot="description", cls="MIMPlate", width=40),
    _col("Plate type", slot="plate_type", cls="MIMPlate"),
    _col("Plate format", "int", "plate_format", "MIMPlate"),
    _col("Replicate", slot="replicate_id", cls="MIMPlate"),
    _col("Manufacturer", slot="manufacturer", cls="MIMPlate"),
    _col("Catalog number", slot="catalog_number", cls="MIMPlate"),
    _col("Lot number", slot="lot_number", cls="MIMPlate"),
    _col("Comments", "lines", "comments", "MIMPlate", width=40, note="One per line."),
]
WELLS = [
    _col("Plate", "ref", target="plate", required=True, width=24, note="Name from the Plates sheet."),
    _col("Well", slot="well_address", cls="MIMWell", width=10),
    _col("Treatment", width=24,
         note="Name of the treatment. Wells with the same treatment, reagent, dose and duration share one "
         "treatment record."),
    _col("Reagent", "ref", "reagent", "MIMScreenTreatment", target="reagent", width=24,
         note="Name from the Library sheet. Defaults to the treatment name."),
    _col("Dose", "float", "dose", "MIMScreenTreatment", width=10),
    _col("Dose unit", "term", terms="units", width=14, recommended=True, recommended_with="Dose",
         note="Unit of the dose; recommended when a dose is given."),
    _col("Duration", "float", "duration", "MIMScreenTreatment", width=10),
    _col("Duration unit", "term", terms="units", width=14, recommended=True, recommended_with="Duration",
         note="Unit of the duration; recommended when a duration is given."),
    _col("Cell line", "ref", "sample_reference", "MIMWell", target="sample", width=20,
         note="Name from the Samples sheet."),
    _col("Replicate", slot="replicate_id", cls="MIMWell", width=12),
    _col("Well role", "term", "well_role", "MIMWell", terms="well_roles", width=16),
    _col("Remarks", "lines", "comments", "MIMWell", width=30, note="One per line."),
]

# Sheets whose first column holds the names that ref columns use. Institutions are named in the Institution
# column of the People sheet.
REF_SHEETS = {
    "person": "People",
    "sample": "Samples",
    "protocol": "Protocols",
    "reagent": "Library",
    "plate": "Plates",
}
TABLES = {
    "People": PEOPLE,
    "Samples": SAMPLES,
    "Protocols": PROTOCOLS,
    "Channels": CHANNELS,
    "Library": REAGENTS,
    "Plates": PLATES,
    "Wells": WELLS,
}
HIDDEN_SHEETS = ["Terms", "Package"]
SHEET_ORDER = [
    "Start here",
    "Project",
    "People",
    "Samples",
    "Protocols",
    "Screen",
    "Channels",
    "Library",
    "Plates",
    "Wells",
    *HIDDEN_SHEETS,
]
SHEET_SUMMARIES = {
    "Project": "The project, investigation and study.",
    "People": "One row per person, with the institutions the person is affiliated with.",
    "Samples": "One row per sample (cell line). Add a column 'Characteristic: <name>' for each characteristic.",
    "Protocols": "One row per protocol, for example each protocol field of a MIHCSME workbook, with its document.",
    "Screen": "The screen, its library and library file, image acquisition, microscope, image data and treatment "
    "defaults.",
    "Channels": "One row per imaging channel.",
    "Library": "One row per reagent of the screening library (compound, siRNA, ...).",
    "Plates": "One row per plate.",
    "Wells": "One row per well: its plate, treatment, dose, duration and cell line.",
    "Terms": "The ontology terms behind the dropdowns. Unhide it (right-click a sheet tab, Unhide) to add a term.",
    "Package": "The package that holds the records of this workbook: its identifier namespace, name, versions and "
    "comments. The tools fill it in; the identifier namespace defaults to https://example.org/.",
}

# ----------------------------------------------------------------------------- helpers


def slug(value: Any) -> str:
    """The identifier segment built from a name: lower case, other characters replaced by ``-``."""
    text = re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-")
    return text or "item"


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value).upper()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _is_empty(value: Any) -> bool:
    return value is None or (isinstance(value, (str, list, dict)) and len(value) == 0)


def _record(**fields: Any) -> dict:
    """A record with its empty fields left out, in the order given."""
    return {key: value for key, value in fields.items() if not _is_empty(value)}


def _first(values: Any) -> dict:
    return values[0] if isinstance(values, list) and values and isinstance(values[0], dict) else {}


def _person_name(person: dict) -> str:
    if person.get("title"):
        return str(person["title"])
    parts = [person.get(key) for key in ("first_name", "middle_name", "last_name")]
    return " ".join(str(part) for part in parts if part)


def _well_coordinates(address: str) -> tuple[str, int | None]:
    row = re.sub(r"[^A-Za-z]", "", address).upper()
    digits = re.sub(r"[^0-9]", "", address)
    return row, (int(digits) if digits else None)


def _key_from_id(identifier: Any, prefix: str) -> str:
    text = str(identifier or "")
    return text[len(prefix):] if text.startswith(prefix) and len(text) > len(prefix) else ""


def _namespace_and_name(package_id: Any) -> tuple[str, str]:
    text = str(package_id or "")
    if "package/" in text:
        namespace, name = text.rsplit("package/", 1)
        if namespace and name:
            return namespace, name
    return DEFAULT_NAMESPACE, ""


@lru_cache(maxsize=1)
def _schema_view():
    return load_schema_view()


@lru_cache(maxsize=None)
def _slot_info(cls: str, slot: str) -> tuple[str, bool, bool]:
    """The slot's description, and whether it is required and whether recommended, in that class."""
    induced = _schema_view().induced_slot(slot, cls)
    return (induced.description or "").strip(), bool(induced.required), bool(induced.recommended)


def _description(column: Column) -> str:
    text = _slot_info(column.cls, column.slot)[0] if column.cls and column.slot else ""
    return " ".join(part for part in (text, column.note) if part)


def _is_required(column: Column) -> bool:
    if column.required:
        return True
    return bool(column.cls and column.slot and _slot_info(column.cls, column.slot)[1])


def _is_recommended(column: Column) -> bool:
    if _is_required(column):
        return False
    if column.recommended:
        return True
    return bool(column.cls and column.slot and _slot_info(column.cls, column.slot)[2])


def _header(column: Column) -> str:
    if _is_required(column):
        return f"{column.header} *"
    return f"{column.header} {RECOMMENDED_MARK}" if _is_recommended(column) else column.header


def _quantity(value: Any) -> tuple[Any, Any]:
    """(numeric value, unit term) of a MIMQuantityValue, or (None, None)."""
    if isinstance(value, dict) and value.get("value_type", "MIMQuantityValue") == "MIMQuantityValue":
        return value.get("numeric_value"), value.get("unit")
    return None, None


# ----------------------------------------------------------------------------- terms


def _load_curated_lists() -> dict[str, list[tuple[str, str]]]:
    lists: dict[str, list[tuple[str, str]]] = {}
    for name in TERM_FILES:
        path = Path(str(files("mim_schema") / "data" / name))
        if not path.exists():
            path = Path(__file__).resolve().parent / "data" / name
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for key, block in (data.get("lists") or {}).items():
            lists.setdefault(key, []).extend(
                (str(term["label"]), str(term["curie"])) for term in block.get("terms") or []
            )
    return lists


class _Terms:
    """The term lists: for each list, label -> CURIE in the order the Terms sheet shows them."""

    def __init__(self) -> None:
        self.lists: dict[str, dict[str, str]] = {key: {} for key in TERM_LISTS}
        self.labels: dict[str, str] = {}  # CURIE -> first label seen for it

    @classmethod
    def curated(cls) -> _Terms:
        terms = cls()
        for key, entries in _load_curated_lists().items():
            if key in terms.lists:
                for label, curie in entries:
                    terms.add(key, label, curie)
        return terms

    def add(self, key: str, label: str, curie: str) -> None:
        if label and curie and label not in self.lists[key]:
            self.lists[key][label] = curie
        if label and curie:
            self.labels.setdefault(curie, label)

    def cell(self, key: str, term: dict) -> str:
        label, curie = _text(term.get("label")), _text(term.get("curie"))
        if label and self.lists[key].get(label) == curie:
            return label
        return f"{label} [{curie}]"

    def parse(self, key: str, text: str) -> tuple[dict | None, str | None]:
        """The term a cell names, or an error message."""
        if text in self.lists[key]:
            return {"curie": self.lists[key][text], "label": text}, None
        match = _TERM_CELL.match(text)
        if match:
            label, curie = match.group("label").strip(), match.group("curie")
            label = label or self.labels.get(curie, "")
            if not label:
                return None, f"term {curie} has no label; write it as 'label [{curie}]'"
            return {"curie": curie, "label": label}, None
        if _CURIE.match(text) and text in self.labels:
            return {"curie": text, "label": self.labels[text]}, None
        if _CURIE.match(text):
            return None, f"term {text} has no label; write it as 'label [{text}]' or add it to the Terms sheet"
        return None, (
            f"'{text}' is not in the {TERM_LISTS[key]} list on the Terms sheet; pick a term from the dropdown, "
            f"add it to the Terms sheet, or write it as 'label [CURIE]'"
        )


@dataclass(frozen=True)
class _TermCell:
    """A term in a cell; written as its label, or as 'label [CURIE]' when the list has the label for another CURIE."""

    key: str
    term: dict


# ----------------------------------------------------------------------------- writer


@dataclass
class _Table:
    title: str
    columns: list[Column]
    rows: list[list[list[Any]]] = field(default_factory=list)  # each cell: the list of its values


@dataclass
class _KeyValues:
    title: str
    rows: list[tuple[str, Column, Any]] = field(default_factory=list)  # one value (or None) per row


class _Writer:
    def __init__(self, package: dict) -> None:
        self.package = package
        self.terms = _Terms.curated()
        self.names: dict[str, str] = {}  # identifier -> the name other sheets refer to it by

    def values(self, column: Column, value: Any) -> list[Any]:
        """The values of one field, ready for a cell: names for references, _TermCell for terms."""
        if _is_empty(value):
            return []
        items = value if isinstance(value, list) else [value]
        out = []
        for item in items:
            if column.kind in ("term", "terms") and isinstance(item, dict):
                self.terms.add(column.terms, _text(item.get("label")), _text(item.get("curie")))
                out.append(_TermCell(column.terms, item))
            elif column.kind in ("ref", "refs"):
                out.append(self.names.get(item, item))
            elif column.kind == "xrefs":
                out.append(item.get("id") if isinstance(item, dict) else item)
            else:
                out.append(item)
        return out

    def row(self, columns: list[Column], record: dict, **special: Any) -> list[list[Any]]:
        """A table row: each column's slot from the record, unless given in ``special`` (by header key)."""
        cells = []
        for column in columns:
            key = column.key.replace(" ", "_")
            if key in special:
                value = special[key]
            elif column.slot:
                value = record.get(column.slot)
            else:
                value = None
            cells.append(self.values(column, value))
        return cells

    def key_values(self, title: str, sections, values: dict[tuple[str, str], Any]) -> _KeyValues:
        sheet = _KeyValues(title)
        for section, columns in sections:
            for column in columns:
                items = self.values(column, values.get((section, column.header)))
                for item in items or [None]:
                    sheet.rows.append((section, column, item))
        return sheet

    def build(self) -> tuple[list[_Table | _KeyValues], _KeyValues]:
        """The visible sheets, in order, and the hidden Package sheet."""
        package = self.package
        namespace, package_name = _namespace_and_name(package.get("id"))
        project = package.get("project") or {}
        investigation = _first(project.get("investigations"))
        study = _first(investigation.get("studies"))
        screen = _first(study.get("assays"))
        acquisition = next(
            (process for process in screen.get("processes") or [] if isinstance(process, dict)), {}
        )
        image_data = _first(package.get("image_data_files"))
        instrument = _first(package.get("imaging_instruments"))
        library = _first(package.get("screening_libraries"))
        treatments = [t for t in package.get("screen_treatments") or [] if isinstance(t, dict)]
        profile = _first(package.get("profile_specific_metadata"))
        files_by_id = {f.get("id"): f for f in package.get("data_files") or [] if isinstance(f, dict)}
        institutions_by_id = {i.get("id"): i for i in package.get("institutions") or [] if isinstance(i, dict)}

        def data_file(identifier: Any) -> dict:
            """The name, format and location of a data file, for the columns that describe it."""
            if not identifier:
                return {}
            record = files_by_id.get(identifier)
            if record is None:
                return {"name": identifier}
            return {"name": _text(record.get("title")) or identifier,
                    "format": (record.get("format") or {}).get("title"), "location": record.get("location")}

        for person in package.get("agents") or []:
            self.names[person.get("id")] = _person_name(person)
        for key in ("institutions", "samples", "data_files", "screening_reagents"):
            for record in package.get(key) or []:
                self.names[record.get("id")] = _text(record.get("title"))
        for protocol in package.get("protocols") or []:
            self.names[protocol.get("id")] = _text(protocol.get("title"))
        for plate in screen.get("plates") or []:
            self.names[plate.get("id")] = _text(plate.get("title"))

        conforms_to = profile.get("conforms_to")
        if not package:
            conforms_to = HCS_SCHEMA_URI.format(version=SCHEMA_VERSION)
        package_sheet = self.key_values(
            "Package",
            PACKAGE_SECTIONS,
            {
                (PACKAGE, "Identifier namespace"): namespace,
                (PACKAGE, "Package name"): package_name,
                (PACKAGE, "Title"): package.get("title"),
                (PACKAGE, "Description"): package.get("description"),
                (PACKAGE, "Version"): package.get("version"),
                (PACKAGE, "Comment"): package.get("comments"),
                (PACKAGE, "Conforms to"): conforms_to,
            },
        )
        project_sheet = self.key_values(
            "Project",
            PROJECT_SECTIONS,
            {
                (PROJECT, "Title"): project.get("title"),
                (PROJECT, "Description"): project.get("description"),
                (PROJECT, "Web link"): project.get("web_link"),
                (PROJECT, "Institution"): project.get("institutions"),
                (PROJECT, "Member"): _agents(project.get("members")),
                (PROJECT, "Comment"): project.get("comments"),
                (INVESTIGATION, "Internal ID"): investigation.get("internal_id"),
                (INVESTIGATION, "Title"): investigation.get("title"),
                (INVESTIGATION, "Description"): investigation.get("description"),
                (INVESTIGATION, "Contact person"): investigation.get("contact_person"),
                (INVESTIGATION, "Contributor"): _agents(investigation.get("contributors")),
                (INVESTIGATION, "Comment"): investigation.get("comments"),
                (STUDY, "Internal ID"): study.get("internal_id"),
                (STUDY, "Title"): study.get("title"),
                (STUDY, "Description"): study.get("description"),
                (STUDY, "Keyword"): study.get("keywords"),
                (STUDY, "Study type"): study.get("study_type"),
                (STUDY, "Comment"): study.get("comments"),
            },
        )

        people = _Table("People", PEOPLE)
        investigation_roles = {
            c.get("agent"): c.get("roles") for c in investigation.get("contributors") or [] if isinstance(c, dict)
        }
        for person in package.get("agents") or []:
            name = _person_name(person)
            user_name = _key_from_id(person.get("id"), namespace + "agent/")
            affiliated = [institutions_by_id.get(i) or {"title": i} for i in person.get("affiliations") or []]
            rors = [_text(institution.get("ror")) for institution in affiliated]
            people.rows.append(
                self.row(PEOPLE, person, name=name if person.get("title") else None,
                         user_name=user_name if user_name != slug(name) else None,
                         institution=[_text(institution.get("title")) for institution in affiliated],
                         institution_ror=SEPARATOR.join(rors) if any(rors) else None,
                         roles=investigation_roles.get(person.get("id")))
            )

        definitions = [d for d in package.get("sample_characteristic_definitions") or [] if isinstance(d, dict)]
        characteristic_columns = [
            Column(f"{CHARACTERISTIC_PREFIX} {_text(d.get('title'))}", note=_text(d.get("description"))
                   or "A characteristic of the sample; the header names it.")
            for d in definitions
        ]
        organisms = {o.get("id"): o for o in package.get("organisms") or [] if isinstance(o, dict)}
        samples = _Table("Samples", SAMPLES + characteristic_columns)
        for sample in package.get("samples") or []:
            values = {}
            for characteristic in sample.get("characteristics") or []:
                assigned = characteristic.get("assigned_value") or {}
                values[characteristic.get("definition")] = assigned.get("text_value")
            organism = organisms.get(sample.get("organism")) or {}
            cells = self.row(SAMPLES, sample, organism=organism.get("taxon"),
                             organism_common_name=organism.get("common_name"))
            for definition, column in zip(definitions, characteristic_columns):
                cells.append(self.values(column, values.get(definition.get("id"))))
            samples.rows.append(cells)

        protocols = _Table("Protocols", PROTOCOLS)
        for protocol in package.get("protocols") or []:
            document = data_file(protocol.get("file"))
            protocols.rows.append(self.row(PROTOCOLS, protocol, document=document.get("name"),
                                           document_format=document.get("format"),
                                           document_location=document.get("location")))
        library_file = data_file(library.get("library_file"))

        treatment_defaults = treatments[0] if treatments else {}
        screen_sheet = self.key_values(
            "Screen",
            SCREEN_SECTIONS,
            {
                **{(SCREEN, c.header): screen.get(c.slot) for c in SCREEN_SECTIONS[0][1]},
                **{(LIBRARY, c.header): library.get(c.slot) for c in SCREEN_SECTIONS[1][1]},
                (LIBRARY, "Library file"): library_file.get("name"),
                (LIBRARY, "Library file format"): library_file.get("format"),
                (LIBRARY, "Library file location"): library_file.get("location"),
                **{(ACQUISITION, c.header): acquisition.get(c.slot) for c in SCREEN_SECTIONS[2][1]},
                **{(MICROSCOPE, c.header): instrument.get(c.slot) for c in SCREEN_SECTIONS[3][1]},
                **{(IMAGE_DATA, c.header): image_data.get(c.slot) for c in SCREEN_SECTIONS[4][1]},
                (TREATMENTS, "Treatment type"): treatment_defaults.get("treatment_type"),
                (TREATMENTS, "Treatment protocol"): treatment_defaults.get("protocol"),
            },
        )

        channels = _Table("Channels", CHANNELS)
        for channel in image_data.get("channels") or []:
            channels.rows.append(self.row(CHANNELS, channel))
        reagents = _Table("Library", REAGENTS)
        for reagent in package.get("screening_reagents") or []:
            reagents.rows.append(self.row(REAGENTS, reagent))
        plates = _Table("Plates", PLATES)
        wells = _Table("Wells", WELLS)
        treatment_by_id = {t.get("id"): t for t in treatments}
        for plate in screen.get("plates") or []:
            plates.rows.append(self.row(PLATES, plate))
            for well in plate.get("wells") or []:
                references = well.get("treatments") or []
                treatment = treatment_by_id.get(references[0], {}) if references else {}
                name = _text(treatment.get("title"))
                reagent = self.names.get(treatment.get("reagent"), treatment.get("reagent"))
                dose, dose_unit = _quantity(treatment.get("dose"))
                duration, duration_unit = _quantity(treatment.get("duration"))
                wells.rows.append(
                    self.row(
                        WELLS,
                        well,
                        plate=plate.get("id"),
                        treatment=name,
                        reagent=None if reagent == name else treatment.get("reagent"),
                        dose=dose,
                        dose_unit=dose_unit,
                        duration=duration,
                        duration_unit=duration_unit,
                    )
                )
        return [project_sheet, people, samples, protocols, screen_sheet, channels, reagents, plates, wells], package_sheet


_HEADER_FONT = Font(bold=True)
_HEADER_FILL = PatternFill("solid", fgColor="DDEBF7")
_SECTION_FILL = PatternFill("solid", fgColor="F2F2F2")
_DESCRIPTION_FONT = Font(italic=True, color="595959", size=9)
_WRAP_TOP = Alignment(wrap_text=True, vertical="top")
_VALIDATION_MESSAGE = (
    "This value is not in the list. Keep it only if it is a term written as 'label [CURIE]', or a name "
    "that another sheet of this workbook defines."
)


def _render(column: Column, values: list[Any], terms: _Terms) -> Any:
    if not values:
        return None
    if column.kind in ("int", "float", "bool") and len(values) == 1:
        return values[0]
    parts = [terms.cell(v.key, v.term) if isinstance(v, _TermCell) else _text(v) for v in values]
    return ("\n" if column.kind == "lines" else SEPARATOR).join(parts)


def _set(cell, value: Any) -> None:
    cell.value = value
    if isinstance(value, str) and value.startswith("="):
        cell.data_type = "s"  # text, not a formula


class _Validations:
    """List validations (dropdowns), one per source range, warning rather than refusing other values."""

    def __init__(self, worksheet) -> None:
        self.worksheet = worksheet
        self.by_source: dict[str, DataValidation] = {}

    def add(self, source: str | None, cell_range: str) -> None:
        if not source:
            return
        validation = self.by_source.get(source)
        if validation is None:
            validation = DataValidation(
                type="list",
                formula1=source,
                allow_blank=True,
                showErrorMessage=True,
                errorStyle="warning",
                errorTitle="Not in the list",
                error=_VALIDATION_MESSAGE,
            )
            self.worksheet.add_data_validation(validation)
            self.by_source[source] = validation
        validation.add(cell_range)


def _define_lists(workbook, terms: _Terms, table_sizes: dict[str, int]) -> dict[str, str]:
    """Named ranges for the dropdowns: one per term list and one per sheet of names, when not empty."""
    ranges = {}
    for index, key in enumerate(TERM_LISTS):
        letter, count = get_column_letter(1 + 3 * index), len(terms.lists[key])
        if count:
            ranges[f"terms_{key}"] = f"Terms!${letter}${DATA_START}:${letter}${DATA_START + count - 1}"
    for target, sheet in REF_SHEETS.items():
        count = table_sizes.get(sheet, 0)
        if count:
            ranges[f"names_{target}"] = f"'{sheet}'!$A${DATA_START}:$A${DATA_START + count - 1}"
    for name, reference in ranges.items():
        workbook.defined_names[name] = DefinedName(name, attr_text=reference)
    return ranges


def _source(column: Column, ranges: dict[str, str]) -> str | None:
    """The named range a column's dropdown lists, if any."""
    if column.kind in ("term", "terms") and column.terms:
        name = f"terms_{column.terms}"
    elif column.kind in ("ref", "refs") and column.target:
        name = f"names_{column.target}"
    else:
        return None
    return name if name in ranges else None


def _write_start_here(worksheet) -> None:
    lines = [
        ("MIM HCS workbook", Font(bold=True, size=14)),
        (f"MIM schema {SCHEMA_VERSION}, bioimaging/HCS profile. One workbook describes one screen.", None),
        ("", None),
        ("How to fill it in", Font(bold=True)),
        ("• Work through the sheets from left to right, starting with Project. A header that ends in * must be "
         f"filled in; one that ends in {RECOMMENDED_MARK} should be, and the reader warns when it is empty.", None),
        ("• Tables: row 1 holds the headers and row 2 describes each column (keep it). Enter data from row 3.", None),
        ("• Project and Screen: one field per row. For a further value of a field, add a row with the same "
         "section and field.", None),
        ("• Rows refer to each other by name: a well names its plate, treatment and cell line; the Project sheet "
         "names people and institutions of the People sheet. Names must be unique within a sheet.", None),
        ("• There are no identifier columns. The reader builds every identifier from the names, so keep names "
         "stable once the data is shared.", None),
        ("• Ontology terms: pick a label from the dropdown. For a term that is not listed, write 'label [CURIE]', "
         "for example 'micromolar [UO:0000064]'. The lists are on the hidden Terms sheet; unhide it (right-click "
         "a sheet tab, Unhide) to add a term.", None),
        ("• Several values in one cell are separated by '; '. Comments and remarks take one value per line.", None),
        ("• Each distinct treatment (treatment, reagent, dose and duration) is stored once and shared by every "
         "well that lists it. The Reagent column defaults to the treatment name.", None),
        ("", None),
        ("Convert", Font(bold=True)),
        ("python -m mim_schema.workbook read WORKBOOK.xlsx PACKAGE.yaml [--namespace https://your.namespace/]",
         None),
        ("python -m mim_schema.workbook write PACKAGE.yaml WORKBOOK.xlsx", None),
        ("", None),
        ("Sheets", Font(bold=True)),
    ]
    lines += [(f"{name}: {SHEET_SUMMARIES[name]}", None) for name in SHEET_ORDER
              if name in SHEET_SUMMARIES and name not in HIDDEN_SHEETS]
    lines += [("", None), ("Hidden sheets", Font(bold=True))]
    lines += [(f"{name}: {SHEET_SUMMARIES[name]}", None) for name in HIDDEN_SHEETS]
    for row, (text, font) in enumerate(lines, start=1):
        cell = worksheet.cell(row=row, column=1, value=text)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if font:
            cell.font = font
    worksheet.column_dimensions["A"].width = 120


def _write_key_values(worksheet, sheet: _KeyValues, terms: _Terms, ranges: dict[str, str]) -> None:
    for column_index, (title, width) in enumerate(
        [("Section", 18), ("Field", 32), ("Value", 70), ("Description", 80)], start=1
    ):
        cell = worksheet.cell(row=1, column=column_index, value=title)
        cell.font, cell.fill = _HEADER_FONT, _HEADER_FILL
        worksheet.column_dimensions[get_column_letter(column_index)].width = width
    validations = _Validations(worksheet)
    previous = None
    for row, (section, column, value) in enumerate(sheet.rows, start=2):
        worksheet.cell(row=row, column=1, value=section).font = _HEADER_FONT
        worksheet.cell(row=row, column=2, value=_header(column))
        value_cell = worksheet.cell(row=row, column=3)
        _set(value_cell, _render(column, [] if value is None else [value], terms))
        value_cell.alignment = _WRAP_TOP
        description = worksheet.cell(row=row, column=4, value=_description(column))
        description.font, description.alignment = _DESCRIPTION_FONT, _WRAP_TOP
        if section != previous:
            for column_index in range(1, 5):
                worksheet.cell(row=row, column=column_index).fill = _SECTION_FILL
            previous = section
        validations.add(_source(column, ranges), f"C{row}")
    worksheet.freeze_panes = "A2"


def _write_table(worksheet, sheet: _Table, terms: _Terms, ranges: dict[str, str]) -> None:
    for column_index, column in enumerate(sheet.columns, start=1):
        letter = get_column_letter(column_index)
        header = worksheet.cell(row=1, column=column_index, value=_header(column))
        header.font, header.fill = _HEADER_FONT, _HEADER_FILL
        description = worksheet.cell(row=2, column=column_index, value=_description(column))
        description.font, description.alignment = _DESCRIPTION_FONT, _WRAP_TOP
        worksheet.column_dimensions[letter].width = column.width
    worksheet.row_dimensions[2].height = 60
    for row, cells in enumerate(sheet.rows, start=DATA_START):
        for column_index, (column, values) in enumerate(zip(sheet.columns, cells), start=1):
            value = _render(column, values, terms)
            if value is not None:
                _set(worksheet.cell(row=row, column=column_index), value)
    last_row = DATA_START + len(sheet.rows) + SPARE_ROWS - 1
    validations = _Validations(worksheet)
    for column_index, column in enumerate(sheet.columns, start=1):
        letter = get_column_letter(column_index)
        validations.add(_source(column, ranges), f"{letter}{DATA_START}:{letter}{last_row}")
    worksheet.freeze_panes = f"A{DATA_START}"


def _write_terms(worksheet, terms: _Terms) -> None:
    for index, (key, title) in enumerate(TERM_LISTS.items()):
        label_column, curie_column = 1 + 3 * index, 2 + 3 * index
        worksheet.cell(row=1, column=label_column, value=title).font = Font(bold=True)
        for column, text in ((label_column, "Label"), (curie_column, "CURIE")):
            cell = worksheet.cell(row=2, column=column, value=text)
            cell.font, cell.fill = _HEADER_FONT, _HEADER_FILL
        for row, (label, curie) in enumerate(terms.lists[key].items(), start=DATA_START):
            _set(worksheet.cell(row=row, column=label_column), label)
            _set(worksheet.cell(row=row, column=curie_column), curie)
        worksheet.column_dimensions[get_column_letter(label_column)].width = 34
        worksheet.column_dimensions[get_column_letter(curie_column)].width = 18
        worksheet.column_dimensions[get_column_letter(curie_column + 1)].width = 3
    worksheet.freeze_panes = f"A{DATA_START}"


def _build_workbook(package: dict | None) -> openpyxl.Workbook:
    writer = _Writer(package or {})
    sheets, package_sheet = writer.build()
    table_sizes = {sheet.title: len(sheet.rows) for sheet in sheets if isinstance(sheet, _Table)}
    workbook = openpyxl.Workbook()
    ranges = _define_lists(workbook, writer.terms, table_sizes)
    _write_start_here(workbook.active)
    workbook.active.title = "Start here"
    for sheet in sheets:
        worksheet = workbook.create_sheet(sheet.title)
        if isinstance(sheet, _KeyValues):
            _write_key_values(worksheet, sheet, writer.terms, ranges)
        else:
            _write_table(worksheet, sheet, writer.terms, ranges)
    terms_sheet = workbook.create_sheet("Terms")
    _write_terms(terms_sheet, writer.terms)
    package_worksheet = workbook.create_sheet("Package")
    _write_key_values(package_worksheet, package_sheet, writer.terms, ranges)
    for worksheet in (terms_sheet, package_worksheet):
        worksheet.sheet_state = "hidden"
    return workbook


def write_workbook(package: dict | None, path: str | Path | io.IOBase) -> None:
    """Write a package (a dict shaped like the example YAML) as an HCS workbook."""
    _build_workbook(package).save(path)


def write_template(path: str | Path | io.IOBase) -> None:
    """Write an empty HCS workbook."""
    write_workbook(None, path)


# ----------------------------------------------------------------------------- reader


class WorkbookError(ValueError):
    """The workbook cannot be read; ``problems`` lists every problem, as 'Sheet!cell: message'."""

    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        super().__init__(f"{len(problems)} problem(s) in the workbook:\n" + "\n".join(problems))


class _KeyValueSheet:
    """The values of a key/value sheet, by (section, field); decoded when asked for."""

    def __init__(self, reader: _Reader, title: str, sections, optional: bool = False) -> None:
        self.reader = reader
        self.title = title
        self.columns = {(section.lower(), column.key): column for section, columns in sections for column in columns}
        self.values: dict[tuple[str, str], list[tuple[str, Any]]] = {}
        self.decoded: dict[tuple[str, str], Any] = {}
        self.cells: dict[tuple[str, str], str] = {}  # (section, field) -> its first value cell
        if title not in reader.workbook.sheetnames:
            if not optional:
                reader.problem(title, "the sheet is missing")
            return
        section = ""
        for number, row in enumerate(reader.workbook[title].iter_rows(min_row=2, values_only=True), start=2):
            cells = list(row) + [None] * 3
            section = _text(cells[0]) or section
            name, value = _text(cells[1]), cells[2]
            if not name or section.startswith("#"):
                continue
            key = (section.lower(), _header_key(name))
            self.cells.setdefault(key, f"{title}!C{number}")
            if key not in self.columns:
                if not _is_empty(_text(value)):
                    reader.problem(f"{title}!B{number}", f"unknown field '{name}' in section '{section}'")
                continue
            if not _is_empty(_text(value)):
                self.values.setdefault(key, []).append((f"{title}!C{number}", value))

    def has_values(self, section: str) -> bool:
        return any(key[0] == section.lower() for key in self.values)

    def get(self, section: str, header: str) -> Any:
        key = (section.lower(), _header_key(header))
        if key not in self.decoded:
            self.decoded[key] = self._decode(section, self.columns[key])
        return self.decoded[key]

    def _decode(self, section: str, column: Column) -> Any:
        entries = self.values.get((section.lower(), column.key), [])
        if column.required and not entries:
            where = self.cells.get((section.lower(), column.key), self.title)
            self.reader.problem(where, f"{column.header} ({section}) is required")
        elif not entries and _is_recommended(column) and (
            not column.recommended_with or (section.lower(), _header_key(column.recommended_with)) in self.values
        ):
            where = self.cells.get((section.lower(), column.key), self.title)
            self.reader.warn(where, f"{column.header} ({section}) is recommended")
        if not column.multivalued:
            if len(entries) > 1:
                self.reader.problem(entries[1][0], f"{section} {column.header} takes one value")
            return self.reader.decode(column, entries[0][1], entries[0][0]) if entries else None
        out = []
        for where, value in entries:
            out.extend(self.reader.decode_cell(column, value, where, one_per_row=True))
        return out


@dataclass
class _Row:
    number: int
    cells: dict[str, tuple[str, Any]]  # header key -> (where, raw value)
    extra: list[tuple[str, str, Any]]  # (header, where, raw value) of characteristic columns


class _Reader:
    def __init__(self, workbook, namespace: str | None = None) -> None:
        self.workbook = workbook
        self.problems: list[str] = []
        self.warnings: list[str] = []
        self.namespace_option = namespace
        self.namespace = DEFAULT_NAMESPACE
        self.used: set[str] = set()
        self.names: dict[str, dict[str, str]] = {target: {} for target in (*REF_SHEETS, "institution")}
        self.extra_headers: dict[str, list[str]] = {}  # sheet -> headers of its characteristic columns
        self.terms = self.read_terms()

    def problem(self, where: str, message: str) -> None:
        self.problems.append(f"{where}: {message}")

    def warn(self, where: str, message: str) -> None:
        self.warnings.append(f"{where}: {message}")

    def mint(self, path: str) -> str:
        candidate = self.namespace + path
        unique, counter = candidate, 2
        while unique in self.used:
            unique, counter = f"{candidate}-{counter}", counter + 1
        self.used.add(unique)
        return unique

    # -- cells

    def decode(self, column: Column, value: Any, where: str) -> Any:
        """One value of a field."""
        text = _text(value)
        if text == "":
            return None
        kind = column.kind
        if kind == "int":
            if isinstance(value, float) and value.is_integer():
                return int(value)
            if isinstance(value, int) and not isinstance(value, bool):
                return value
            if re.fullmatch(r"[+-]?\d+", text):
                return int(text)
            self.problem(where, f"{column.header} must be a whole number, not '{text}'")
            return None
        if kind == "float":
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return float(value)
            try:
                return float(text)
            except ValueError:
                self.problem(where, f"{column.header} must be a number, not '{text}'")
                return None
        if kind == "bool":
            if isinstance(value, bool):
                return value
            if text.lower() in ("true", "yes", "y", "1"):
                return True
            if text.lower() in ("false", "no", "n", "0"):
                return False
            self.problem(where, f"{column.header} must be TRUE or FALSE, not '{text}'")
            return None
        if kind in ("term", "terms"):
            term, error = self.terms.parse(column.terms, text)
            if error:
                self.problem(where, error)
            return term
        if kind in ("ref", "refs"):
            return self.reference(column.target, text, where)
        if kind == "xrefs":
            return {"id": text}
        return text

    def decode_cell(self, column: Column, value: Any, where: str, one_per_row: bool = False) -> list[Any]:
        """The values in one cell of a multivalued column."""
        if one_per_row:
            parts = [value]
        elif column.kind == "lines":
            parts = _text(value).splitlines()
        else:
            parts = _text(value).split(";")
        out = []
        for part in parts:
            decoded = self.decode(column, part.strip() if isinstance(part, str) else part, where)
            if decoded is not None:
                out.append(decoded)
        return out

    def reference(self, target: str, name: str, where: str) -> str | None:
        names = self.names[target]
        if name in names:
            return names[name]
        sheet = REF_SHEETS.get(target)
        self.problem(where, f"'{name}' is not a name on the {sheet} sheet" if sheet else
                     f"'{name}' is not an institution in the Institution column of the People sheet")
        return None

    def affiliations(self, row: _Row, institutions: list[dict]) -> list[str]:
        """The identifiers of a person's institutions. An institution is built from the first row that names it;
        its ROR may be given in any of them."""
        names = self.value(row, _by_header(PEOPLE, "Institution"))
        where, raw = row.cells.get("institution ror", ("", None))
        rors = [part.strip() for part in _text(raw).split(";")] if _text(raw) else []
        if rors and len(rors) != len(names):
            self.problem(where, f"Institution ROR gives {len(rors)} values for {len(names)} institutions; give one "
                         "for each institution, in the same order")
            rors = []
        identifiers = []
        for index, name in enumerate(names):
            identifier = self.names["institution"].get(name)
            if identifier is None:
                identifier = self.mint(f"institution/{slug(name)}")
                self.names["institution"][name] = identifier
                institutions.append({"id": identifier, "agent_type": "MIMInstitution", "title": name})
            institution = next(record for record in institutions if record["id"] == identifier)
            ror = rors[index] if rors else ""
            if ror and institution.setdefault("ror", ror) != ror:
                self.problem(where, f"{name} already has the ROR {institution['ror']}")
            identifiers.append(identifier)
        return identifiers

    # -- sheets

    def read_terms(self) -> _Terms:
        terms = _Terms()
        if "Terms" not in self.workbook.sheetnames:
            self.problem("Terms", "the sheet is missing")
            return terms
        rows = [list(row) for row in self.workbook["Terms"].iter_rows(values_only=True)]
        if not rows:
            return terms
        by_title = {title.lower(): key for key, title in TERM_LISTS.items()}
        for index, title in enumerate(rows[0]):
            key = by_title.get(_text(title).lower())
            if title is None:
                continue
            if key is None:
                self.problem(f"Terms!{get_column_letter(index + 1)}1", f"unknown term list '{title}'")
                continue
            for number, row in enumerate(rows[DATA_START - 1:], start=DATA_START):
                label = _text(row[index]) if index < len(row) else ""
                curie = _text(row[index + 1]) if index + 1 < len(row) else ""
                if label and not curie:
                    self.problem(f"Terms!{get_column_letter(index + 2)}{number}", f"'{label}' has no CURIE")
                elif label:
                    terms.add(key, label, curie)
        return terms

    def table(self, title: str, columns: list[Column], extra_prefix: str | None = None) -> list[_Row]:
        if title not in self.workbook.sheetnames:
            self.problem(title, "the sheet is missing")
            return []
        known = {column.key for column in columns}
        rows = list(self.workbook[title].iter_rows(values_only=True))
        headers = [_text(value) for value in rows[0]] if rows else []
        layout: list[tuple[str, str, bool]] = []  # (header, key, is_extra)
        for index, header in enumerate(headers):
            key = _header_key(header)
            if not header:
                layout.append(("", "", False))
            elif key in known:
                layout.append((header, key, False))
            elif extra_prefix and header.lower().startswith(extra_prefix.lower()):
                layout.append((header[len(extra_prefix):].strip(), key, True))
            else:
                self.problem(f"{title}!{get_column_letter(index + 1)}1", f"unknown column '{header}'")
                layout.append(("", "", False))
        self.extra_headers[title] = [header for header, _key, is_extra in layout if is_extra]
        out = []
        for number, row in enumerate(rows[DATA_START - 1:], start=DATA_START):
            if not any(_text(value) for value in row):
                continue
            if _text(row[0]).startswith("#"):
                continue
            cells, extra = {}, []
            for index, value in enumerate(row[: len(layout)]):
                header, key, is_extra = layout[index]
                where = f"{title}!{get_column_letter(index + 1)}{number}"
                if is_extra:
                    extra.append((header, where, value))
                elif key and _text(value) != "":
                    cells[key] = (where, value)
            out.append(_Row(number, cells, extra))
        self.warn_recommended(title, columns, headers, out)
        return out

    def warn_recommended(self, title: str, columns: list[Column], headers: list[str], rows: list[_Row]) -> None:
        """One warning per recommended column that is empty in some rows: its first such cell and the count."""
        positions = {_header_key(header): index for index, header in enumerate(headers) if header}
        for column in columns:
            if not _is_recommended(column) or column.key not in positions:
                continue
            condition = _header_key(column.recommended_with) if column.recommended_with else None
            empty = [row.number for row in rows
                     if column.key not in row.cells and (condition is None or condition in row.cells)]
            if empty:
                letter = get_column_letter(positions[column.key] + 1)
                more = f"; empty in {len(empty):,} rows" if len(empty) > 1 else ""
                self.warn(f"{title}!{letter}{empty[0]}", f"{column.header} is recommended{more}")

    def value(self, row: _Row, column: Column) -> Any:
        entry = row.cells.get(column.key)
        if entry is None:
            return [] if column.multivalued else None
        where, raw = entry
        if column.multivalued:
            return self.decode_cell(column, raw, where)
        return self.decode(column, raw, where)

    def name(self, row: _Row, column: Column, title: str, target: str, default: str = "") -> str:
        """The name in a row's key column; empty (and a problem reported) when it is missing or taken."""
        name = self.value(row, column) or default
        if not name:
            self.problem(f"{title}!A{row.number}", f"{column.header} is required")
            return ""
        if name in self.names[target]:
            self.problem(f"{title}!A{row.number}", f"'{name}' is listed twice")
            return ""
        return name

    # -- the package

    def read(self) -> dict:
        project_sheet = _KeyValueSheet(self, "Project", PROJECT_SECTIONS)
        screen_sheet = _KeyValueSheet(self, "Screen", SCREEN_SECTIONS)
        package_sheet = _KeyValueSheet(self, "Package", PACKAGE_SECTIONS, optional=True)
        inv, scr, pkg = project_sheet.get, screen_sheet.get, package_sheet.get

        if self.namespace_option:
            namespace, where = self.namespace_option, "namespace option"
        else:
            namespace = pkg(PACKAGE, "Identifier namespace") or DEFAULT_NAMESPACE
            where = package_sheet.cells.get((PACKAGE.lower(), "identifier namespace"), "Package")
        if not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:\S+$", namespace):
            self.problem(where, f"Identifier namespace '{namespace}' is not an IRI")
        if namespace.startswith(MIM_NAMESPACE):
            self.problem(where, f"Identifier namespace must not be under {MIM_NAMESPACE}")
        if not namespace.endswith(("/", "#")):
            namespace += "/"
        self.namespace = namespace
        screen_internal_id = scr(SCREEN, "Internal ID")
        screen_key = slug(screen_internal_id or scr(SCREEN, "Title") or "")
        package_name = slug(pkg(PACKAGE, "Package name") or screen_internal_id or scr(SCREEN, "Title") or "")
        screen_id = self.mint(f"screen/{screen_key}")

        # Data files: the library file and the protocols' documents, each built from the first row that names it.
        data_files: list[dict] = []
        files_by_name: dict[str, dict] = {}

        def data_file(name: str | None, file_format: str | None, location: str | None, where: str) -> str | None:
            if not name:
                if file_format or location:
                    self.problem(where, "a file format or location needs a file name")
                return None
            format_record = {"id": f"{namespace}format/{slug(file_format)}", "title": file_format} if file_format else None
            record = files_by_name.get(name)
            if record is None:
                record = _record(id=self.mint(f"datafile/{slug(name)}"), asset_type="MIMDataFile", title=name,
                                 assay_reference=screen_id, format=format_record, location=location)
                files_by_name[name] = record
                data_files.append(record)
            for key, value in (("format", format_record), ("location", location)):
                if value is not None and record.setdefault(key, value) != value:
                    shown = record[key]["title"] if key == "format" else record[key]
                    self.problem(where, f"'{name}' was named before with the {key} '{shown}'")
            return record["id"]

        library_file = data_file(scr(LIBRARY, "Library file"), scr(LIBRARY, "Library file format"),
                                 scr(LIBRARY, "Library file location"),
                                 screen_sheet.cells.get((LIBRARY.lower(), "library file"), "Screen"))

        institutions: list[dict] = []
        people = []
        roles_of: dict[str, tuple[str, list]] = {}  # person id -> (cell, roles in the investigation)
        for row in self.table("People", PEOPLE):
            v = lambda header, row=row: self.value(row, _by_header(PEOPLE, header))  # noqa: E731
            default = " ".join(part for part in (v("First name"), v("Middle name"), v("Last name")) if part)
            name = self.name(row, PEOPLE[0], "People", "person", default)
            if not name:
                continue
            identifier = self.mint(f"agent/{slug(v('User name') or name)}")
            self.names["person"][name] = identifier
            if v("Roles"):
                roles_of[identifier] = (row.cells[_by_header(PEOPLE, "Roles").key][0], v("Roles"))
            people.append(
                _record(
                    id=identifier,
                    agent_type="MIMPerson",
                    first_name=v("First name"),
                    middle_name=v("Middle name"),
                    last_name=v("Last name"),
                    title=v("Name") or default,
                    email=v("Email"),
                    affiliations=self.affiliations(row, institutions),
                    orcid=v("ORCID"),
                    description=v("Description"),
                    comments=v("Comments"),
                )
            )

        samples, definitions, organisms = [], [], []
        organism_ids: dict[str, str] = {}
        sample_rows = self.table("Samples", SAMPLES, extra_prefix=CHARACTERISTIC_PREFIX)
        # Each characteristic column declares a characteristic, also when no sample has a value for it.
        definition_ids: dict[str, str] = {}
        for header in self.extra_headers.get("Samples", []):
            if header in definition_ids:
                self.problem("Samples", f"the column '{CHARACTERISTIC_PREFIX} {header}' appears twice")
                continue
            definition_ids[header] = self.mint(f"chardef/{slug(header)}")
            definitions.append({"id": definition_ids[header], "title": header})
        for row in sample_rows:
            v = lambda header, row=row: self.value(row, _by_header(SAMPLES, header))  # noqa: E731
            name = self.name(row, SAMPLES[0], "Samples", "sample")
            if not name:
                continue
            identifier = self.mint(f"sample/{slug(name)}")
            self.names["sample"][name] = identifier
            characteristics = []
            for header, _where, value in row.extra:
                if _text(value):
                    characteristics.append(
                        {
                            "definition": definition_ids[header],
                            "assigned_value": {"value_type": "MIMTextValue", "text_value": _text(value)},
                        }
                    )
            taxon, common_name = v("Organism"), v("Organism common name")
            organism_id = None
            if taxon:
                if taxon["curie"] not in organism_ids:
                    organism_ids[taxon["curie"]] = self.mint(f"organism/{slug(taxon['curie'])}")
                    organisms.append(_record(id=organism_ids[taxon["curie"]], title=taxon["label"],
                                             common_name=common_name, taxon=taxon))
                organism_id = organism_ids[taxon["curie"]]
                organism = next(o for o in organisms if o["id"] == organism_id)
                if common_name and organism.setdefault("common_name", common_name) != common_name:
                    self.problem(row.cells["organism common name"][0],
                                 f"{taxon['label']} already has the common name '{organism['common_name']}'")
            elif common_name:
                self.problem(row.cells["organism common name"][0], "an organism common name needs an Organism")
            samples.append(
                _record(id=identifier, title=name, description=v("Description"), material_type=v("Material type"),
                        organism=organism_id, characteristics=characteristics, comments=v("Comments"))
            )

        protocols = []
        for row in self.table("Protocols", PROTOCOLS):
            v = lambda header, row=row: self.value(row, _by_header(PROTOCOLS, header))  # noqa: E731
            name = self.name(row, PROTOCOLS[0], "Protocols", "protocol")
            if not name:
                continue
            identifier = self.mint(f"protocol/{screen_key}/{slug(name)}")
            self.names["protocol"][name] = identifier
            document = data_file(v("Document"), v("Document format"), v("Document location"),
                                 row.cells.get("document", (f"Protocols!A{row.number}", None))[0])
            protocols.append(
                _record(
                    id=identifier,
                    asset_type="MIMSOP" if document else "MIMProtocol",
                    title=name,
                    description=v("Description"),
                    protocol_type=v("Protocol type"),
                    file=document,
                    assay_reference=screen_id,
                    version=v("Version"),
                    comments=v("Comments"),
                )
            )

        reagents = []
        for row in self.table("Library", REAGENTS):
            v = lambda header, row=row: self.value(row, _by_header(REAGENTS, header))  # noqa: E731
            name = self.name(row, REAGENTS[0], "Library", "reagent")
            if not name:
                continue
            identifier = self.mint(f"reagent/{screen_key}/{slug(name)}")
            self.names["reagent"][name] = identifier
            reagents.append(
                _record(
                    id=identifier,
                    component_type="MIMScreeningReagent",
                    title=name,
                    reagent_modality=v("Reagent modality"),
                    manufacturer=v("Manufacturer"),
                    catalog_number=v("Catalog number"),
                    lot_number=v("Lot number"),
                    target_gene_symbol=v("Target gene symbol"),
                    target_gene_identifier=v("Target gene identifier"),
                    description=v("Description"),
                    comments=v("Comments"),
                )
            )

        # Screen-level records, each built when its section of the Screen sheet has a value.
        samples_of_screen = scr(SCREEN, "Sample")
        instrument = None
        if screen_sheet.has_values(MICROSCOPE):
            name = scr(MICROSCOPE, "Name") or "microscope"
            instrument = _record(
                id=self.mint(f"instrument/{slug(name)}"),
                component_type="MIMImagingInstrument",
                title=scr(MICROSCOPE, "Name"),
                manufacturer=scr(MICROSCOPE, "Manufacturer"),
                model_number=scr(MICROSCOPE, "Model number"),
                description=scr(MICROSCOPE, "Description"),
                comments=scr(MICROSCOPE, "Comment"),
            )
        channel_rows = self.table("Channels", CHANNELS)
        image_data_id = (
            self.mint(f"imagedata/{screen_key}") if screen_sheet.has_values(IMAGE_DATA) or channel_rows else None
        )
        acquisition = None
        if screen_sheet.has_values(ACQUISITION):
            acquisition = _record(
                id=self.mint(f"acquisition/{screen_key}"),
                process_type="MIMImageAcquisition",
                title=scr(ACQUISITION, "Title"),
                description=scr(ACQUISITION, "Description"),
                assay_reference=screen_id,
                protocol=scr(ACQUISITION, "Protocol"),
                imaging_method=scr(ACQUISITION, "Imaging method"),
                instrument=instrument["id"] if instrument else None,
                input_materials=samples_of_screen,
                output_data=[image_data_id] if image_data_id else None,
            )
        acquisition_id = acquisition["id"] if acquisition else None
        image_data = None
        if image_data_id:
            channels = []
            for row in channel_rows:
                v = lambda header, row=row: self.value(row, _by_header(CHANNELS, header))  # noqa: E731
                index = v("Index")
                if index is None:
                    self.problem(f"Channels!A{row.number}", "Index is required")
                    continue
                channels.append(
                    _record(
                        id=self.mint(f"channel/{screen_key}/ch-{index}"),
                        channel_index=index,
                        is_transmission_channel=v("Transmission channel"),
                        visualization_method=v("Visualization method"),
                        visualized_entity=v("Visualized entity"),
                        title=v("Label"),
                        comments=v("Comments"),
                    )
                )
            image_data = _record(
                id=image_data_id,
                asset_type="MIMImageData",
                title=scr(IMAGE_DATA, "Title"),
                description=scr(IMAGE_DATA, "Description"),
                assay_reference=screen_id,
                acquisition=acquisition_id,
                location=scr(IMAGE_DATA, "Location"),
                size_x=scr(IMAGE_DATA, "Size X"),
                size_y=scr(IMAGE_DATA, "Size Y"),
                size_z=scr(IMAGE_DATA, "Size Z"),
                size_c=scr(IMAGE_DATA, "Size C"),
                size_t=scr(IMAGE_DATA, "Size T"),
                channels=channels,
                comments=scr(IMAGE_DATA, "Comment"),
            )
        library = None
        if screen_sheet.has_values(LIBRARY):
            library = _record(
                id=self.mint(f"library/{screen_key}"),
                title=scr(LIBRARY, "Title"),
                version=scr(LIBRARY, "Version"),
                library_type=scr(LIBRARY, "Library type"),
                manufacturer=scr(LIBRARY, "Manufacturer"),
                experimental_conditions=scr(LIBRARY, "Experimental conditions"),
                quality_control_description=scr(LIBRARY, "Quality control description"),
                library_file=library_file,
                description=scr(LIBRARY, "Description"),
                comments=scr(LIBRARY, "Comment"),
            )
        treatment_type = scr(TREATMENTS, "Treatment type")
        treatment_protocol = scr(TREATMENTS, "Treatment protocol")

        plates, plate_by_name = [], {}
        for row in self.table("Plates", PLATES):
            v = lambda header, row=row: self.value(row, _by_header(PLATES, header))  # noqa: E731
            name = self.name(row, PLATES[0], "Plates", "plate")
            if not name:
                continue
            identifier = self.mint(f"plate/{screen_key}/{slug(name)}")
            self.names["plate"][name] = identifier
            plate = _record(
                id=identifier,
                title=name,
                description=v("Description"),
                plate_type=v("Plate type"),
                plate_format=v("Plate format"),
                replicate_id=v("Replicate"),
                manufacturer=v("Manufacturer"),
                catalog_number=v("Catalog number"),
                lot_number=v("Lot number"),
                comments=v("Comments"),
            )
            plate["wells"] = []
            plates.append(plate)
            plate_by_name[identifier] = plate

        treatments: list[dict] = []
        treatment_ids: dict[tuple, str] = {}
        for row in self.table("Wells", WELLS):
            v = lambda header, row=row: self.value(row, _by_header(WELLS, header))  # noqa: E731
            plate_id = v("Plate")
            address = v("Well")
            if not address:
                self.problem(f"Wells!B{row.number}", "Well is required")
            if not plate_id or not address:
                if not row.cells.get("plate"):
                    self.problem(f"Wells!A{row.number}", "Plate is required")
                continue
            plate_key = plate_id[len(namespace + "plate/"):]
            well_id = f"{namespace}well/{plate_key}/{slug(address)}"
            if well_id in self.used:
                self.problem(f"Wells!B{row.number}", f"well {address} of this plate is listed twice")
                continue
            self.used.add(well_id)
            treatment_id = None
            treatment_name = v("Treatment")
            if treatment_name:
                reagent_name = _text(row.cells["reagent"][1]) if "reagent" in row.cells else treatment_name
                reagent_id = self.reference("reagent", reagent_name, row.cells.get("reagent", (
                    f"Wells!C{row.number}", None))[0])
                dose, duration = v("Dose"), v("Duration")
                dose_unit, duration_unit = v("Dose unit"), v("Duration unit")
                key = (treatment_name, reagent_id, dose, _term_key(dose_unit), duration, _term_key(duration_unit))
                if key not in treatment_ids:
                    treatment_ids[key] = self.mint(f"treatment/{screen_key}/{slug(treatment_name)}")
                    treatments.append(
                        _record(
                            id=treatment_ids[key],
                            process_type="MIMScreenTreatment",
                            assay_reference=screen_id,
                            title=treatment_name,
                            treatment_type=treatment_type,
                            reagent=reagent_id,
                            protocol=treatment_protocol,
                            dose=_quantity_value(dose, dose_unit),
                            duration=_quantity_value(duration, duration_unit),
                        )
                    )
                treatment_id = treatment_ids[key]
            elif "reagent" in row.cells or "dose" in row.cells or "duration" in row.cells:
                self.problem(f"Wells!C{row.number}", "a reagent, dose or duration needs a treatment name")
            row_coordinate, column_coordinate = _well_coordinates(address)
            plate_by_name[plate_id]["wells"].append(
                _record(
                    id=well_id,
                    title=address,
                    well_address=address,
                    row_coordinate=row_coordinate,
                    column_coordinate=column_coordinate,
                    well_role=v("Well role"),
                    replicate_id=v("Replicate"),
                    sample_reference=v("Cell line"),
                    image_acquisition=acquisition_id,
                    treatments=[treatment_id] if treatment_id else None,
                    comments=v("Remarks"),
                )
            )
        for plate in plates:
            if not plate["wells"]:
                del plate["wells"]

        # The project hierarchy.
        study_internal_id = inv(STUDY, "Internal ID")
        study_id = self.mint(f"study/{slug(study_internal_id or inv(STUDY, 'Title') or '')}")
        screen = _record(
            id=screen_id,
            study_reference=study_id,
            assay_category="MIMScreen",
            internal_id=screen_internal_id,
            title=scr(SCREEN, "Title"),
            description=scr(SCREEN, "Description"),
            assay_type=scr(SCREEN, "Assay type"),
            technology_type=scr(SCREEN, "Technology type"),
            declared_number_of_biological_replicates=scr(SCREEN, "Number of biological replicates"),
            declared_number_of_plates=scr(SCREEN, "Number of plates"),
            sites_per_well=scr(SCREEN, "Sites per well"),
            external_references=scr(SCREEN, "External reference"),
            comments=scr(SCREEN, "Comment"),
            library=library["id"] if library else None,
            samples=samples_of_screen,
            processes=[acquisition] if acquisition else None,
            plates=plates,
        )
        study = _record(
            id=study_id,
            internal_id=study_internal_id,
            title=inv(STUDY, "Title"),
            description=inv(STUDY, "Description"),
            keywords=inv(STUDY, "Keyword"),
            study_type=inv(STUDY, "Study type"),
            comments=inv(STUDY, "Comment"),
            assays=[screen],
        )
        investigation_internal_id = inv(INVESTIGATION, "Internal ID")
        contributor_ids = inv(INVESTIGATION, "Contributor") or []
        for person_id, (where, _) in roles_of.items():
            if person_id not in contributor_ids:
                self.problem(where, "Roles are the person's roles in the investigation; name the person as a "
                             "Contributor on the Project sheet")
        investigation = _record(
            id=self.mint(f"investigation/{slug(investigation_internal_id or inv(INVESTIGATION, 'Title') or '')}"),
            internal_id=investigation_internal_id,
            title=inv(INVESTIGATION, "Title"),
            description=inv(INVESTIGATION, "Description"),
            contact_person=inv(INVESTIGATION, "Contact person"),
            contributors=[_record(agent=i, roles=roles_of.get(i, ("", []))[1]) for i in contributor_ids],
            comments=inv(INVESTIGATION, "Comment"),
            studies=[study],
        )
        project_title = inv(PROJECT, "Title") or ""
        project = _record(
            id=self.mint(f"project/{slug(project_title)}"),
            title=project_title,
            description=inv(PROJECT, "Description"),
            web_link=inv(PROJECT, "Web link"),
            institutions=inv(PROJECT, "Institution"),
            members=[_record(agent=i) for i in inv(PROJECT, "Member") or []],
            comments=inv(PROJECT, "Comment"),
            investigations=[investigation],
        )
        conforms_to = pkg(PACKAGE, "Conforms to")
        profile = None
        if conforms_to:
            profile = _record(id=f"{namespace}profile-metadata/{package_name}", conforms_to=conforms_to)
        return _record(
            id=f"{namespace}package/{package_name}",
            title=pkg(PACKAGE, "Title"),
            description=pkg(PACKAGE, "Description"),
            version=pkg(PACKAGE, "Version"),
            comments=pkg(PACKAGE, "Comment"),
            project=project,
            agents=people,
            institutions=institutions,
            protocols=protocols,
            samples=samples,
            sample_characteristic_definitions=definitions,
            organisms=organisms,
            data_files=data_files,
            imaging_instruments=[instrument] if instrument else None,
            image_data_files=[image_data] if image_data else None,
            screening_libraries=[library] if library else None,
            screening_reagents=reagents,
            screen_treatments=treatments,
            profile_specific_metadata=[profile] if profile else None,
        )


def _agents(contributions: Any) -> list[Any]:
    """The agents of a list of contributions (records with an agent and the agent's roles)."""
    return [c.get("agent") if isinstance(c, dict) else c for c in contributions or []]


def _by_header(columns: list[Column], header: str) -> Column:
    key = _header_key(header)
    return next(column for column in columns if column.key == key)


def _term_key(term: dict | None) -> tuple[str, str] | None:
    return (term["curie"], term["label"]) if term else None


def _quantity_value(number: float | None, unit: dict | None) -> dict | None:
    if number is None:
        return None
    return _record(value_type="MIMQuantityValue", numeric_value=number, unit=unit)


def read_workbook(source: str | Path | io.IOBase, warnings: list[str] | None = None,
                  namespace: str | None = None) -> dict:
    """Read an HCS workbook into a package (a dict shaped like the example YAML).

    Raises :class:`WorkbookError` listing every problem found, so that all of them can be fixed at once.
    Recommended fields that are empty are not problems: give a list as ``warnings`` to receive them,
    as 'Sheet!cell: message'. ``namespace`` is the identifier namespace, instead of the one on the
    workbook's hidden Package sheet (default https://example.org/).
    """
    workbook = openpyxl.load_workbook(source, read_only=True, data_only=True)
    try:
        reader = _Reader(workbook, namespace)
        package = reader.read()
    finally:
        workbook.close()
    if warnings is not None:
        warnings.extend(reader.warnings)
    if reader.problems:
        raise WorkbookError(reader.problems)
    return package


# ----------------------------------------------------------------------------- round trip


def _normalized(value: Any) -> Any:
    if isinstance(value, dict):
        items = ((key, _normalized(item)) for key, item in value.items())
        return {key: item for key, item in items if not _is_empty(item)}
    if isinstance(value, list):
        return [_normalized(item) for item in value]
    return value


def _short(value: Any) -> str:
    text = repr(value)
    return text if len(text) <= 80 else text[:77] + "..."


def _differences(before: Any, after: Any, path: str, out: list[str]) -> None:
    if isinstance(before, dict) and isinstance(after, dict):
        for key, value in before.items():
            if key not in after:
                out.append(f"{path}/{key}: lost {_short(value)}")
            else:
                _differences(value, after[key], f"{path}/{key}", out)
        for key, value in after.items():
            if key not in before:
                out.append(f"{path}/{key}: added {_short(value)}")
    elif isinstance(before, list) and isinstance(after, list):
        for index in range(max(len(before), len(after))):
            if index >= len(after):
                out.append(f"{path}/{index}: lost {_short(before[index])}")
            elif index >= len(before):
                out.append(f"{path}/{index}: added {_short(after[index])}")
            else:
                _differences(before[index], after[index], f"{path}/{index}", out)
    else:
        numbers = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (before, after))
        if before != after or (not numbers and type(before) is not type(after)):
            out.append(f"{path}: {_short(before)} became {_short(after)}")


def check_round_trip(package: dict) -> list[str]:
    """Write a package as a workbook, read it back, and list what differs (empty: nothing is lost)."""
    buffer = io.BytesIO()
    write_workbook(package, buffer)
    buffer.seek(0)
    try:
        read_back = read_workbook(buffer)
    except WorkbookError as error:
        return [f"the written workbook cannot be read back: {problem}" for problem in error.problems]
    out: list[str] = []
    _differences(_normalized(package), _normalized(read_back), "", out)
    return out


# ----------------------------------------------------------------------------- command line


def _load_yaml(path: Path) -> dict:
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return yaml.load(path.read_text(encoding="utf-8"), Loader=loader)


class _NoAliasDumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


def dump_package(package: dict, source_name: str = "") -> str:
    """The package as YAML, as the reader writes it."""
    header = "# MIM HCS metadata package read from an HCS workbook"
    header += f": {source_name}\n" if source_name else "\n"
    header += "# Schema entry point: schemas/mim.yaml\n# Target class: MIMHCSPackage\n"
    body = yaml.dump(package, Dumper=_NoAliasDumper, sort_keys=False, allow_unicode=True, width=120)
    return header + body


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m mim_schema.workbook", description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    write = commands.add_parser("write", help="write a package (YAML) as an HCS workbook")
    write.add_argument("package", type=Path)
    write.add_argument("workbook", type=Path)
    read = commands.add_parser("read", help="read an HCS workbook into a package (YAML)")
    read.add_argument("workbook", type=Path)
    read.add_argument("package", type=Path)
    read.add_argument("--namespace", metavar="IRI",
                      help="identifier namespace, instead of the one on the workbook's hidden Package sheet")
    check = commands.add_parser("check", help="check that packages survive a workbook round trip")
    check.add_argument("packages", type=Path, nargs="+")
    template = commands.add_parser("template", help="write an empty HCS workbook")
    template.add_argument("workbook", type=Path)
    args = parser.parse_args(argv)

    if args.command == "template":
        write_template(args.workbook)
        print(f"Wrote {args.workbook}")
        return 0
    if args.command == "read":
        warnings: list[str] = []
        try:
            package = read_workbook(args.workbook, warnings, args.namespace)
        except WorkbookError as error:
            print(error, file=sys.stderr)
            return 1
        finally:
            for line in warnings:
                print(f"warning: {line}", file=sys.stderr)
        args.package.write_text(dump_package(package, args.workbook.name), encoding="utf-8")
        print(f"Wrote {args.package}")
        return 0
    if args.command == "write":
        package = _load_yaml(args.package)
        write_workbook(package, args.workbook)
        print(f"Wrote {args.workbook}")
        lost = check_round_trip(package)
        for line in lost:
            print(f"not in the workbook: {line}", file=sys.stderr)
        return 1 if lost else 0
    failed = 0
    for path in args.packages:
        lost = check_round_trip(_load_yaml(path))
        print(f"{'OK' if not lost else 'LOSSY'} {path}" + ("" if not lost else f" ({len(lost)} differences)"))
        for line in lost[:50]:
            print(f"  {line}")
        failed += bool(lost)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
