"""Cross-object integrity checks (mim_schema.integrity)."""

from __future__ import annotations

import copy

import pytest
from helpers import AGENT, codes, hcs_package, package, project_with_assays


def test_valid_package_has_no_issues(checker, validate):
    pkg = package(agents=[AGENT])
    pkg["project"]["members"] = [{"agent": "ex:alice"}]
    assert validate(pkg) == []
    assert checker.check(pkg, "MIMPackage") == []


def test_duplicate_id_with_different_content_is_an_error(checker):
    pkg = package(agents=[AGENT, {**AGENT, "title": "Somebody else"}])
    issues = checker.check(pkg, "MIMPackage")
    assert [(i.code, i.level) for i in issues] == [("DUPLICATE_ID", "error")]


def test_duplicate_id_with_identical_content_is_a_warning(checker):
    pkg = package(agents=[AGENT, dict(AGENT)])
    assert [(i.code, i.level) for i in checker.check(pkg, "MIMPackage")] == [("DUPLICATE_ID_IDENTICAL", "warning")]
    assert [(i.code, i.level) for i in checker.check(pkg, "MIMPackage", strict=True)] == [
        ("DUPLICATE_ID_IDENTICAL", "error")
    ]


def _screen(pkg: dict) -> dict:
    return pkg["project"]["investigations"][0]["studies"][0]["assays"][0]


def test_identical_repeats_of_external_references_and_file_formats_are_accepted(checker, validate):
    # A web page or file format cited in several places keeps its id, so RDF and RO-Crate give it one node.
    page = {"id": "https://idr.example/screen/1", "title": "IDR"}
    file_format = {"id": "ex:xlsx", "title": "xlsx"}
    pkg = hcs_package({"external_references": [dict(page)]})
    _screen(pkg)["external_references"] = [dict(page)]
    pkg["data_files"] = [
        {"id": f"ex:{name}", "asset_type": "MIMDataFile", "format": dict(file_format)} for name in ("a", "b")
    ]
    assert validate(pkg, "MIMHCSPackage") == []
    assert checker.check(pkg, "MIMHCSPackage", strict=True) == []


def test_repeat_of_an_external_reference_with_different_content_is_an_error(checker):
    pkg = hcs_package({"external_references": [{"id": "https://idr.example/screen/1", "title": "IDR"}]})
    _screen(pkg)["external_references"] = [{"id": "https://idr.example/screen/1", "title": "IDR screen"}]
    issues = checker.check(pkg, "MIMHCSPackage")
    assert [(i.code, i.level) for i in issues] == [("DUPLICATE_ID", "error")]
    assert "A MIMExternalReference may be repeated only with identical content." in issues[0].message


def test_identical_repeat_as_two_different_classes_is_still_reported(checker):
    pkg = hcs_package({"external_references": [{"id": "ex:same"}]})
    pkg["data_files"] = [{"id": "ex:a", "asset_type": "MIMDataFile", "format": {"id": "ex:same"}}]
    assert [(i.code, i.level) for i in checker.check(pkg, "MIMHCSPackage")] == [("DUPLICATE_ID_IDENTICAL", "warning")]


def test_dangling_reference_is_an_error(checker, validate):
    pkg = package()
    pkg["project"]["members"] = [{"agent": "ex:nobody"}]
    assert validate(pkg) == []  # JSON Schema cannot see this
    issues = checker.check(pkg, "MIMPackage")
    assert codes(issues) == ["DANGLING_REFERENCE"]
    assert issues[0].path == "/project/members/0/agent"


def test_reference_to_an_object_of_the_wrong_class_is_an_error(checker):
    pkg = package(samples=[{"id": "ex:sample"}])
    pkg["project"]["members"] = [{"agent": "ex:sample"}]
    assert codes(checker.check(pkg, "MIMPackage")) == ["REFERENCE_TYPE"]


