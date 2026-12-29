"""The HCS workbook: lossless round trip of the test package, identifiers built from names, the reader's checks,
and the committed empty workbook."""

from __future__ import annotations

import copy
import io

import openpyxl
import pytest
import yaml
from helpers import ROOT, TEST_PACKAGE

from mim_schema.workbook import (
    HIDDEN_SHEETS,
    SHEET_ORDER,
    TERM_FILES,
    TERM_LISTS,
    WorkbookError,
    check_round_trip,
    main,
    read_workbook,
    write_template,
    write_workbook,
)


def _load(path):
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return yaml.load(path.read_text(encoding="utf-8"), Loader=loader)


TEMPLATE = ROOT / "templates" / "bioimaging" / "hcs" / "MIM_HCS_workbook.xlsx"


@pytest.fixture(scope="module")
def five_wells() -> dict:
    return _load(TEST_PACKAGE)


def _written(package: dict) -> openpyxl.Workbook:
    buffer = io.BytesIO()
    write_workbook(package, buffer)
    buffer.seek(0)
    return openpyxl.load_workbook(buffer)


def _saved(workbook: openpyxl.Workbook) -> io.BytesIO:
    buffer = io.BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return buffer


def _read(workbook: openpyxl.Workbook) -> dict:
    return read_workbook(_saved(workbook))


def _screen(package: dict) -> dict:
    return package["project"]["investigations"][0]["studies"][0]["assays"][0]


def _identifiers(value, found=None) -> list[str]:
    found = [] if found is None else found
    if isinstance(value, dict):
        if isinstance(value.get("id"), str):
            found.append(value["id"])
        for item in value.values():
            _identifiers(item, found)
    elif isinstance(value, list):
        for item in value:
            _identifiers(item, found)
    return found


def test_test_package_round_trip_is_lossless(five_wells):
    assert check_round_trip(five_wells) == []


def test_read_back_package_is_valid(five_wells, validate, checker):
    package = _read(_written(five_wells))
    assert validate(package, "MIMHCSPackage") == []
    assert checker.check(package, "MIMHCSPackage", strict=True) == []


def test_command_line_check_passes_for_the_test_package(capsys):
    assert main(["check", str(TEST_PACKAGE)]) == 0
    assert capsys.readouterr().out.startswith("OK ")


def test_tables_have_no_identifier_columns(five_wells):
    workbook = _written(five_wells)
    assert workbook.sheetnames == SHEET_ORDER
    for title in ("People", "Samples", "Protocols", "Channels", "Library", "Plates", "Wells"):
        headers = [str(cell.value or "").replace("*", "").strip().lower() for cell in workbook[title][1]]
        assert not {"id", "identifier"} & set(headers), title


def test_headers_mark_required_slots_and_carry_schema_descriptions(five_wells, schema_view):
    sheet = _written(five_wells)["Wells"]
    assert [cell.value for cell in sheet[1]][:2] == ["Plate *", "Well *"]
    assert sheet["B2"].value == schema_view.induced_slot("well_address", "MIMWell").description
    assert sheet["B3"].value == "K09"  # data starts on row 3


def test_the_project_comes_first_and_the_terms_and_package_sheets_are_hidden(five_wells):
    workbook = _written(five_wells)
    assert workbook.sheetnames[:2] == ["Start here", "Project"]
    assert workbook["Project"]["A2"].value == "Project"
    assert {sheet.title for sheet in workbook.worksheets if sheet.sheet_state == "hidden"} == set(HIDDEN_SHEETS)
    assert workbook["Package"]["B2"].value == "Identifier namespace"
    assert workbook["Package"]["C3"].value == "20230120-v3h-lei-mihcsme-imv01smv03amv01"


