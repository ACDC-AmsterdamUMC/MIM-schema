"""The MIHCSME converter (scripts/convert_mihcsme.py) on a small MIHCSME workbook built here: terms from the term
lists, every problem listed before anything is written, and AssayConditions read by its column names."""

from __future__ import annotations

import importlib.util
import sys

import openpyxl
import pytest
import yaml
from helpers import ROOT

from mim_schema.workbook import check_round_trip

spec = importlib.util.spec_from_file_location("convert_mihcsme", ROOT / "scripts" / "convert_mihcsme.py")
converter = importlib.util.module_from_spec(spec)
# Registered before it runs, as importlib documents: on Python 3.12 @dataclass looks the module up in sys.modules.
sys.modules[spec.name] = converter
spec.loader.exec_module(converter)

EFO, FBBI = "http://www.ebi.ac.uk/efo/EFO_", "http://purl.obolibrary.org/obo/FBbi_"
CONDITION_HEADERS = ["Plate", "Well", "Treatment", "Dose", "DoseUnit", "CellLine", "TimeTreatment(h)", "ReplID",
                     "remarks", "Gene Symbol"]
CONDITIONS = [
    ["P1", "A01", "cmpd1", 10, "uM", "HeLa", 24, 1, "", "GENE1"],
    ["P1", "A02", "DMSO_1", 0.5, "uM", "HeLa", 24, 2, "Control", ""],
    ["P1", "A03", None, None, None, None, None, 1, None, None],  # an empty well
]


def _fields(**values) -> dict[str, list[tuple]]:
    """The key/value sheets: (group, key, value[, comment]) rows; a keyword replaces the value of its key, and a
    (value, comment) pair also gives its user comment."""
    sheets = {
        "InvestigationInformation": [
            ("DataOwner", "First Name", "Ada"),
            ("DataOwner", "Last Name", "Lovelace"),
            ("DataOwner", "User name", "alovelace"),
            ("DataOwner", "Institute", "Example Institute"),
            ("InvestigationInformation", "Project ID", "Test project"),
            ("InvestigationInformation", "Investigation Title", "Test investigation"),
            ("InvestigationInformation", "Investigation internal ID", "i1"),
        ],
        "StudyInformation": [
            ("Study", "Study Title", "Test study"),
            ("Study", "Study internal ID", "s1"),
            ("Biosample", "Biosample Taxon", "NCBITAXON:9606"),
            ("Biosample", "Biosample description", "HeLa cells"),
            ("Biosample", "Biosample Organism", "Human"),
            ("Library", "Library File Name", "library.xlsx"),
            ("Library", "Library Type", "compound library"),
            ("Protocols", "treatment protocol", "treatment.docx"),
            ("Plate", "Plate type", "a plate type"),
        ],
        "AssayInformation": [
            ("Assay", "Assay Title", "Test screen"),
            ("Assay", "Assay internal ID", "a1"),
            ("Assay", "Assay Type", "high content screen"),
            ("Assay", "Assay Technology Type", "fluorescence microscopy"),
            ("ImageData", "Image number of channels", "1"),
            ("Specimen", "Channel Transmission id", "NA"),
            ("Specimen", "Channel 1 visualization method", "Hoechst 33342"),
            ("Specimen", "Channel 1 id", "1"),
        ],
    }
    for rows in sheets.values():
        for index, (group, key, *_rest) in enumerate(rows):
            if key in values:
                rows[index] = (group, key, *(values[key] if isinstance(values[key], tuple) else (values[key],)))
    return sheets


def _workbook(path, conditions=CONDITIONS, headers=CONDITION_HEADERS, **values):
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for title, rows in _fields(**values).items():
        sheet = workbook.create_sheet(title)
        if title == "InvestigationInformation":
            sheet.append(["#TemplateVersion", "LEI-MIHCSME_userTemplate_v3"])
        sheet.append(["Annotation_groups", "Key", "Value", "Comments_User"])
        for row in rows:
            sheet.append(list(row))
    for title, entries in {
        "_efo_studytypes": [("high content screen", EFO + "0007550")],
        "_efo_assaytypes": [("high content screen", EFO + "0007550")],
        "_fbbiImagingMethods": [("fluorescence microscopy", FBBI + "00000246")],
        "_fbbiVisualizationMethods": [("Hoechst 33342", FBBI + "00000052")],
    }.items():
        sheet = workbook.create_sheet(title)
        for entry in entries:
            sheet.append(list(entry))
    sheet = workbook.create_sheet("AssayConditions")
    sheet.append(["# one row per well"])
    sheet.append(headers)
    for row in conditions:
        sheet.append(row)
    workbook.save(path)
    return path


