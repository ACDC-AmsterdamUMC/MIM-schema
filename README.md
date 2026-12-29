# MIM: Multiomics and Imaging Metadata Schemas

**MIM (Multiomics and bioImaging Metadata)** is a collaborative, modular, [LinkML](https://linkml.io/linkml/intro/overview.html)-based metadata schema framework designed to harmonize experimental, sample, analytical, and instrument metadata across multiomics and bioimaging studies.

---

## The problem

Modern biomedical research increasingly combines high-resolution biological imaging with multiomics and single-cell assays. However, datasets generated across laboratories and modalities are frequently not **interoperable** and cannot be readily integrated, interpreted, or reused, slowing down discovery and limiting cross-modal analysis.

**At the heart of this interoperability crisis lies a metadata gap.** Reproducible experiments require structured, machine-actionable metadata, from study design, biosamples, perturbations, instrumentation to acquisition settings, and computational workflows. Existing standards solve critical pieces of this puzzle in isolation, yet leave gaps when studies span domains:

- **Domain-specific imaging and cytometry standards**, such as [**REMBI**](https://www.ebi.ac.uk/bioimage-archive/rembi-help-overview/) (REcommended Metadata for Biological Images, supported by the [BioImage Archive](https://www.ebi.ac.uk/bioimage-archive/rembi-model-reference/)) and **MIFlowCyt**, provide rich domain capture, but lack native abstractions for linking imaging or cytometry outputs with multiomics experiments.

- The [**ISA framework**](https://doi.org/10.1093/bioinformatics/btq415) (Investigation-Study-Assay) is a [general-purpose metadata format](https://isa-tools.org/format/specification.html) designed to standardize experimental data management. It facilitates bottom-up metadata curation, supports community-defined reporting standards, and streamlines submissions to public repositories. However, a key limitation of ISA is its lack of native support for imaging experiments.

## The solution
**MIM (`https://w3id.org/mim/`)** bridges multiomics and imaging metadata by separating **domain-agnostic experimental structure** from **specialized domain profiles**, authored in [**LinkML (YAML)**](https://linkml.io/linkml/intro/overview.html):

1. **JERM-Aligned Foundation (`schemas/foundation/`):** Establishes a shared core for projects, investigations, studies, assays, processes, protocols, samples, research assets, provenance, agents, institutions, and ontology-backed values. It reuses the classes and properties of the [JERM ontology](https://github.com/FAIRdom/JERMOntology) where they match; [docs/jerm-alignment.md](docs/jerm-alignment.md) lists what is reused, what is mapped, and what JERM does not cover.
2. **Modular Domain Profiles (`schemas/profiles/`):** Extends Foundation base classes (`MIMAssay`, `MIMProcess`, `MIMDataFile`, `MIMHardwareComponent`, `MIMReagentComponent`, `MIMTreatment`, `MIMPackage`) without duplicating core metadata entities.
3. **Hybrid Hierarchical Bundle Serialization (`MIMPackage`):** Embeds the experimental ownership hierarchy (`MIMProject` → `MIMInvestigation` → `MIMStudy` → `MIMAssay` → `MIMProcess`) while declaring reusable entities (`agents`, `institutions`, `protocols`, `samples`, `sample_characteristic_definitions`, `organisms`, `factors`, `publications`, `funding`, `licenses`, `data_files`, `documents`, `models`, `presentations`, `workflows`, `ontology_sources`) once in top-level registries referenced by identifier (`id`). `MIMHCSPackage` adds `imaging_instruments`, `image_data_files`, `screening_libraries`, `screening_reagents` and `screen_treatments`, so a treatment used in many wells is declared once and each well references it.
4. **Open model:** every class declares `extra_slots: {allowed: true}`, so users can add their own fields anywhere. Undeclared fields are valid; `scripts/check_instance_integrity.py` lists them as warnings so that typos remain visible.

---

## Validation and generation

The canonical schema entry point is `schemas/mim.yaml`.

### Root classes

- `MIMPackage` — default root for foundation/general metadata packages.
- `MIMHCSPackage` — HCS profile root; generate it explicitly with `-t MIMHCSPackage`.

### Modern generators

These resolve the modular schema directly:

```bash
linkml-validate schemas/mim.yaml
linkml-lint schemas/mim.yaml --ignore-warnings

gen-json-schema schemas/mim.yaml -t MIMPackage > build/mim.schema.json
gen-json-schema schemas/mim.yaml -t MIMHCSPackage > build/mim-hcs.schema.json
gen-pydantic --extra-fields allow schemas/mim.yaml > build/mim_pydantic.py
gen-shacl schemas/mim.yaml > build/mim.shacl.ttl
gen-owl schemas/mim.yaml > build/mim.owl.ttl
```

Pydantic models must be generated with `--extra-fields allow`; with the generator default (`forbid`) they reject instances that `linkml-validate` accepts. The bundled models in `mim_schema/models.py` are regenerated with `python scripts/build_models.py`; `tests/test_models.py` fails when they no longer match the schema.

### Legacy generators

`gen-python`, `gen-jsonld-context`, `gen-shex`, `gen-graphql`, `gen-proto`, `gen-rdf`, and `gen-yaml` use the legacy loader. Generate a merged schema first. `build_merged_schema.py` also converts the class-local attributes into equivalent top-level slots (class-specific settings move to `slot_usage`), because the legacy loader mishandles `slot_usage` on inherited attributes (it generated broken `unknown_<designator>` code in `gen-python` and wrong predicates in `gen-shex`):

```bash
python scripts/build_merged_schema.py
gen-python build/mim.merged.yaml > build/mim_generated.py
gen-jsonld-context build/mim.merged.yaml > build/mim.context.jsonld
```

The legacy loader logs "Overlapping type and slot names: curie" for the merged schema; it is informational (slot and type names are separate namespaces) and changes nothing in the output.

Limitations of the legacy `gen-python` dataclasses: the required type designators of abstract classes (`agent_type`, `asset_type`, `value_type`) must be passed explicitly (JSON Schema requires them too), and the dataclasses reject fields that the schema does not declare even though every class allows extra slots. Use the Pydantic models when instances carry extra fields.

### Validating an instance

`linkml-validate` checks the shape of every object. It cannot check links between objects, so also run the integrity check, which reports duplicate identifiers, references to undeclared or wrongly typed objects, back-references (`assay_reference`, `study_reference`) that disagree with the object they are embedded in (for a screen treatment, with the screen of every well that references it), registry placement (institutions in `institutions`; in an HCS package also image data in `image_data_files` and screen treatments in `screen_treatments`), well coordinates that disagree with `well_address`, and links stored in both directions that disagree (an acquisition's `output_data` and the `acquisition` of each image data file, a well's `image_acquisition` and the acquisition of its image files, a well's sample and the `samples` of its screen):

```bash
linkml-validate -s schemas/mim.yaml -C MIMHCSPackage my_package.yaml
python scripts/check_instance_integrity.py -C MIMHCSPackage my_package.yaml          # add --strict to fail on warnings
```

From Python: `mim_schema.validate_instance(data, "MIMHCSPackage")` and `mim_schema.check_integrity(data, "MIMHCSPackage")`.

### Verification

```bash
python scripts/check_schema_graph.py
python scripts/build_docs_data.py
python scripts/smoke_test_generated.py
python -m pytest
```

`scripts/check_schema_graph.py` fails on unresolved imports, unreachable modules, dangling references, duplicate URIs, inheritance/mixin cycles, and violations of the authoring conventions below. Import cycles caused by class-typed cross-references (LinkML guideline §8.1) are reported as warnings; LinkML resolves them correctly across generators.

### Excel export

Write a MIM package to an Excel workbook:

```bash
python scripts/export_mim_to_excel.py my_package.yaml my_package.xlsx
```

Additional Excel views:

```bash
python scripts/export_mim_excel_views.py my_package.yaml my_package
```

This produces `my_package_MIHCSME_view.xlsx` (including a `Registries` sheet), `my_package_flat_view.xlsx`, `my_package_registries_view.xlsx`, `my_package_EAV_view.xlsx`, `my_package_RDF_triples_view.xlsx`, and `my_package_JSON_payload_view.xlsx`.

### HCS workbook

`mim_schema.workbook` writes an HCS package as one Excel workbook that people can fill in by hand, and reads such a workbook back into a package. The empty workbook is `templates/bioimaging/hcs/MIM_HCS_workbook.xlsx`.

```bash
python -m mim_schema.workbook template my_screen.xlsx            # an empty workbook
python -m mim_schema.workbook read my_screen.xlsx my_screen.yaml [--namespace https://your.namespace/]
python -m mim_schema.workbook write package.yaml my_screen.xlsx
python -m mim_schema.workbook check package.yaml                 # would a round trip lose anything?
```

From Python: `read_workbook(path, warnings=None, namespace=None)`, `write_workbook(package, path)`, `check_round_trip(package)` and `write_template(path)` in `mim_schema.workbook`.

One workbook describes one screen, and its *Start here* sheet explains how to fill it in. It starts from the project: the sheets Project (the project, investigation and study), People (with the institutions of each person), Samples and Protocols (with the document of each protocol) are the foundation part that every domain shares; Screen (with the library file), Channels, Library, Plates and Wells hold the HCS part. Two sheets are hidden: Terms, and Package, which holds the package itself (its identifier namespace, name, version, comments and the schema it conforms to). Researchers do not fill in the Package sheet: `mim_schema.workbook write` fills it in from the package it writes, and where it is empty the reader uses the defaults described below. Each column's description, the `*` on required headers and the `(recommended)` on recommended ones come from the schema (`required` and `recommended` slots). The recommended fields are the material type of a sample, the plate format, the format of a protocol's document or the library file, and the unit of a dose or duration. Ontology terms are dropdowns from the hidden Terms sheet. It starts from the term lists in `mim_schema/data`, which are split like the schema: `foundation_terms.yaml` has the lists that any domain can use (UO units, taxa, material types, CRediT contributor roles, protocol types and treatment types), `bioimaging_terms.yaml` the imaging methods (the lookup list of the MIHCSME template and more FBbi methods, such as SIM, STED, PALM, STORM, cryo-EM and computed tomography), the visualization methods (the lookup list of the MIHCSME template) and the imaging protocol type, and `hcs_terms.yaml` the HCS lists (the study and assay types of the MIHCSME template, library types, reagent modalities, the HCS protocol types and well roles). A list that more than one file has, such as the protocol types, is joined in that order. Each term is checked in OLS, and the Terms sheet also lists every term the data use. A term that is not listed can be written as `label [CURIE]`, or added to the Terms sheet after unhiding it.

There are no identifier columns. Rows refer to each other by name: a well names its plate, treatment and cell line, the Project sheet names people and institutions of the People sheet, and the image acquisition names its protocol. The Roles column of the People sheet gives a person's roles in the investigation, so a person with roles is named as a Contributor on the Project sheet. The reader builds every identifier from those names under the identifier namespace, by the rules in the `mim_schema/workbook.py` docstring (for example `<namespace>well/<screen>/<plate>/<well>`). The namespace is `https://example.org/` unless the Package sheet or `read --namespace` gives another, and the package is named by the Package sheet or else by the screen's internal ID. Wells that list the same treatment, reagent, dose and duration share one record in `screen_treatments`. A protocol has a name, for example its MIHCSME field (*Imaging protocol*); its protocol type is optional, and a protocol with a document is a standard operating procedure (`MIMSOP`). Protocols may share a document, which is then one data file.

`write` and `check` list anything a package holds that the workbook has no place for (for example a second treatment in one well); `read` lists every problem it finds, each with its sheet and cell, and warns about each recommended column left empty (`read_workbook(path, warnings)` collects the warnings). CI checks that the test package survives the round trip unchanged, and a test checks that the empty workbook in `templates/` is the one `template` writes.

### MIHCSME converter

`scripts/convert_mihcsme.py` converts a filled MIHCSME workbook (template v3) into a MIM HCS package. Written as an HCS workbook, the package can then be checked and completed by hand:

```bash
python scripts/convert_mihcsme.py MIHCSME.xlsx PACKAGE.yaml
python -m mim_schema.workbook write PACKAGE.yaml MIM_HCS_workbook.xlsx
```

The converter writes only what the workbook states. A value the workbook does not have is left out rather than guessed. Where it reads more than the literal values, the package header says so:

- Rows whose Plate and CellLine values are exchanged are swapped back. A row counts as swapped when its Plate value cannot be a plate, because it repeats a well address, and is the cell line of other rows.
- A control well (remark Control) names its compound with a position label, for example DMSO_1 or Tunicamycin_c1a. The label stays the treatment's name, and the compound is the reagent.
- Ontology terms that MIHCSME gives as text (library type, taxon, dose unit, well role, protocol type) come from the term lists of the HCS workbook (`foundation_terms.yaml`, `bioimaging_terms.yaml` and `hcs_terms.yaml` in `mim_schema/data`). A value matches a term by its label, case ignored, or by one of its synonyms, case kept: a unit's synonyms are its exact synonyms in UO, so uM is micromolar and mM is millimolar. The assay type, technology type and visualization methods also come from the workbook's own lookup sheets. A cell may give its term as `label [CURIE]`.
- AssayConditions is read by the names of its columns, from the row that starts with Plate. A header such as `TimeTreatment(h)` gives the unit of TimeTreatment.
- MIHCSME has no field for the material type or the plate format, nor for the unit of TimeTreatment unless its header gives it. They are given as options (`--material-type 'cell line [CLO:0000031]'`, `--plate-format 384`, `--duration-unit 'hour [UO:0000032]'`); without an option the value is left out, and the HCS workbook shows the field as recommended.
- Each CellLine of AssayConditions is a sample. MIHCSME gives the Biosample fields (description, taxon, organism, clone and passage number, storage location) once for the whole workbook, so every sample gets them; when there are several, the package header names them.
- A well without a Treatment has no treatment record, and a well without a CellLine has no sample. A dose or duration given for a well without a Treatment is kept in the well's comment. A plate's replicate is the ReplID of its wells when they all have the same one; otherwise only the wells have one.
- Size C is the number of channels the workbook describes. When Image number of channels says otherwise, an image data comment keeps the declared number.
- The template defines NA only for Channel Transmission id, meaning no transmission channel was acquired. NA in any other field is kept as written, except where the field must be a link or a number: in Assay External URL it is left out, and a comment on the screen records it; in a number field, such as Image number of pixelsX or Number of plates, it is left out, and the package header says so.

The converter also reads the fields around the values. The note on the template version becomes a package comment. A data collaborator is known only by an ORCID iD, so each one becomes a person named by the iD and a contributor to the investigation. A user comment (Comments_User) becomes a comment on the record that holds the field: the person, project, investigation, study, sample, library, screen, protocol, image data or instrument. The plate fields are shared by every plate, the Biosample fields by every sample when there are several cell lines, and a data collaborator without an ORCID iD has no record, so comments on them become package comments.

The converter checks the whole workbook before it writes anything. A value without a term, a well listed twice, two cell lines whose names give one identifier (HeLa and hela), a number field that is not a number, or a missing Project ID or Assay internal ID (the identifiers are built from them) is listed with its cell, and the conversion stops once with the whole list. A missing term is added to its list in `mim_schema/data` after checking it in OLS, or written in its cell as `label [CURIE]`. Fields and AssayConditions columns that the converter does not read are printed as warnings and listed in the package header.

The MIHCSME workbooks are not in the repository (`examples/bioimaging/hcs/MIHCSME/` is git-ignored), so CI runs the converter only on a small workbook that `tests/test_convert_mihcsme.py` builds. The test package is regenerated with:

```bash
python scripts/convert_mihcsme.py \
  examples/bioimaging/hcs/MIHCSME/20230120_V3h_LEI-MIHCSME_iMV01sMV03aMV01.xlsx \
  tests/data/20230120_V3h_LEI-MIHCSME_iMV01sMV03aMV01_MIM_subset.yaml \
  --wells 20190207-p1-KIN1:K09,20190207-p1-KIN1:C03,20190207-p1-KIN1:J03,20190207-p1-KIN1:I19,20190222-p7-KIN1:E02 \
  --replace-email data.owner@example.org \
  --material-type 'cell line [CLO:0000031]' --plate-format 384 --duration-unit 'hour [UO:0000032]'
```

### Examples and test data

The empty MIHCSME workbook (`LEI-MIHCSME.xlsx`) is published on FAIRDOMHub as [LEI-MIHCSME - empty template](https://fairdomhub.org/data_files/6300). MIHCSME is described in [Hosseini et al., 2023](https://doi.org/10.1038/s41597-023-02367-w). The workbook has four metadata sheets (`InvestigationInformation`, `StudyInformation`, `AssayInformation`, `AssayConditions`) and four ontology lookup sheets. The empty MIM HCS workbook, laid out like MIHCSME with dropdowns for ontology terms, is `templates/bioimaging/hcs/MIM_HCS_workbook.xlsx` (see *HCS workbook* above).

The repository holds no filled examples. The test suite and CI use `tests/data/20230120_V3h_LEI-MIHCSME_iMV01sMV03aMV01_MIM_subset.yaml`: five wells of one MIHCSME screen (an FDA compound, a kinase inhibitor, a Tunicamycin and a DMSO control on one plate, and an FDA compound on a plate whose Plate and CellLine columns are swapped in the source). It is generated from the screen's MIHCSME workbook by `scripts/convert_mihcsme.py` (see *MIHCSME converter* above); its header lists the wells and the conversion notes, and the data owner's email is replaced. It is test data, not a template.

---

## Versioning policy

MIM uses semantic versioning for schema releases:

- **Schema version proper:** each module stores the full schema version in `version` (currently `0.1.0`).
- **0.x releases:** MIM stays below 1.0.0 until every planned domain is in. Until then any release may rename, remove or tighten elements, and the release notes list each such change. Terms use the `v0` namespace (`https://w3id.org/mim/v0/`).
- **1.0.0:** the first stable release. Every term moves once from `v0` to `v1`, and the two rules below apply from then on.
- **Backward-compatible minor releases:** may add classes, attributes, enums, or permissible values; must not remove or rename existing elements or tighten constraints.
- **Major releases:** may contain breaking changes.

Following LinkML guideline §4.2, the version also appears in two kinds of URI:

| URI | Form | Example | Changes at |
|-----|------|---------|------------|
| Publication URI (each module's `id`) | `https://w3id.org/mim/schemas/<full version>/<module path>` | `https://w3id.org/mim/schemas/0.1.0/foundation/assay` | every release |
| Term URIs (the `mim:` prefix) | `https://w3id.org/mim/v<major>/<term>` | `mim:Well` = `https://w3id.org/mim/v0/Well` | major releases only |

A profile's index module is published under its directory: `hcs/hcs.yaml` is `https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs`. Point `profile_specific_metadata.conforms_to` at the publication URI of the schema the data conform to.

**Identifiers in data** (`id`) are filled in by the software that creates the records, such as the MIM Portal, the HCS workbook reader and the MIHCSME converter; researchers do not enter them. The HCS workbook reader and the MIHCSME converter build them from names, and other software may create `urn:uuid:` identifiers. An identifier is unique and stable, and records refer to each other by it. It does not use `mim:`, because that namespace belongs to the schema's terms and moves with each major version; MIM has no namespace for data, so identifiers are in a namespace the data provider controls, or `urn:uuid:` URIs. External identifiers have their own slots and are not repeated in `id`: `orcid` for a person, `ror` for an institution, `doi` for a publication, `seek_id` for a SEEK item, and `external_references` for records in other repositories. The one exception is an external reference, whose `id` is the address of the record it points to. The test data use full URIs under `https://example.org/`, a domain reserved for examples (`https://example.org/agent/vlasveldmp`).

**Data instance versions:** `MIMPackage.version` is the metadata package version, not the MIM schema version. The schema version is part of `profile_specific_metadata.conforms_to`, the publication URI of the schema the package follows.

**Making a release:**
1. Replace the version string in every module under `schemas/`; this updates both `version` and `id`.
2. Update `pyproject.toml`, `mim_schema/__init__.py`, the version check in `.github/workflows/validate.yml`, the version strings in the `tests/test_guidelines.py` mutations, and the `conforms_to` values in the test data (`tests/data/`).
3. For a major release (including 1.0.0, which moves `v0` to `v1`), also change the `mim:` prefix in every module to the new major version.
4. Regenerate what is built from the schema: `python scripts/build_models.py`, `python scripts/build_docs_data.py`, and the empty HCS workbook (`python -m mim_schema.workbook template templates/bioimaging/hcs/MIM_HCS_workbook.xlsx`), which records the schema version and the schema's descriptions.

`scripts/check_schema_graph.py` fails if any module's `version`, `id` or `mim:` prefix is out of step with `schemas/mim.yaml`.

The `w3id.org/mim` redirects are not registered yet, so none of these URIs resolve. Before the first release, they need rules for `/mim/schemas/<version>/…` (the tagged schema files) and `/mim/v<major>/…` (term documentation).

## LinkML authoring conventions

The schema follows the LinkML guidelines for reusable schemas (v20261012):

- Classes use PascalCase with the `MIM` prefix; mixins carry the `Mixin` suffix and are only used as mixins.
- Every class and enum has an explicit URI. In the MIM namespace it drops the `MIM` prefix (`MIMAgent` → `mim:Agent`); where a JERM or PROV-O class matches exactly, that class is the URI (`MIMPerson` → `jerm:Person`).
- Attributes are defined locally on classes rather than as global slots, and no slot aliases are used.
- An attribute used by unrelated classes is defined once, in a mixin (for example `external_references` in `MIMExternalReferencesMixin`). Only the registries of `MIMPackage` repeat an attribute name, because they hold the records themselves.
- `MIMPackage` keeps one registry per kind of record (`data_files`, `documents`, `models`, `protocols`, …), not the single type-designated list of guideline §6.2. This is a project decision: per-kind registries let the schema constrain each kind, and they keep the package shape stable.
- Enumerations do not use enum inheritance and do not carry an `Enum` suffix.
- Permissible values use a consistent lowercase style and contain no spaces or special characters.
- Cross-references use the target class as their range (for example `study_reference` has range `MIMStudy`) rather than a free-form `uriorcurie` string.
- An attribute whose relationship JERM defines uses the JERM property as `slot_uri` (for example `title` → `jerm:title`, `authors` → `jerm:hasCreator`). A JERM property is the `slot_uri` of one attribute name only; partial matches are recorded with the builtin mapping metaslots (`exact_mappings`, `close_mappings`, `broad_mappings`, `narrow_mappings`, `related_mappings`).
- Every attribute has an explicit `slot_uri`: either an external term (for example `jerm:hasCreator`) or an IRI minted by MIM. A minted IRI follows one rule, derived from the attribute name alone:
  - a noun phrase becomes `has` plus the name in CamelCase, keeping singular or plural as written: `assay_category` → `mim:hasAssayCategory`, `external_references` → `mim:hasExternalReferences`;
  - a name that is already a verb phrase (first word `is`, `has` or `must`, or last word a preposition) is only camel-cased: `created_on` → `mim:createdOn`, `is_transmission_channel` → `mim:isTransmissionChannel`.

  The IRI does not name a class, because an attribute name denotes one relationship in every class: it has the same `slot_uri` and `range` everywhere, and a JSON-LD context maps a term to only one IRI. The rule never produces the bare `mim:<attribute>`, which `gen-owl` uses for the attribute's own property; an attribute declared with that IRI in several classes would lose its label and definitions.
- Custom annotations are structured (guideline §4.3). [`schemas/extensions/mim_annotations.yaml`](schemas/extensions/mim_annotations.yaml) is a meta-model extension: each of its classes defines a group of annotation tags and their allowed values, like a form to fill in. For example, `MIMJermRangeMetadata` defines `jerm_range`, which is required and must be a `jerm:` CURIE. An element that carries annotations names the form they follow in `instantiates`:

  ```yaml
  technology_type:
    range: MIMOntologyTerm
    instantiates:
      - mim:JermRangeMetadata   # the annotations below follow this form
    annotations:
      jerm_range: jerm:Technology_type
  ```

  `instantiates` describes the schema itself. It does not change the attribute's range, it is not inheritance, and it does not affect instance data: it is not in the JSON-LD context or the OWL output, and the generated Python models only copy it as metadata. Only `scripts/check_schema_graph.py` reads it, to report unknown tags, missing required tags and invalid values. Each tag is defined by one extension class only, so the check names the entry an element is missing, and `python scripts/check_schema_graph.py --fix` adds it, in the module's own layout. When you write a module or a profile, you can therefore write the annotations alone and let `--fix` add the `instantiates` entries. The extension is not imported by `schemas/mim.yaml`. The schema status uses the builtin `status` metaslot.
- Optional back-references to an embedding parent carry the annotation `must_match_embedding_parent: true` (`instantiates: [mim:BackReferenceMetadata]`); the integrity check verifies them. `scripts/check_schema_graph.py` finds every reference that can point to a record embedding its own record, directly or through a chain (screen → plate → well → treatment), and requires the annotation there: `true` for a back-reference, `false` for a reference to another record of that class.
- A web page or a file format is often cited in several places. `MIMExternalReference` and `MIMFileFormat` carry the annotation `identical_repeats_allowed: true` (`instantiates: [mim:IdenticalRepeatsMetadata]`). Such a record keeps its identifier wherever it is cited, so RDF, JSON-LD and RO-Crate exports give it one node, and the integrity check accepts the identifier declared again with identical content. A repeat with different content is an error. Records of other classes are declared once and referenced by id.
- Type-designated polymorphism uses a string discriminator with `designates_type: true` and concrete subclasses with `equals_string`; enums are not used as type designators. Kinds of agents, for example, are the subclasses `MIMPerson`, `MIMInstitution`, `MIMDepartment`, `MIMGroup`, and `MIMSoftwareAgent` (`agent_type: MIMPerson`), and only `MIMPerson` has name, ORCID and affiliation fields.
- Agents are in three modules whose imports have no cycle:
  - `foundation/agent.yaml`: the abstract `MIMAgent`, `MIMSoftwareAgent`, the contributors mixin and `MIMContribution`;
  - `foundation/institution.yaml`: `MIMInstitution`, and the `MIMDepartment` and `MIMGroup` that are `part_of` institutions;
  - `foundation/person.yaml`: `MIMPerson` and its `affiliations`.

  An institution is a `prov:Organization`, which PROV-O makes a `prov:Agent`. So it is a `MIMAgent` that can be credited as a contributor or member, while a package still declares it in `institutions`, not `agents`.
- Roles belong to a contribution, not to an agent: `contributors` and a project's `members` are lists of `MIMContribution` records, each an `agent` (a reference) with the `roles` it had in that record, because a person can have different roles in different records.
- Every record that has an identifier has `comments` (`MIMCommentedMixin`).
- A type designator is required where its class is abstract (`agent_type`, `asset_type`, `value_type`) and defaults to the class where the class is concrete (`assay_category`, `process_type`, `component_type`), so that a record of the class itself may leave it out.
- A value that a submission should give but may not know is `recommended: true` rather than `required` (the material type, the plate format, a data file's format, a quantity's unit). Validation still accepts it empty; the HCS workbook marks it and warns.
- Whenever a multivalued attribute sets `inlined: true`, it also sets `inlined_as_list` explicitly.
- Every class declares `extra_slots: {allowed: true}` (project decision: the model stays open for user-defined fields).
- `scripts/check_schema_graph.py` enforces these conventions.