def test_identifiers_are_built_under_the_given_namespace(five_wells):
    workbook = _written(five_wells)
    workbook["Package"]["C2"] = "https://data.example.net/hcs/"
    package = _read(workbook)
    identifiers = _identifiers(package)
    assert identifiers and all(i.startswith("https://data.example.net/hcs/") for i in identifiers)
    assert package["id"] == "https://data.example.net/hcs/package/20230120-v3h-lei-mihcsme-imv01smv03amv01"
    assert _screen(package)["plates"][0]["wells"][0]["id"] == (
        "https://data.example.net/hcs/well/amv01/20190207-p1-kin1/k09"
    )
    # The reader's namespace option overrides the Package sheet.
    package = read_workbook(_saved(workbook), namespace="https://other.example.net/")
    assert all(i.startswith("https://other.example.net/") for i in _identifiers(package))
    with pytest.raises(WorkbookError) as error:
        read_workbook(_saved(workbook), namespace="https://w3id.org/mim/v0/")
    assert error.value.problems == ["namespace option: Identifier namespace must not be under https://w3id.org/mim/"]


def test_without_a_package_sheet_the_package_is_named_by_the_screen(five_wells, validate):
    workbook = _written(five_wells)
    del workbook["Package"]
    package = _read(workbook)
    assert package["id"] == "https://example.org/package/amv01"
    assert _screen(package)["id"] == "https://example.org/screen/amv01"
    assert validate(package, "MIMHCSPackage") == []


def test_internal_ids_are_kept_as_written_and_identifiers_use_them_in_lower_case(five_wells):
    package = _read(_written(five_wells))
    investigation = package["project"]["investigations"][0]
    study = investigation["studies"][0]
    screen = _screen(package)
    assert (investigation["internal_id"], study["internal_id"], screen["internal_id"]) == ("iMV01", "sMV03", "aMV01")
    assert investigation["id"].endswith("/investigation/imv01")
    assert study["id"].endswith("/study/smv03")
    assert screen["id"].endswith("/screen/amv01")


def test_wells_with_the_same_treatment_share_one_record(five_wells):
    workbook = _written(five_wells)
    workbook["Wells"]["C4"] = "S2549"  # the second well now gets the first well's treatment
    package = _read(workbook)
    wells = _screen(package)["plates"][0]["wells"]
    assert [t["id"] for t in package["screen_treatments"]] == [
        "https://example.org/treatment/amv01/s2549",
        "https://example.org/treatment/amv01/tunicamycin-c1a",
        "https://example.org/treatment/amv01/dmso-1",
    ]
    assert wells[0]["treatments"] == wells[1]["treatments"] == ["https://example.org/treatment/amv01/s2549"]


def test_a_second_dose_of_a_treatment_gets_its_own_record(five_wells):
    workbook = _written(five_wells)
    workbook["Wells"]["C4"] = "S2549"
    workbook["Wells"]["E4"] = 10
    package = _read(workbook)
    treatments = package["screen_treatments"][:2]
    assert [t["id"] for t in treatments] == [
        "https://example.org/treatment/amv01/s2549",
        "https://example.org/treatment/amv01/s2549-2",
    ]
    assert [t["dose"]["numeric_value"] for t in treatments] == [50.0, 10.0]


def test_terms_are_read_as_listed_label_label_with_curie_or_listed_curie(five_wells):
    workbook = _written(five_wells)
    wells = workbook["Wells"]
    wells["F3"] = "micromolar"  # the Units list on the Terms sheet gives its CURIE
    wells["F4"] = "nanomolar [UO:0000065]"
    wells["H3"] = "UO:0000031"  # a CURIE in the Units list gives its label
    treatments = _read(workbook)["screen_treatments"]
    assert [t["dose"]["unit"] for t in treatments[:2]] == [
        {"curie": "UO:0000064", "label": "micromolar"},
        {"curie": "UO:0000065", "label": "nanomolar"},
    ]
    assert treatments[0]["duration"]["unit"] == {"curie": "UO:0000031", "label": "minute"}