def _convert(tmp_path, *options, **workbook):
    source = _workbook(tmp_path / "screen.xlsx", **workbook)
    output = tmp_path / "screen.yaml"
    assert converter.main([str(source), str(output), *options]) == 0
    text = output.read_text(encoding="utf-8")
    return yaml.safe_load(text), text


def _wells(package: dict) -> dict[str, dict]:
    plates = package["project"]["investigations"][0]["studies"][0]["assays"][0]["plates"]
    return {well["well_address"]: well for plate in plates for well in plate["wells"]}


def test_a_workbook_is_read_by_its_column_names_and_converts_to_a_valid_package(tmp_path, validate, checker, capsys):
    package, text = _convert(tmp_path, "--plate-format", "96")
    assert validate(package, "MIMHCSPackage") == []
    assert checker.check(package, "MIMHCSPackage", strict=True) == []
    treatments = {treatment["title"]: treatment for treatment in package["screen_treatments"]}
    # The unit of TimeTreatment comes from its header, the dose unit from a synonym in the units list.
    assert treatments["cmpd1"]["duration"]["unit"] == {"curie": "UO:0000032", "label": "hour"}
    assert treatments["cmpd1"]["dose"]["unit"] == {"curie": "UO:0000064", "label": "micromolar"}
    assert package["screening_libraries"][0]["library_type"] == {"curie": "EFO:0007569", "label": "compound library"}
    assert package["organisms"][0]["taxon"] == {"curie": "NCBITaxon:9606", "label": "Homo sapiens"}
    wells = _wells(package)
    assert wells["A02"]["well_role"] == {"curie": "EFO:0001461", "label": "control"}
    assert "treatments" not in wells["A03"] and "sample_reference" not in wells["A03"]
    # The wells of P1 have the ReplIDs 1 and 2, so the plate has none.
    plate = package["project"]["investigations"][0]["studies"][0]["assays"][0]["plates"][0]
    assert "replicate_id" not in plate and [w["replicate_id"] for w in wells.values()] == ["1", "2", "1"]
    assert "warning: AssayConditions columns not read: Gene Symbol" in capsys.readouterr().err
    assert "# - Not read: the AssayConditions columns Gene Symbol." in text
    assert "# - The TimeTreatment header gives its unit: hour (UO:0000032)." in text
    assert check_round_trip(package) == []


def test_each_cell_line_is_a_sample_with_the_biosample_fields(tmp_path, validate, checker):
    conditions = [row.copy() for row in CONDITIONS]
    conditions[1][5] = "HEK293"
    package, text = _convert(tmp_path, conditions=conditions,
                             **{"Biosample description": ("Two cell lines", "as described")})
    assert validate(package, "MIMHCSPackage") == []
    assert checker.check(package, "MIMHCSPackage", strict=True) == []
    samples = {sample["title"]: sample for sample in package["samples"]}
    assert list(samples) == ["HeLa", "HEK293"]
    for sample in samples.values():
        assert sample["description"] == "Two cell lines" and sample["organism"] == package["organisms"][0]["id"]
    screen = package["project"]["investigations"][0]["studies"][0]["assays"][0]
    assert screen["samples"] == screen["processes"][0]["input_materials"] == [s["id"] for s in samples.values()]
    wells = _wells(package)
    assert [wells[address].get("sample_reference") for address in ("A01", "A02", "A03")] == [
        samples["HeLa"]["id"], samples["HEK293"]["id"], None]
    # The comment on a Biosample field belongs to every sample, so it is a package comment.
    assert "MIHCSME comment on Biosample description: as described" in package["comments"]
    assert "comments" not in samples["HeLa"]
    assert "# - AssayConditions names 2 cell lines (HeLa, HEK293), each a sample." in text
    assert check_round_trip(package) == []


def test_cell_lines_that_give_one_identifier_are_a_problem(tmp_path):
    conditions = [row.copy() for row in CONDITIONS]
    conditions[1][5] = "hela"
    source = _workbook(tmp_path / "screen.xlsx", conditions=conditions)
    with pytest.raises(SystemExit) as stop:
        converter.main([str(source), str(tmp_path / "screen.yaml")])
    assert ("AssayConditions!F3, AssayConditions!F4: the CellLine values 'HeLa' and 'hela' give one sample "
            "identifier, https://example.org/sample/hela") in str(stop.value)


