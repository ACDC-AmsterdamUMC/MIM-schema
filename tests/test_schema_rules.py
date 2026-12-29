"""Schema-level rules and regression tests for specific fixes."""

from __future__ import annotations

import importlib.util
import json
import logging
import subprocess
import sys
from pathlib import Path

import yaml
from helpers import ROOT, TEST_PACKAGE


def _load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_merged(directory: Path) -> Path:
    """Write the merged schema exactly as scripts/build_merged_schema.py builds it."""
    path = directory / "mim.merged.yaml"
    merged = _load_script("build_merged_schema").build_merged()
    path.write_text(yaml.safe_dump(merged, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return path


def test_jsonld_context_uses_the_major_versioned_term_namespace(schema_view, tmp_path):
    """Guideline 4.2: terms in the major-versioned namespace."""
    from linkml.generators.jsonldcontextgen import ContextGenerator

    major = schema_view.schema.version.split(".")[0]
    context = json.loads(ContextGenerator(str(_write_merged(tmp_path))).serialize())["@context"]
    assert context["mim"] == context["@vocab"] == f"https://w3id.org/mim/v{major}/"


def test_schema_graph_check_passes():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_schema_graph.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_jsonld_context_maps_every_attribute_to_its_own_slot_uri(schema_view, tmp_path):
    """Regression: shared attribute names used to collapse onto one IRI."""
    from linkml.generators.jsonldcontextgen import ContextGenerator

    context = json.loads(ContextGenerator(str(_write_merged(tmp_path))).serialize())["@context"]

    def expand(iri: str) -> str:
        if iri.startswith("http"):
            return iri
        if ":" not in iri:
            return schema_view.expand_curie(f"mim:{iri}")
        return schema_view.expand_curie(iri)

    wrong = []
    for class_name, cls in schema_view.all_classes().items():
        for name, attribute in (cls.attributes or {}).items():
            if attribute.identifier:
                continue  # identifier slots map to "@id" by design
            entry = context.get(name)
            iri = entry.get("@id") if isinstance(entry, dict) else entry
            if iri is None or expand(iri) != expand(str(attribute.slot_uri)):
                wrong.append(f"{class_name}.{name}: context {iri!r}, schema {attribute.slot_uri}")
    assert wrong == []


def test_merged_schema_has_no_attributes_for_legacy_generators():
    """Regression: class-local attributes broke inherited type designators in gen-python."""
    merged = _load_script("build_merged_schema").build_merged()
    assert all(not cls.get("attributes") for cls in merged["classes"].values())
    assert {"value_type", "asset_type", "component_type", "process_type", "assay_category"} <= set(merged["slots"])


def test_legacy_python_generator_logs_no_warnings(tmp_path, caplog):
    """Regression: the legacy loader logged "slot_usage for undefined slot" errors.

    The one expected notice is informational: the slot ``curie`` shares its name
    with the LinkML type ``curie`` (separate namespaces; nothing is changed).
    """
    from linkml.generators.pythongen import PythonGenerator

    with caplog.at_level(logging.WARNING):
        source = PythonGenerator(str(_write_merged(tmp_path))).serialize()
    messages = [record.getMessage().strip() for record in caplog.records if record.levelno >= logging.WARNING]
    assert set(messages) <= {"Overlapping type and slot names: curie"}, messages
    assert "unknown_" not in source
    assert 'slot_name="roles", slot_type=MIMOntologyTerm, key_name="curie"' in source


def test_shared_attribute_names_do_not_use_their_name_derived_iri(schema_view):
    """Regression: gen-owl drops label and definitions of a property whose IRI is
    <default_prefix>:<name> when several class-local attributes declare it."""
    owners: dict[str, list] = {}
    for cls in schema_view.all_classes().values():
        for name, attribute in (cls.attributes or {}).items():
            owners.setdefault(name, []).append(attribute)
    clashes = [
        name
        for name, attributes in owners.items()
        if len(attributes) > 1
        and any(
            schema_view.expand_curie(str(a.slot_uri or f"mim:{name}")) == schema_view.expand_curie(f"mim:{name}")
            for a in attributes
        )
    ]
    assert clashes == []


def test_sample_characteristic_definition_is_a_registry_reference(schema_view):
    definition = schema_view.induced_slot("definition", "MIMSampleCharacteristicValue")
    assert definition.range == "MIMSampleCharacteristicDefinition"
    assert not definition.inlined
    registry = schema_view.induced_slot("sample_characteristic_definitions", "MIMPackage")
    assert registry.range == "MIMSampleCharacteristicDefinition" and registry.inlined and registry.multivalued


def test_sample_can_reference_a_strain(schema_view):
    strain = schema_view.induced_slot("strain", "MIMSample")
    assert strain.range == "MIMStrain"
    assert not strain.inlined and not strain.multivalued


def test_roles_belong_to_a_contribution_and_are_optional(schema_view):
    # A person can have different roles in different records, so the roles are on the contribution.
    assert not schema_view.induced_slot("roles", "MIMContribution").required
    assert schema_view.induced_slot("agent", "MIMContribution").required
    assert "roles" not in {slot.name for slot in schema_view.class_induced_slots("MIMAgent")}


def _slots(schema_view, class_name: str) -> dict:
    return {slot.name: slot for slot in schema_view.class_induced_slots(class_name)}


def test_one_value_has_one_place(schema_view):
    # The imaging method is the assay's technology_type and each acquisition's imaging_method; the OMERO
    # address is the image data's location; a channel's label is its title; a reagent has a manufacturer.
    assert "microscope_type" not in _slots(schema_view, "MIMImagingInstrument")
    assert "omero_screen_url" not in _slots(schema_view, "MIMScreen")
    assert "channel_label" not in _slots(schema_view, "MIMImagingChannel")
    assert "supplier" not in _slots(schema_view, "MIMScreeningReagent")
    assert "manufacturer" in _slots(schema_view, "MIMScreeningReagent")


def test_dose_and_duration_are_quantities(schema_view):
    for name in ("dose", "duration"):
        assert schema_view.induced_slot(name, "MIMScreenTreatment").range == "MIMQuantityValue"


def test_external_references_and_seek_ids_reach_components_samples_and_agents(schema_view):
    for class_name in ("MIMProtocolComponent", "MIMImagingInstrument", "MIMSoftwareComponent", "MIMScreeningReagent",
                       "MIMSample"):
        assert "external_references" in _slots(schema_view, class_name), class_name
    for class_name in ("MIMPerson", "MIMInstitution", "MIMSample", "MIMOrganism", "MIMStrain"):
        assert "seek_id" in _slots(schema_view, class_name), class_name
    assert schema_view.induced_slot("visualized_entity_reference", "MIMImagingChannel").range == "MIMOntologyTerm"


def test_the_package_has_a_license_dates_and_contributors(schema_view):
    slots = _slots(schema_view, "MIMHCSPackage")
    assert {"license", "created_on", "modified_on", "contributors"} <= set(slots)


def test_profile_metadata_names_the_schema_it_conforms_to(schema_view):
    slots = _slots(schema_view, "MIMProfileSpecificMetadata")
    assert slots["conforms_to"].required
    assert not {"profile_uri", "profile_version", "mim_schema_version"} & set(slots)


def test_an_sirna_reagent_lists_its_duplexes(schema_view, validate):
    assert schema_view.induced_slot("duplexes", "MIMScreeningReagent").range == "MIMSiRNADuplex"
    assert not {"sense_sequence", "antisense_sequence", "duplex_identifiers"} & set(
        _slots(schema_view, "MIMScreeningReagent"))
    reagent = {"id": "ex:sirna", "component_type": "MIMScreeningReagent", "duplexes": [
        {"catalog_number": "D-1", "sense_sequence": "ACGUACGU", "antisense_sequence": "ACGUACGU"},
        {"catalog_number": "D-2"},
    ]}
    assert validate({"id": "ex:pkg", "project": {"id": "ex:project"}, "screening_reagents": [reagent]},
                    "MIMHCSPackage") == []


def test_contact_person_is_a_person_and_a_developer_an_agent(schema_view):
    assert schema_view.induced_slot("contact_person", "MIMInvestigation").range == "MIMPerson"
    assert schema_view.induced_slot("developer", "MIMSoftwareComponent").range == "MIMAgent"


def test_back_reference_candidates_cover_the_example(schema_view, checker):
    """The graph check's back-reference rule finds every reference in the test package that points
    into its own embedding chain, as the integrity check sees it."""
    from mim_schema.integrity import _State

    candidates = _load_script("check_schema_graph").back_reference_candidates(schema_view)
    data = yaml.safe_load(TEST_PACKAGE.read_text(encoding="utf-8"))
    state = _State()
    # The traversal IntegrityChecker.check() uses; private, so this test follows any change to it.
    checker._walk(data, checker.resolve_class(data, "MIMHCSPackage"), "", (), state)
    in_chain = {
        (ref.owner_class, ref.slot.name)
        for ref in state.references
        if any(cls in checker.descendants(ref.slot.range) for cls, _ in ref.ancestors)
    }
    # Screen treatments are declared in screen_treatments and referenced from wells, so their
    # assay_reference is not inside an embedding chain here (the integrity check compares it with
    # the screen of every referencing well instead).
    assert in_chain == {
        ("MIMScreen", "study_reference"),
        ("MIMImageAcquisition", "assay_reference"),
    }
    assert in_chain <= set(candidates)


def test_agent_modules_import_one_another_without_a_cycle(schema_view):
    """agent <- institution <- person: affiliations are in their own module (project decision, 2026-12-23)."""
    def imports(module: str) -> set[str]:
        path = ROOT / "schemas" / "foundation" / f"{module}.yaml"
        return set(yaml.safe_load(path.read_text(encoding="utf-8"))["imports"])
    assert not {"institution", "person"} & imports("agent")
    assert "agent" in imports("institution") and "person" not in imports("institution")
    assert {"agent", "institution"} <= imports("person")
    modules = {name: schema_view.get_class(name).from_schema.rsplit("/", 1)[-1]
               for name in ("MIMAgent", "MIMSoftwareAgent", "MIMInstitution", "MIMDepartment", "MIMGroup", "MIMPerson")}
    assert modules == {"MIMAgent": "agent", "MIMSoftwareAgent": "agent", "MIMInstitution": "institution",
                       "MIMDepartment": "institution", "MIMGroup": "institution", "MIMPerson": "person"}


def test_only_cited_records_may_be_repeated(checker, schema_view):
    """Project decision (2026-12-23): web pages and file formats keep their ids and may repeat identically."""
    repeatable = {name for name in schema_view.all_classes() if checker.identical_repeats_allowed(name)}
    assert repeatable == {"MIMExternalReference", "MIMFileFormat"}


def test_back_reference_slots_are_annotated(schema_view):
    candidates = _load_script("check_schema_graph").back_reference_candidates(schema_view)
    for class_name, slot_name in [
        ("MIMProcess", "assay_reference"),
        ("MIMScreenTreatment", "assay_reference"),
        ("MIMAssay", "study_reference"),
        ("MIMScreen", "study_reference"),
    ]:
        assert (class_name, slot_name) in candidates, f"{class_name}.{slot_name} is not a candidate"
        annotations = schema_view.induced_slot(slot_name, class_name).annotations
        annotation = getattr(annotations, "must_match_embedding_parent", None)
        assert str(getattr(annotation, "value", annotation)).lower() == "true", f"{class_name}.{slot_name}"


def test_records_share_one_id_rule_except_external_references_and_packages(schema_view):
    """Tools that show descriptions as help show the id rule on every record; only the classes whose id means
    something else describe their own."""

    def description(name: str) -> str:
        return schema_view.induced_slot("id", name).description

    rule = description("MIMProject")
    assert "urn:uuid:" in rule and "own slots" in rule
    own = {"MIMExternalReference", "MIMPackage", "MIMHCSPackage"}
    for name in schema_view.all_classes():
        if "id" in schema_view.class_slots(name):
            assert (description(name) != rule) == (name in own), name
    assert description("MIMHCSPackage") == description("MIMPackage")
    assert description("MIMExternalReference").startswith("The address of the referenced record")