def test_the_term_files_join_into_lists_without_repeated_labels_or_curies():
    joined: dict[str, list[dict]] = {}
    for name in TERM_FILES:
        lists = _load(ROOT / "mim_schema" / "data" / name)["lists"]
        assert set(lists) <= set(TERM_LISTS), name
        for key, block in lists.items():
            joined.setdefault(key, []).extend(block["terms"])
    for key, terms in joined.items():
        labels, curies = [term["label"] for term in terms], [term["curie"] for term in terms]
        assert len(set(labels)) == len(labels) and len(set(curies)) == len(curies), key
    # The foundation lists come first, then those of the bioimaging and HCS profiles.
    protocol_types = [term["label"] for term in joined["protocol_types"]]
    assert protocol_types.index("growth protocol") < protocol_types.index("imaging protocol")
    assert protocol_types.index("imaging protocol") < protocol_types.index("HCS library protocol")


def test_reader_reports_every_problem_with_its_cell(five_wells):
    workbook = _written(five_wells)
    workbook["Wells"]["A3"] = "no such plate"
    workbook["Wells"]["F4"] = "furlong"
    workbook["Channels"]["A3"] = "first"
    with pytest.raises(WorkbookError) as error:
        _read(workbook)
    problems = error.value.problems
    assert any(p.startswith("Wells!A3: 'no such plate' is not a name on the Plates sheet") for p in problems)
    assert any(p.startswith("Wells!F4: 'furlong' is not in the Units list") for p in problems)
    assert any(p.startswith("Channels!A3: Index must be a whole number") for p in problems)


def test_an_organism_keeps_its_common_name_and_has_only_one(five_wells):
    workbook = _written(five_wells)
    samples = workbook["Samples"]
    headers = [cell.value for cell in samples[1]]
    name_column = headers.index("Organism common name") + 1
    assert samples.cell(3, name_column).value == "Human"
    assert _read(workbook)["organisms"][0]["common_name"] == "Human"
    # A second sample of the same organism that gives it another common name.
    for column in range(1, len(headers) + 1):
        samples.cell(4, column).value = samples.cell(3, column).value
    samples.cell(4, 1).value = "HepG2 clone 2"
    samples.cell(4, name_column).value = "man"
    with pytest.raises(WorkbookError) as error:
        _read(workbook)
    letter = openpyxl.utils.get_column_letter(name_column)
    assert f"Samples!{letter}4: Homo sapiens already has the common name 'Human'" in error.value.problems


def test_project_investigation_screen_and_sample_keep_their_comments(five_wells):
    package = copy.deepcopy(five_wells)

    def commented(found: dict) -> list:
        investigation = found["project"]["investigations"][0]
        return [found["project"], investigation, _screen(found), found["samples"][0]]

    for index, record in enumerate(commented(package)):
        record["comments"] = [f"comment {index}", f"second comment {index}"]
    assert check_round_trip(package) == []
    read = _read(_written(package))
    assert [record.get("comments") for record in commented(read)] == [
        [f"comment {index}", f"second comment {index}"] for index in range(4)
    ]


def test_recommended_fields_are_marked_and_empty_ones_are_warnings(five_wells):
    workbook = _written(five_wells)

    def headers(sheet):
        return [cell.value for cell in workbook[sheet][1]]

    assert "Material type (recommended)" in headers("Samples")
    assert "Plate format (recommended)" in headers("Plates")
    assert "Document format (recommended)" in headers("Protocols")
    assert {"Dose unit (recommended)", "Duration unit (recommended)"} <= set(headers("Wells"))
    warnings: list[str] = []
    read_workbook(_saved(workbook), warnings)
    assert warnings == ["Protocols!D3: Document format is recommended; empty in 6 rows"]  # every protocol's document
    material = headers("Samples").index("Material type (recommended)") + 1
    workbook["Samples"].cell(3, material).value = None
    duration_unit = headers("Wells").index("Duration unit (recommended)") + 1
    workbook["Wells"].cell(4, duration_unit).value = None
    warnings = []
    package = read_workbook(_saved(workbook), warnings)  # warnings do not stop the reader
    letter = openpyxl.utils.get_column_letter
    assert f"Samples!{letter(material)}3: Material type is recommended" in warnings
    assert f"Wells!{letter(duration_unit)}4: Duration unit is recommended" in warnings
    assert "material_type" not in package["samples"][0]