def test_every_problem_is_listed_once_before_anything_is_written(tmp_path):
    conditions = [row.copy() for row in CONDITIONS]
    conditions[0][4] = conditions[1][4] = "nmol"
    source = _workbook(tmp_path / "screen.xlsx", conditions=conditions, **{
        "Library Type": "siRNA librar", "Biosample Taxon": "NCBITAXON:9913", "Image number of channels": "two"})
    output = tmp_path / "screen.yaml"
    with pytest.raises(SystemExit) as stop:
        converter.main([str(source), str(output)])
    message = str(stop.value)
    assert message.startswith("Cannot convert screen.xlsx: 4 problems.")
    assert "AssayInformation!C6: Image number of channels must be a whole number, not 'two'" in message
    assert "StudyInformation!C4: 'NCBITAXON:9913' is not in the taxa list" in message
    assert "StudyInformation!C8: 'siRNA librar' is not in the library_types list" in message
    assert "AssayConditions!E3 and 1 more cell: 'nmol' is not in the units list" in message
    assert not output.exists()


def test_terms_come_from_the_foundation_bioimaging_and_hcs_term_lists(tmp_path):
    conditions = [row.copy() for row in CONDITIONS]
    conditions[0][4] = "ug/ml"  # a unit, foundation_terms.yaml
    conditions[1][8] = "Vehicle Control"  # a well role, hcs_terms.yaml (the well has DMSO)
    source = _workbook(tmp_path / "screen.xlsx", conditions=conditions,
                       **{"Library Type": "siRNA library", "Biosample Taxon": "NCBITAXON:10090",
                          "Biosample Organism": "Mouse", "Biosample description": "mouse cells"})
    workbook = openpyxl.load_workbook(source)
    workbook["AssayInformation"].append(["Protocols", "Imaging protocol", "imaging.docx"])  # bioimaging_terms.yaml
    workbook.save(source)
    output = tmp_path / "screen.yaml"
    assert converter.main([str(source), str(output)]) == 0
    package = yaml.safe_load(output.read_text(encoding="utf-8"))
    treatments = {treatment["title"]: treatment for treatment in package["screen_treatments"]}
    assert treatments["cmpd1"]["dose"]["unit"] == {"curie": "UO:0000274", "label": "microgram per milliliter"}
    assert package["organisms"][0]["taxon"] == {"curie": "NCBITaxon:10090", "label": "Mus musculus"}
    assert _wells(package)["A02"]["well_role"] == {"curie": "NCIT:C184728", "label": "Vehicle Control"}
    assert package["screening_libraries"][0]["library_type"] == {"curie": "EFO:0007564", "label": "siRNA library"}
    protocol_types = {protocol["title"]: protocol["protocol_type"] for protocol in package["protocols"]}
    assert protocol_types == {
        "treatment protocol": {"curie": "EFO:0003969", "label": "treatment protocol"},
        "Imaging protocol": {"curie": "EFO:0920094", "label": "imaging protocol"},
    }


def test_a_cell_may_give_its_term_as_label_and_curie(tmp_path):
    package, _ = _convert(tmp_path, **{"Library Type": "siRNA library [EFO:0007564]"})
    assert package["screening_libraries"][0]["library_type"] == {"curie": "EFO:0007564", "label": "siRNA library"}


def test_a_well_listed_twice_is_a_problem(tmp_path):
    conditions = [row.copy() for row in CONDITIONS] + [CONDITIONS[0].copy()]
    source = _workbook(tmp_path / "screen.xlsx", conditions=conditions)
    with pytest.raises(SystemExit) as stop:
        converter.main([str(source), str(tmp_path / "screen.yaml")])
    assert "AssayConditions lists 1 well more than once: A01 of P1" in str(stop.value)


def test_the_unit_of_a_timetreatment_header_must_agree_with_the_option(tmp_path):
    source = _workbook(tmp_path / "screen.xlsx")
    with pytest.raises(SystemExit) as stop:
        converter.main([str(source), str(tmp_path / "screen.yaml"), "--duration-unit", "minute [UO:0000031]"])
    assert "--duration-unit gives minute, but the TimeTreatment header gives h (hour)" in str(stop.value)