def test_reference_to_a_subclass_instance_is_accepted(checker):
    # MIMDocument.file expects a MIMDataFile; MIMImageData is a MIMDataFile.
    pkg = package(
        image_data_files=[{"id": "ex:img", "asset_type": "MIMImageData"}],
        documents=[{"id": "ex:doc", "asset_type": "MIMDocument", "file": "ex:img"}],
    )
    assert checker.check(pkg, "MIMHCSPackage") == []


def test_back_reference_must_match_embedding_study(checker, validate):
    assay = {"id": "ex:assay", "study_reference": "ex:study"}
    pkg = {"id": "ex:pkg", "project": project_with_assays(assay)}
    assert validate(pkg) == []
    assert checker.check(pkg, "MIMPackage") == []

    wrong = copy.deepcopy(pkg)
    studies = wrong["project"]["investigations"][0]["studies"]
    studies[0]["assays"][0]["study_reference"] = "ex:other-study"
    studies.append({"id": "ex:other-study"})
    issues = checker.check(wrong, "MIMPackage")
    assert codes(issues) == ["BACK_REFERENCE_MISMATCH"]
    assert issues[0].path == "/project/investigations/0/studies/0/assays/0/study_reference"


def test_back_reference_of_well_treatment_must_match_screen(checker, validate):
    # The treatment is declared once in screen_treatments; the well references it.
    pkg = hcs_package()
    assert validate(pkg, "MIMHCSPackage") == []
    assert checker.check(pkg, "MIMHCSPackage") == []
    assert checker.check(hcs_package(treatment_assay=None), "MIMHCSPackage") == []

    wrong = hcs_package(treatment_assay="ex:other-screen")
    wrong["project"]["investigations"][0]["studies"][0]["assays"].append(
        {"id": "ex:other-screen", "assay_category": "MIMScreen"}
    )
    issues = checker.check(wrong, "MIMHCSPackage")
    assert codes(issues) == ["BACK_REFERENCE_MISMATCH"]
    assert issues[0].path.endswith("/plates/0/wells/0/treatments/0")
    assert "from inside MIMAssay 'ex:screen'" in issues[0].message


def test_treatment_shared_by_wells_of_two_screens_is_a_mismatch(checker):
    pkg = hcs_package()
    other = copy.deepcopy(pkg["project"]["investigations"][0]["studies"][0]["assays"][0])
    other["id"] = "ex:other-screen"
    other["plates"][0]["id"] = "ex:other-plate"
    other["plates"][0]["wells"][0]["id"] = "ex:other-well"
    del other["study_reference"]
    pkg["project"]["investigations"][0]["studies"][0]["assays"].append(other)
    issues = checker.check(pkg, "MIMHCSPackage")
    assert codes(issues) == ["BACK_REFERENCE_MISMATCH"]
    assert "/assays/1/" in issues[0].path


def test_assets_referenced_from_another_assay_are_not_checked(checker):
    # Research assets (here a data file) may be shared between assays; only processes belong to one assay.
    pkg = hcs_package({"image_files": ["ex:file"]})
    pkg["data_files"] = [{"id": "ex:file", "assay_reference": "ex:other-screen"}]
    pkg["project"]["investigations"][0]["studies"][0]["assays"].append(
        {"id": "ex:other-screen", "assay_category": "MIMScreen"}
    )
    assert checker.check(pkg, "MIMHCSPackage") == []


def test_inline_well_treatment_is_rejected_by_the_schema(validate):
    pkg = hcs_package()
    pkg["project"]["investigations"][0]["studies"][0]["assays"][0]["plates"][0]["wells"][0]["treatments"] = [
        {"id": "ex:treatment"}
    ]
    del pkg["screen_treatments"]
    assert validate(pkg, "MIMHCSPackage") != []


@pytest.mark.parametrize(
    "overrides",
    [{"column_coordinate": 7}, {"row_coordinate": "C"}, {"well_address": "C03"}],
    ids=["column", "row", "address"],
)
def test_well_coordinates_must_agree_with_address(checker, overrides):
    assert codes(checker.check(hcs_package(overrides), "MIMHCSPackage")) == ["WELL_COORDINATES"]