def test_round_trip_reports_what_the_workbook_cannot_hold(five_wells):
    package = copy.deepcopy(five_wells)
    _screen(package)["screen_stage"] = {"curie": "EFO:0000001", "label": "primary screen"}
    # The People sheet holds the roles of the investigation's contributors only.
    package["project"]["members"][0]["roles"] = [{"curie": "CREDIT:00000001", "label": "conceptualization role"}]
    lost = check_round_trip(package)
    assert [line.split(": ", 1)[0] for line in lost] == [
        "/project/members/0/roles",
        "/project/investigations/0/studies/0/assays/0/screen_stage",
    ]


def test_roles_on_the_people_sheet_are_the_roles_in_the_investigation(five_wells):
    workbook = _written(five_wells)
    people = workbook["People"]
    roles = [cell.value for cell in people[1]].index("Roles") + 1
    people.cell(3, roles).value = "conceptualization role; data curation role"
    package = _read(workbook)
    assert package["project"]["investigations"][0]["contributors"] == [
        {"agent": "https://example.org/agent/vlasveldmp", "roles": [
            {"curie": "CREDIT:00000001", "label": "conceptualization role"},
            {"curie": "CREDIT:00000002", "label": "data curation role"},
        ]},
    ]
    assert "roles" not in package["agents"][0]
    assert check_round_trip(package) == []
    people.cell(4, 1).value = "A. Colleague"  # not a contributor of the investigation
    people.cell(4, roles).value = "data curation role"
    with pytest.raises(WorkbookError) as error:
        _read(workbook)
    letter = openpyxl.utils.get_column_letter(roles)
    assert error.value.problems == [
        f"People!{letter}4: Roles are the person's roles in the investigation; name the person as a Contributor "
        "on the Project sheet",
    ]


def test_text_that_looks_like_a_formula_stays_text(five_wells):
    package = copy.deepcopy(five_wells)
    package["description"] = "=1+1"
    assert check_round_trip(package) == []


def test_template_has_every_sheet_and_reports_the_missing_required_fields(tmp_path):
    path = tmp_path / "template.xlsx"
    write_template(path)
    assert openpyxl.load_workbook(path).sheetnames == SHEET_ORDER
    with pytest.raises(WorkbookError) as error:
        read_workbook(path)
    assert sorted(problem.split(": ", 1)[1] for problem in error.value.problems) == [
        "Internal ID (Screen) is required",
        "Title (Project) is required",
    ]


def test_protocols_are_named_by_their_title_and_an_sop_names_its_document(five_wells):
    workbook = _written(five_wells)
    sheet = workbook["Protocols"]
    assert [cell.value for cell in sheet[1]][:5] == [
        "Name *", "Protocol type", "Document", "Document format (recommended)", "Document location"]
    assert [row[0] for row in sheet.iter_rows(min_row=3, max_col=1, values_only=True) if row[0]] == [
        "HCS library protocol",
        "growth protocol",
        "treatment protocol",
        "HCS data analysis protocol",
        "Imaging protocol",
        "Sample preparation protocol",
    ]
    sheet["C8"] = None  # the sample preparation protocol, which has no type, now has no document either
    protocols = {p["title"]: p for p in _read(workbook)["protocols"]}
    sample_preparation = protocols["Sample preparation protocol"]
    assert sample_preparation["id"] == "https://example.org/protocol/amv01/sample-preparation-protocol"
    assert sample_preparation["asset_type"] == "MIMProtocol"
    assert "protocol_type" not in sample_preparation and "file" not in sample_preparation
    imaging = protocols["Imaging protocol"]
    assert imaging["asset_type"] == "MIMSOP"
    assert imaging["file"] == "https://example.org/datafile/sop-fdakiscreen-docx"
    assert imaging["protocol_type"] == {"curie": "EFO:0920094", "label": "imaging protocol"}


