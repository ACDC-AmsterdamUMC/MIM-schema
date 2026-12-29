"""LinkML guideline rules, JERM reuse, and the agent class hierarchy."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys

import pytest
import yaml
from helpers import ROOT, TEST_PACKAGE, package, project_with_assays

# Each mutation breaks one rule of scripts/check_schema_graph.py in a copy of
# schemas/; the check must report it with the given message fragment.
MUTATIONS = [
    # (module, old text, new text, expected message fragment)
    ("foundation/license.yaml", "    class_uri: mim:License\n", "",
     "class 'MIMLicense' has no explicit class_uri (guideline 5.4.1: mim:License)"),
    ("foundation/project.yaml", "    instantiates:\n      - mim:AlignmentMetadata\n", "",
     "class MIMProject has the annotation 'alignment_status' but does not list mim:AlignmentMetadata in "
     "'instantiates' (guideline 4.3; scripts/check_schema_graph.py --fix adds it)"),
    ("foundation/assay.yaml", "  profile: foundation\n", "  profile: foundation\n  module_owner: someone\n",
     "schema has the unstructured annotation 'module_owner'"),
    ("extensions/mim_annotations.yaml", "      must_match_embedding_parent:\n        description: Whether",
     "      jerm_range:\n        range: uriorcurie\n      must_match_embedding_parent:\n        description: Whether",
     "annotation 'jerm_range' is defined by more than one meta-model extension class "
     "(MIMJermRangeMetadata, MIMBackReferenceMetadata)"),
    # alignment_status names no standard; the standards are in aligned_standards.
    ("foundation/study.yaml", "alignment_status: aligned_with_mim_extensions",
     "alignment_status: jerm_aligned_with_mim_extensions",
     "'alignment_status' value 'jerm_aligned_with_mim_extensions' is not one of"),
    ("foundation/protocol.yaml", "      aligned_standards: JERM\n", "",
     "class MIMProtocol instantiates MIMAlignmentMetadata but lacks the annotation 'aligned_standards'"),
    ("profiles/bioimaging/hcs/plate.yaml", "aligned_standards: MIHCSME / REMBI", "aligned_standards: MIHCSME, REMBI",
     "'aligned_standards' value 'MIHCSME, REMBI' does not match"),
    ("foundation/external_reference.yaml", "    instantiates:\n      - mim:IdenticalRepeatsMetadata\n", "",
     "class MIMExternalReference has the annotation 'identical_repeats_allowed' but does not list "
     "mim:IdenticalRepeatsMetadata in 'instantiates'"),
    ("foundation/assay.yaml", "          must_match_embedding_parent: true\n",
     '          must_match_embedding_parent: "true"\n',
     "'must_match_embedding_parent' must be a YAML boolean"),
    ("foundation/institution.yaml", "    attributes:\n",
     "    attributes:\n"
     "      license:\n        range: MIMLicense\n        slot_uri: mim:hasLicense\n"
     "      parent_reference:\n        range: string\n        slot_uri: mim:hasParentReference\n",
     "attribute 'license' is defined in MIMInstitution, MIMLicenseMixin"),
    ("foundation/institution.yaml", None, None,
     "MIMInstitution.parent_reference: a reference needs a class range, not 'string' (guideline 8.1)"),
    # One naming rule for every IRI MIM mints for an attribute (no owner-form IRIs).
    ("profiles/bioimaging/hcs/well.yaml", "slot_uri: mim:hasWellRole\n", "slot_uri: mim:Well_well_role\n",
     "MIMWell.well_role has slot_uri 'mim:Well_well_role'; an IRI minted by MIM must be 'mim:hasWellRole'"),
    ("foundation/common.yaml", "        slot_uri: mim:createdOn\n", "        slot_uri: mim:hasCreatedOn\n",
     "MIMProvenanceMixin.created_on has slot_uri 'mim:hasCreatedOn'; an IRI minted by MIM must be 'mim:createdOn'"),
    ("foundation/study.yaml", "        slot_uri: mim:hasKeywords\n", "",
     "MIMStudy.keywords has no explicit slot_uri ('mim:hasKeywords' or an external term)"),
    ("profiles/bioimaging/hcs/well.yaml", "    enum_uri: mim:WellQCStatus\n", "",
     "enum 'MIMWellQCStatus' needs the explicit enum_uri 'mim:WellQCStatus'"),
    ("foundation/license.yaml", "  MIMLicense:\n", "  MIMLicense:\n    is_a: MIMIdentifiedMixin\n",
     "MIMLicense: inherits (is_a) from the mixin 'MIMIdentifiedMixin' (guideline 5.4.2)"),
    ("foundation/factor.yaml", "      - jerm:Experimental_factors\n", "      - efo:EFO_0000001\n",
     "broad_mappings 'efo:EFO_0000001' is not a URI or a CURIE with a prefix declared in this module"),
    # Guideline 4.2: versioned publication and term URIs, separate data namespace.
    ("foundation/license.yaml", "id: https://w3id.org/mim/schemas/0.1.0/foundation/license\n",
     "id: https://w3id.org/mim/schemas/foundation/license\n",
     "id 'https://w3id.org/mim/schemas/foundation/license' should be "
     "'https://w3id.org/mim/schemas/0.1.0/foundation/license'"),
    ("foundation/factor.yaml", "  mim: https://w3id.org/mim/v0/\n", "  mim: https://w3id.org/mim/\n",
     "prefix 'mim' is 'https://w3id.org/mim/', expected 'https://w3id.org/mim/v0/'"),
    ("foundation/sop.yaml", "\nversion: 0.1.0\n", "\nversion: 0.1.1\n",
     "version '0.1.1' differs from mim.yaml ('0.1.0')"),
    # Every back-reference candidate states must_match_embedding_parent (true or false).
    ("foundation/assay.yaml", "          jerm_range: jerm:Assay\n          must_match_embedding_parent: true\n",
     "          jerm_range: jerm:Assay\n",
     "MIMAssayReferenceMixin.assay_reference: in MIMImageAcquisition, MIMProcess, MIMScreenTreatment, "
     "MIMTreatment it can refer to a record that embeds it (MIMAssay, MIMScreen)"),
    # Every record with an identifier has comments.
    ("foundation/license.yaml", "    - MIMCommentedMixin\n", "",
     "MIMLicense: has an identifier but no comments; add MIMCommentedMixin (project rule)"),
    # A type designator is required on an abstract class and defaults to a concrete class.
    ("foundation/protocol_component.yaml", "        ifabsent: string(MIMProtocolComponent)\n",
     "        required: true\n",
     "MIMProtocolComponent.component_type: the type designator of a concrete class is not required and defaults "
     "to the class (ifabsent: string(MIMProtocolComponent)) (project rule)"),
    ("foundation/value.yaml", "        designates_type: true\n        required: true\n",
     "        designates_type: true\n",
     "MIMValue.value_type: the type designator of an abstract class is required and has no ifabsent (project rule)"),
]


def test_graph_check_reports_guideline_violations(tmp_path):
    schemas = tmp_path / "schemas"
    shutil.copytree(ROOT / "schemas", schemas, ignore=shutil.ignore_patterns("*.md"))
    for module, old, new, _ in MUTATIONS:
        if old is None:
            continue
        path = schemas / module
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        assert old in text, f"{module}: mutation target not found: {old!r}"
        path.write_text(text.replace(old, new, 1), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_schema_graph.py"), "--schema-root", str(schemas)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    missing = [expected for *_, expected in MUTATIONS if expected not in result.stdout]
    assert missing == [], result.stdout


# --fix removals: (module, old text, new text). The fix must restore each module byte for byte:
# a new block-style list above the annotations, or an entry appended to an existing list, with
# the module's own indentation and line endings (assay.yaml is CRLF, bioimaging.yaml LF).
FIX_REMOVALS = [
    ("foundation/assay.yaml", "instantiates:\n  - mim:ModuleMetadata\n", ""),
    ("foundation/assay.yaml", "    instantiates:\n      - mim:AlignmentMetadata\n", ""),
    ("foundation/assay.yaml",
     "        instantiates:\n          - mim:JermRangeMetadata\n        annotations:\n"
     "          jerm_range: jerm:Technology_type\n",
     "        annotations:\n          jerm_range: jerm:Technology_type\n"),
    ("foundation/assay.yaml", "          - mim:BackReferenceMetadata\n", ""),  # both back-references
    ("profiles/bioimaging/bioimaging.yaml", "instantiates:\n  - mim:ModuleMetadata\n", ""),
]


def test_fix_adds_missing_instantiates(tmp_path):
    schemas = tmp_path / "schemas"
    shutil.copytree(ROOT / "schemas", schemas, ignore=shutil.ignore_patterns("*.md"))
    originals = {module: (schemas / module).read_bytes() for module, *_ in FIX_REMOVALS}
    for module, old, new in FIX_REMOVALS:
        path = schemas / module
        text = path.read_bytes().decode("utf-8")
        eol = "\r\n" if "\r\n" in text else "\n"
        assert old.replace("\n", eol) in text, f"{module}: text not found: {old!r}"
        path.write_bytes(text.replace(old.replace("\n", eol), new.replace("\n", eol)).encode("utf-8"))
    command = [sys.executable, str(ROOT / "scripts" / "check_schema_graph.py"), "--schema-root", str(schemas)]

    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 1
    assert "does not list mim:BackReferenceMetadata in 'instantiates'" in result.stdout

    result = subprocess.run(command + ["--fix"], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout
    assert "attribute MIMAssay.technology_type: added mim:JermRangeMetadata to 'instantiates'" in result.stdout
    assert {module: (schemas / module).read_bytes() for module in originals} == originals

    # A flow-style list is extended in flow style.
    assay = schemas / "foundation" / "assay.yaml"
    text = assay.read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in text else "\n"
    block = "        instantiates:\n          - mim:JermRangeMetadata\n          - mim:BackReferenceMetadata\n".replace("\n", eol)
    assert text.count(block) == 2
    assay.write_bytes(text.replace(block, "        instantiates: [mim:JermRangeMetadata]" + eol).encode("utf-8"))
    result = subprocess.run(command + ["--fix"], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout
    fixed = assay.read_bytes().decode("utf-8")
    assert fixed.count("        instantiates: [mim:JermRangeMetadata, mim:BackReferenceMetadata]" + eol) == 2


def test_back_reference_can_be_declared_false(tmp_path):
    """must_match_embedding_parent: false satisfies the graph check and turns the data check off."""
    from linkml_runtime import SchemaView
    from mim_schema.integrity import IntegrityChecker

    schemas = tmp_path / "schemas"
    shutil.copytree(ROOT / "schemas", schemas, ignore=shutil.ignore_patterns("*.md"))
    assay = schemas / "foundation" / "assay.yaml"
    text = assay.read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in text else "\n"
    old = f"          jerm_range: jerm:Study{eol}          must_match_embedding_parent: true{eol}"
    assert text.count(old) == 1
    assay.write_bytes(text.replace(old, old.replace("true", "false")).encode("utf-8"))
    command = [sys.executable, str(ROOT / "scripts" / "check_schema_graph.py"), "--schema-root", str(schemas)]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout

    # An assay that names another study: a mismatch when true (tests/test_integrity.py), accepted when false.
    pkg = {"id": "ex:pkg", "project": project_with_assays({"id": "ex:assay", "study_reference": "ex:other-study"})}
    pkg["project"]["investigations"][0]["studies"].append({"id": "ex:other-study"})
    assert IntegrityChecker(SchemaView(str(schemas / "mim.yaml"))).check(pkg, "MIMPackage") == []


def test_agent_kinds_are_type_designated_subclasses(schema_view):
    """Guideline 8.2: no enum-controlled attributes on MIMAgent."""
    agent = schema_view.get_class("MIMAgent")
    assert agent.abstract
    designator = schema_view.induced_slot("agent_type", "MIMAgent")
    assert designator.designates_type and designator.range == "string" and designator.required
    assert set(schema_view.class_children("MIMAgent")) == {
        "MIMPerson", "MIMInstitution", "MIMDepartment", "MIMGroup", "MIMSoftwareAgent",
    }
    person_only = {"first_name", "middle_name", "last_name", "orcid", "affiliations"}
    assert person_only <= set(schema_view.class_slots("MIMPerson"))
    for other in ("MIMInstitution", "MIMDepartment", "MIMGroup", "MIMSoftwareAgent"):
        assert not person_only & set(schema_view.class_slots(other)), other
    assert "MIMAgentType" not in schema_view.all_enums()


def test_an_institution_is_the_organization_agent(schema_view):
    """Project decision (2026-12-23): one class for institutions, a prov:Organization and so a prov:Agent."""
    institution = schema_view.get_class("MIMInstitution")
    assert institution.is_a == "MIMAgent" and institution.class_uri == "prov:Organization"
    assert "MIMOrganization" not in schema_view.all_classes()
    assert {"part_of"} <= set(schema_view.class_slots("MIMDepartment")) & set(schema_view.class_slots("MIMGroup"))
    assert schema_view.induced_slot("part_of", "MIMDepartment").range == "MIMInstitution"
    assert schema_view.induced_slot("affiliations", "MIMPerson").range == "MIMInstitution"


@pytest.mark.parametrize("agent_type", ["MIMPerson", "MIMDepartment", "MIMGroup", "MIMSoftwareAgent"])
def test_every_agent_kind_validates(validate, agent_type):
    assert validate(package(agents=[{"id": "ex:agent", "agent_type": agent_type}])) == []


def test_an_institution_validates_in_institutions(validate):
    assert validate(package(institutions=[{"id": "ex:institute", "agent_type": "MIMInstitution"}])) == []
    # Like every agent, an institution names its class in agent_type.
    assert validate(package(institutions=[{"id": "ex:institute", "title": "Institute"}])) != []


@pytest.mark.parametrize("agent", [
    {"id": "ex:agent", "agent_type": "person"},  # value of the removed MIMAgentType enum
    {"id": "ex:agent", "agent_type": "MIMAgent"},  # abstract
    {"id": "ex:agent"},
])
def test_agent_needs_a_concrete_agent_class(validate, agent):
    assert validate(package(agents=[agent])) != []


def test_person_fields_on_a_department_are_reported(checker, validate):
    pkg = package(agents=[{"id": "ex:core", "agent_type": "MIMDepartment", "first_name": "Core"}])
    assert validate(pkg) == []  # extra slots are allowed (project policy) ...
    issues = checker.check(pkg, "MIMPackage")  # ... but reported
    assert [(issue.code, issue.path) for issue in issues] == [("UNDECLARED_SLOT", "/agents/0/first_name")]


# Exact JERM classes and properties reused as class_uri / slot_uri. The
# coverage report docs/jerm-alignment.md lists these and the mappings.
JERM_CLASSES = {
    "MIMAsset": "jerm:Asset", "MIMDataFile": "jerm:Data", "MIMModel": "jerm:Model",
    "MIMProtocol": "jerm:Protocol", "MIMSOP": "jerm:SOP", "MIMPublication": "jerm:Publication",
    "MIMProject": "jerm:Project", "MIMInvestigation": "jerm:Investigation", "MIMStudy": "jerm:Study",
    "MIMAssay": "jerm:Assay", "MIMTreatment": "jerm:treatment", "MIMMaterial": "jerm:Material_entity",
    "MIMSample": "jerm:Sample", "MIMOrganism": "jerm:Organism", "MIMStrain": "jerm:Strain",
    "MIMFileFormat": "jerm:Format", "MIMPerson": "jerm:Person", "MIMHardwareComponent": "jerm:Instrument",
    "MIMSoftwareComponent": "jerm:Software", "MIMSampleCharacteristicValue": "jerm:Characteristics_for_sample",
}
JERM_SLOTS = {
    "title": "jerm:title", "description": "jerm:description", "version": "jerm:version",
    "seek_id": "jerm:seekID", "authors": "jerm:hasCreator",
    "assay_reference": "jerm:isPartOf", "produced_by_project_reference": "jerm:itemProducedBy",
    "investigations": "jerm:hasItem", "web_link": "jerm:webLink",
    "format": "jerm:hasFormat", "factors_studied": "jerm:hasPart", "derived_from": "jerm:isDerivedFrom",
    "characteristics": "jerm:hasCharacteristics", "doi": "jerm:DOI", "model_number": "jerm:instrumentModel",
    "internal_id": "jerm:labInternalID",
}


def test_jerm_terms_are_reused(schema_view):
    classes = {name: schema_view.get_class(name).class_uri for name in JERM_CLASSES}
    assert classes == JERM_CLASSES
    slots = {name: schema_view.get_slot(name).slot_uri for name in JERM_SLOTS}
    assert slots == JERM_SLOTS
    # contributors and members hold contributions (an agent with its roles), not persons, so JERM's properties
    # are close mappings.
    for name, jerm in (("contributors", "jerm:hasContributor"), ("members", "jerm:isAssociatedWith")):
        assert schema_view.get_slot(name).range == "MIMContribution"
        assert jerm in schema_view.get_slot(name).close_mappings
    # A JERM property is the slot_uri of one attribute name only (docs/jerm-alignment.md).
    jerm_uris = [str(slot.slot_uri) for slot in schema_view.all_slots().values() if str(slot.slot_uri).startswith("jerm:")]
    assert len(jerm_uris) == len(set(jerm_uris))


def test_publication_and_term_uris_are_versioned(schema_view):
    """Guideline 4.2: full version in the publication URI, major version in term URIs."""
    version = schema_view.schema.version
    major = version.split(".")[0]
    assert schema_view.schema.id == f"https://w3id.org/mim/schemas/{version}/mim"
    namespaces = schema_view.namespaces()
    assert namespaces["mim"] == f"https://w3id.org/mim/v{major}/"
    assert schema_view.get_uri("MIMWell", expand=True) == f"https://w3id.org/mim/v{major}/Well"


def test_test_data_keep_identifiers_out_of_mim_and_use_current_schema_uri(schema_view):
    text = TEST_PACKAGE.read_text(encoding="utf-8")
    # Identifiers in data never use the term namespace mim:; the test data use example.org.
    assert re.search(r"(?<![\w-])mim:", text) is None
    assert "id: https://example.org/package/" in text
    hcs_id = yaml.safe_load((ROOT / "schemas" / "profiles" / "bioimaging" / "hcs" / "hcs.yaml").read_text(encoding="utf-8"))["id"]
    assert re.search(r"^\s*conforms_to: (\S+)$", text, re.MULTILINE).group(1) == hcs_id