@pytest.mark.parametrize("address", ["B3", "B03", "b003"])
def test_well_address_leading_zeros_and_case_are_accepted(checker, address):
    assert checker.check(hcs_package({"well_address": address}), "MIMHCSPackage") == []


def test_image_data_belongs_in_image_data_files_in_hcs_packages(checker):
    pkg = package(data_files=[{"id": "ex:img", "asset_type": "MIMImageData"}])
    assert codes(checker.check(pkg, "MIMHCSPackage")) == ["REGISTRY_PLACEMENT"]
    # The foundation package has no image_data_files registry: data_files is correct there.
    assert checker.check(pkg, "MIMPackage") == []


def test_screen_treatment_belongs_in_screen_treatments_in_hcs_packages(checker, validate):
    pkg = hcs_package()
    treatment = pkg.pop("screen_treatments")[0]
    _screen(pkg)["processes"] = [{**treatment, "process_type": "MIMScreenTreatment"}]
    assert validate(pkg, "MIMHCSPackage") == []  # the schema allows a treatment among the processes ...
    issues = checker.check(pkg, "MIMHCSPackage")  # ... but an HCS package declares it in screen_treatments
    assert codes(issues) == ["REGISTRY_PLACEMENT"]
    assert issues[0].path.endswith("/assays/0/processes/0")
    assert "declares it in screen_treatments, and wells reference it by id" in issues[0].message
    # The foundation package has no screen_treatments registry: processes is correct there.
    assert checker.check(pkg, "MIMPackage") == []


INSTITUTION = {"id": "ex:institute", "agent_type": "MIMInstitution", "title": "Institute"}


def test_institution_is_an_agent_that_persons_departments_and_projects_reference(checker, validate):
    department = {"id": "ex:department", "agent_type": "MIMDepartment", "part_of": ["ex:institute"]}
    pkg = package(agents=[{**AGENT, "affiliations": ["ex:institute"]}, department], institutions=[INSTITUTION])
    pkg["project"]["institutions"] = ["ex:institute"]
    # an institution can be credited like a person
    pkg["project"]["members"] = [{"agent": "ex:alice"}, {"agent": "ex:institute"}]
    assert validate(pkg) == []
    assert checker.check(pkg, "MIMPackage", strict=True) == []


def test_institution_belongs_in_institutions(checker, validate):
    pkg = package(agents=[INSTITUTION])
    assert validate(pkg) == []  # agents accepts every kind of agent ...
    issues = checker.check(pkg, "MIMPackage")  # ... but a package declares institutions in institutions
    assert codes(issues) == ["REGISTRY_PLACEMENT"]
    assert issues[0].path == "/agents/0"
    assert "declares it in institutions" in issues[0].message
    assert codes(checker.check(pkg, "MIMHCSPackage")) == ["REGISTRY_PLACEMENT"]


def test_affiliations_and_part_of_must_name_institutions(checker):
    pkg = package(agents=[
        {**AGENT, "affiliations": ["ex:bob"]},
        {"id": "ex:bob", "agent_type": "MIMPerson"},
        {"id": "ex:department", "agent_type": "MIMDepartment", "part_of": ["ex:alice"]},
    ])
    issues = checker.check(pkg, "MIMPackage")
    assert [(i.code, i.path) for i in issues] == [
        ("REFERENCE_TYPE", "/agents/0/affiliations/0"),
        ("REFERENCE_TYPE", "/agents/2/part_of/0"),
    ]


def test_undeclared_key_is_valid_but_reported_with_a_typo_hint(checker, validate):
    pkg = package(agnets=[AGENT])
    assert validate(pkg) == []  # every class allows extra slots
    issues = checker.check(pkg, "MIMPackage")
    assert [(i.code, i.level) for i in issues] == [("UNDECLARED_SLOT", "warning")]
    assert "Did you mean 'agents'?" in issues[0].message
    assert [i.level for i in checker.check(pkg, "MIMPackage", strict=True)] == ["error"]


def test_undeclared_key_hint_for_a_missing_type_designator(checker):
    pkg = {"id": "ex:pkg", "project": project_with_assays({"id": "ex:assay", "plates": []})}
    issues = checker.check(pkg, "MIMHCSPackage")
    assert codes(issues) == ["UNDECLARED_SLOT"]
    assert "set assay_category: MIMScreen" in issues[0].message