def test_protocols_that_share_a_document_share_one_file_and_must_agree_on_it(five_wells):
    workbook = _written(five_wells)
    sheet = workbook["Protocols"]
    # Rows 3 to 5 name the same document; the Screen sheet's Library section names the library file.
    assert sheet["C3"].value == sheet["C4"].value == sheet["C5"].value
    package = _read(workbook)
    assert [f["title"] for f in package["data_files"]] == [
        "FDA_lib_v2.xlsx",
        "SOP_FDA-KI_library_primaryScreen_v1.3.docx",
        "SOP_FDA-KI_library_primaryScreen_DataAnalysis_v1.1.docx",
        "SOP_FDAKIScreen.docx",
    ]
    assert package["screening_libraries"][0]["library_file"] == package["data_files"][0]["id"]
    sheet["D3"] = "docx"
    sheet["E3"] = "https://example.org/sops/library.docx"
    sheet["D5"] = "pdf"
    with pytest.raises(WorkbookError) as error:
        _read(workbook)
    assert error.value.problems == [
        "Protocols!C5: 'SOP_FDA-KI_library_primaryScreen_v1.3.docx' was named before with the format 'docx'"]
    sheet["D5"] = None
    document = _read(workbook)["data_files"][1]
    assert (document["format"]["title"], document["location"]) == ("docx", "https://example.org/sops/library.docx")


def test_institutions_are_named_in_the_people_sheet(five_wells):
    workbook = _written(five_wells)
    people = workbook["People"]
    headers = [cell.value for cell in people[1]]
    institution, ror = headers.index("Institution") + 1, headers.index("Institution ROR") + 1
    assert people.cell(3, institution).value == "LACDR"
    people.cell(3, institution).value = "LACDR; Leiden University"
    people.cell(3, ror).value = "; https://ror.org/027bh9e22"
    people.cell(4, 1).value = "A. Colleague"
    people.cell(4, institution).value = "Leiden University"
    package = _read(workbook)
    assert package["institutions"] == [
        {"id": "https://example.org/institution/lacdr", "agent_type": "MIMInstitution", "title": "LACDR"},
        {"id": "https://example.org/institution/leiden-university", "agent_type": "MIMInstitution",
         "title": "Leiden University", "ror": "https://ror.org/027bh9e22"},
    ]
    assert package["agents"][1]["affiliations"] == ["https://example.org/institution/leiden-university"]
    assert check_round_trip(package) == []
    people.cell(4, ror).value = "https://ror.org/00000000"
    workbook["Project"]["C5"] = "Utrecht University"  # the project's institution
    with pytest.raises(WorkbookError) as error:
        _read(workbook)
    letter = openpyxl.utils.get_column_letter(ror)
    assert error.value.problems == [
        f"People!{letter}4: Leiden University already has the ROR https://ror.org/027bh9e22",
        "Project!C5: 'Utrecht University' is not an institution in the Institution column of the People sheet",
    ]


def _content(workbook: openpyxl.Workbook) -> dict:
    """What a person filling in the workbook sees: cell values, comments, dropdowns and named ranges."""
    sheets = {}
    for sheet in workbook.worksheets:
        cells = {cell.coordinate: (cell.value, cell.comment.text if cell.comment else None)
                 for row in sheet.iter_rows() for cell in row if cell.value is not None or cell.comment}
        dropdowns = sorted((str(v.sqref), v.type, v.formula1) for v in sheet.data_validations.dataValidation)
        sheets[sheet.title] = (cells, dropdowns)
    names = {name: workbook.defined_names[name].attr_text for name in workbook.defined_names}
    return {"sheets": sheets, "names": names}


def test_committed_empty_workbook_is_current(tmp_path):
    """templates/bioimaging/hcs/MIM_HCS_workbook.xlsx is written by write_template; rewrite it after a change:
    python -m mim_schema.workbook template templates/bioimaging/hcs/MIM_HCS_workbook.xlsx"""
    fresh = tmp_path / "template.xlsx"
    write_template(fresh)
    assert _content(openpyxl.load_workbook(TEMPLATE)) == _content(openpyxl.load_workbook(fresh))