def test_characteristic_definitions_and_strains_are_references(checker, validate):
    pkg = package(
        samples=[
            {
                "id": "ex:sample",
                "organism": "ex:organism",
                "strain": "ex:strain",
                "characteristics": [
                    {
                        "definition": "ex:passage-number",
                        "assigned_value": {"value_type": "MIMTextValue", "text_value": "18"},
                    }
                ],
            }
        ],
        sample_characteristic_definitions=[{"id": "ex:passage-number", "title": "passage number"}],
        organisms=[{"id": "ex:organism", "strains": [{"id": "ex:strain"}]}],
    )
    assert validate(pkg) == []
    assert checker.check(pkg, "MIMPackage") == []

    pkg["samples"][0]["characteristics"][0]["definition"] = "ex:undeclared"
    pkg["samples"][0]["strain"] = "ex:organism"
    assert codes(checker.check(pkg, "MIMPackage")) == ["DANGLING_REFERENCE", "REFERENCE_TYPE"]


def test_embedded_characteristic_definition_is_rejected_by_the_schema(validate):
    pkg = package(
        samples=[
            {
                "id": "ex:sample",
                "characteristics": [
                    {
                        "definition": {"id": "ex:passage-number", "title": "passage number"},
                        "assigned_value": {"value_type": "MIMTextValue", "text_value": "18"},
                    }
                ],
            }
        ]
    )
    assert validate(pkg) != []


def test_a_contribution_needs_no_roles(validate):
    pkg = package(agents=[{"id": "ex:pipeline", "agent_type": "MIMSoftwareAgent"}])
    pkg["contributors"] = [{"agent": "ex:pipeline"}]
    assert validate(pkg) == []


def _imaged_package() -> dict:
    """An HCS package whose well, acquisition and image data name one another consistently."""
    pkg = hcs_package({"image_acquisition": "ex:acq", "image_files": ["ex:image"], "sample_reference": "ex:s1"})
    screen = _screen(pkg)
    screen["samples"] = ["ex:s1"]
    screen["processes"] = [{"id": "ex:acq", "process_type": "MIMImageAcquisition", "assay_reference": "ex:screen",
                            "output_data": ["ex:image"]}]
    pkg["samples"] = [{"id": "ex:s1"}, {"id": "ex:s2"}]
    pkg["image_data_files"] = [{"id": "ex:image", "asset_type": "MIMImageData", "acquisition": "ex:acq"}]
    return pkg


def test_links_stored_in_both_directions_that_agree_are_accepted(checker, validate):
    pkg = _imaged_package()
    assert validate(pkg, "MIMHCSPackage") == []
    assert checker.check(pkg, "MIMHCSPackage", strict=True) == []


def test_links_stored_in_both_directions_must_agree(checker):
    pkg = _imaged_package()
    _screen(pkg)["processes"].append({"id": "ex:acq2", "process_type": "MIMImageAcquisition",
                                      "assay_reference": "ex:screen", "output_data": ["ex:other"]})
    pkg["image_data_files"].append({"id": "ex:other", "asset_type": "MIMImageData", "acquisition": "ex:acq2"})
    pkg["image_data_files"][0]["acquisition"] = "ex:acq2"
    well = _screen(pkg)["plates"][0]["wells"][0]
    well["sample_reference"] = "ex:s2"
    issues = checker.check(pkg, "MIMHCSPackage")
    screen_path = "/project/investigations/0/studies/0/assays/0"
    assert sorted((i.code, i.path) for i in issues) == [
        ("LINK_MISMATCH", "/image_data_files/0/acquisition"),
        ("LINK_MISMATCH", f"{screen_path}/plates/0/wells/0/image_files/0"),
        ("LINK_MISMATCH", f"{screen_path}/plates/0/wells/0/sample_reference"),
        ("LINK_MISMATCH", f"{screen_path}/processes/0/output_data/0"),
    ]
