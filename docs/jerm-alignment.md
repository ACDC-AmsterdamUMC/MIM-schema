# JERM alignment of the MIM schema

MIM builds on [JERM](https://github.com/FAIRdom/JERMOntology), the Just Enough Results Model ontology behind FAIRDOM-SEEK. This document records which JERM classes and properties the MIM schema reuses, which ones it only maps to, and which MIM concepts JERM does not cover. The JERM gaps are candidates for JERM updates.

Compared against `JERM.owl` from the `master` branch of FAIRdom/JERMOntology, downloaded on 2026-12-22. That file has 294 JERM classes: 30 structural classes and 264 vocabulary terms (assay types, technology types, factors, characteristics, formats, biological entities). It also has 47 JERM properties, 23 object properties and 24 data properties.

## Summary

| | Uses the JERM term as its URI | Mapped to a JERM term | No JERM counterpart | Total |
|---|---:|---:|---:|---:|
| MIM classes (mixins not counted) | 20 | 4 | 36 | 60 |
| MIM attribute names | 18 | 17 | 181 | 216 |

Before this alignment, 16 classes and 7 attribute names used JERM URIs, and `seek_id` had an exact mapping to `jerm:seekID`. Five more JERM links were written only as free-text annotations: `jerm_source_property` on three `MIMAssay` attributes, and two mappings on `MIMFactor`. They are now builtin mappings.

MIM now uses 54 JERM terms: 28 classes, 13 object properties and 13 data properties. That covers 20 of JERM's 30 structural classes and 26 of its 47 properties.

JERM covers the core of MIM well: the ISA hierarchy (project, investigation, study, assay), research assets (data, models, protocols, SOPs, publications), samples, organisms and strains, and persons. It lacks the following, which MIM needs:

- agents other than persons;
- institutions, funding and licenses;
- external references;
- typed values with units;
- protocol parameters and protocol components other than instruments and software;
- study designs and measurements;
- the document, presentation and workflow asset types that SEEK itself has;
- everything specific to high-content screening and imaging.

## How MIM reuses JERM

1. **Exact class → `class_uri`.** When a MIM class means the same as a JERM class, the JERM class is the class URI. For example, `MIMStudy` → `jerm:Study` and `MIMPerson` → `jerm:Person`. The JSON-LD context maps the class to this URI; the OWL output links the native class to it with `skos:exactMatch`.
2. **Exact property → `slot_uri`.** When an attribute means the same as a JERM property, the JERM property is the attribute's URI. For example, `title` → `jerm:title` and `authors` → `jerm:hasCreator`. A JERM property is the `slot_uri` of one attribute name only, so that the JSON-LD context and the OWL output stay unambiguous. `scripts/check_schema_graph.py` enforces this (duplicate `slot_uri`).
3. **Partial match → builtin mappings.** A MIM element that corresponds only partly to a JERM term records it with a LinkML mapping metaslot:
   - `exact_mappings`: the same meaning, but the JERM property is already the `slot_uri` of another attribute;
   - `broad_mappings`: the JERM term is broader;
   - `narrow_mappings`: the JERM term is narrower;
   - `close_mappings`: similar meaning, but a different structure (for example, a JERM string property versus a MIM ontology-term object);
   - `related_mappings`: related, but not interchangeable.

   The OWL output turns these into `skos:*Match` triples.
4. **Different range → `jerm_range`.** When MIM uses a broader or MIM-specific range than JERM, the attribute records JERM's range in the structured annotation `jerm_range`, defined in `schemas/extensions/mim_annotations.yaml`. For example, `authors` has the range `MIMAgent`, where JERM uses `jerm:Person`.
5. **Alignment status.** Two class annotations, defined in `schemas/extensions/mim_annotations.yaml`, record how a class is aligned. `alignment_status` gives the kind of alignment (`aligned`, `aligned_with_mim_extensions` or `mim_extended_with_mapping`) and names no standard. `aligned_standards` names the standards: JERM, PROV-O, MIHCSME or REMBI, for example `PROV-O / JERM`. A profile for a new standard needs no change to the extension.

## Classes

| MIM class | Module | JERM term | MIM `class_uri` | `alignment_status` (`aligned_standards`) |
|---|---|---|---|---|
| `MIMAssay` | `assay` | `jerm:Assay` (class_uri) | `jerm:Assay` | aligned_with_mim_extensions (JERM) |
| `MIMAsset` | `asset` | `jerm:Asset` (class_uri) | `jerm:Asset` | aligned_with_mim_extensions (JERM) |
| `MIMDataFile` | `data_file` | `jerm:Data` (class_uri) | `jerm:Data` | aligned_with_mim_extensions (JERM) |
| `MIMFileFormat` | `file_format` | `jerm:Format` (class_uri) | `jerm:Format` | aligned_with_mim_extensions (JERM) |
| `MIMHardwareComponent` | `hardware_component` | `jerm:Instrument` (class_uri) | `jerm:Instrument` | aligned_with_mim_extensions (JERM) |
| `MIMInvestigation` | `investigation` | `jerm:Investigation` (class_uri) | `jerm:Investigation` | aligned_with_mim_extensions (JERM) |
| `MIMMaterial` | `material` | `jerm:Material_entity` (class_uri) | `jerm:Material_entity` | aligned_with_mim_extensions (JERM) |
| `MIMModel` | `model` | `jerm:Model` (class_uri) | `jerm:Model` | aligned_with_mim_extensions (JERM) |
| `MIMOrganism` | `organism` | `jerm:Organism` (class_uri) | `jerm:Organism` | aligned_with_mim_extensions (JERM) |
| `MIMPerson` | `agent` | `jerm:Person` (class_uri) | `jerm:Person` | aligned_with_mim_extensions (JERM) |
| `MIMProject` | `project` | `jerm:Project` (class_uri) | `jerm:Project` | aligned_with_mim_extensions (JERM) |
| `MIMProtocol` | `protocol` | `jerm:Protocol` (class_uri) | `jerm:Protocol` | aligned_with_mim_extensions (JERM) |
| `MIMPublication` | `publication` | `jerm:Publication` (class_uri) | `jerm:Publication` | aligned_with_mim_extensions (JERM) |
| `MIMSOP` | `sop` | `jerm:SOP` (class_uri) | `jerm:SOP` | aligned_with_mim_extensions (JERM) |
| `MIMSample` | `sample` | `jerm:Sample` (class_uri) | `jerm:Sample` | aligned_with_mim_extensions (JERM) |
| `MIMSampleCharacteristicValue` | `sample_characteristic_value` | `jerm:Characteristics_for_sample` (class_uri) | `jerm:Characteristics_for_sample` | aligned_with_mim_extensions (JERM) |
| `MIMSoftwareComponent` | `software_component` | `jerm:Software` (class_uri) | `jerm:Software` | aligned_with_mim_extensions (JERM) |
| `MIMStrain` | `strain` | `jerm:Strain` (class_uri) | `jerm:Strain` | aligned_with_mim_extensions (JERM) |
| `MIMStudy` | `study` | `jerm:Study` (class_uri) | `jerm:Study` | aligned_with_mim_extensions (JERM) |
| `MIMTreatment` | `treatment` | `jerm:treatment` (class_uri) | `jerm:treatment` | aligned_with_mim_extensions (JERM) |
| `MIMFactor` | `factor` | `jerm:Experimental_factors` (broad mapping); `jerm:Factors_studied` (related mapping) | `mim:Factor` | aligned_with_mim_extensions (JERM) |
| `MIMProcess` | `process` | `jerm:process` (broad mapping) | `prov:Activity` | mim_extended_with_mapping (PROV-O / JERM) |
| `MIMSampleCharacteristicDefinition` | `sample_characteristic_definition` | `jerm:Characteristics_for_sample` (related mapping) | `mim:SampleCharacteristicDefinition` | |
| `MIMScreen` | `screen` | `jerm:Experimental_assay` (broad mapping) | `mim:Screen` | aligned (MIHCSME) |

Notes:

- Every subclass of a JERM-aligned class is a JERM class too. For example, `MIMImageData` is a `MIMDataFile` (`jerm:Data`), `MIMImagingInstrument` is a `MIMHardwareComponent` (`jerm:Instrument`), and `MIMScreenTreatment` is a `MIMTreatment` (`jerm:treatment`).
- `MIMScreen` is a `MIMAssay`, so it is a `jerm:Assay`; it also has a broad mapping to JERM's subclass `jerm:Experimental_assay`.
- `MIMProcess` is one run of a protocol within an assay (it has `protocol` and `assay_reference`). JERM's `process` is broader: it is also the parent of `jerm:Investigation`, `jerm:Study` and `jerm:Assay`, so it is a broad mapping. The class URI stays `prov:Activity`.
- `MIMSampleCharacteristicValue` is one characteristic of one sample (a definition plus a value), which is what an instance of `jerm:Characteristics_for_sample` is. `MIMSampleCharacteristicDefinition` is the kind of characteristic, which corresponds to the JERM subclasses such as `jerm:genotype` (see [JERM vocabularies as values](#jerm-vocabularies-as-values)).
- The other agent classes use PROV-O, which JERM builds on (`jerm:Person` is a `prov:Person`): `MIMAgent` → `prov:Agent`, `MIMSoftwareAgent` → `prov:SoftwareAgent`, and `MIMInstitution` → `prov:Organization`. `MIMDepartment` and `MIMGroup` have broad mappings to `prov:Organization`. JERM has no institution or organization class, so PROV-O decides here: a `prov:Organization` is a `prov:Agent`, and `MIMInstitution` is therefore a subclass of `MIMAgent`, the one class for institutions used as affiliations, funders, project members and contributors.

## Attributes

| Attribute | Defined in | JERM term | MIM range | JERM range (`jerm_range`) |
|---|---|---|---|---|
| `assay_reference` | `MIMAssayReferenceMixin` | `jerm:isPartOf` (slot_uri) | `MIMAssay` | `jerm:Assay` |
| `authors` | `MIMPublication` | `jerm:hasCreator` (slot_uri) | `MIMAgent` | `jerm:Person` |
| `characteristics` | `MIMSample` | `jerm:hasCharacteristics` (slot_uri) | `MIMSampleCharacteristicValue` | |
| `derived_from` | `MIMSample` | `jerm:isDerivedFrom` (slot_uri) | `MIMMaterial` | |
| `description` | `MIMDescribedMixin` | `jerm:description` (slot_uri) | `string` | |
| `doi` | `MIMPublication` | `jerm:DOI` (slot_uri) | `uri` | |
| `factors_studied` | `MIMSOP` | `jerm:hasPart` (slot_uri) | `MIMFactor` | `jerm:Factors_studied` |
| `format` | `MIMFormatMixin` (`MIMDataFile`, `MIMModel`) | `jerm:hasFormat` (slot_uri) | `MIMFileFormat` | `jerm:Data_file_format` (data files), `jerm:Model_format` (models) |
| `internal_id` | `MIMInternalIdMixin` (`MIMInvestigation`, `MIMStudy`, `MIMAssay`) | `jerm:labInternalID` (slot_uri) | `string` | |
| `investigations` | `MIMProject` | `jerm:hasItem` (slot_uri) | `MIMInvestigation` | |
| `model_number` | `MIMHardwareComponent` | `jerm:instrumentModel` (slot_uri) | `string` | |
| `produced_by_project_reference` | `MIMAsset` | `jerm:itemProducedBy` (slot_uri) | `MIMProject` | `jerm:Project` |
| `seek_id` | `MIMSeekIDMixin` | `jerm:seekID` (slot_uri) | `uri` | |
| `title` | `MIMNamedMixin` | `jerm:title` (slot_uri) | `string` | |
| `version` | `MIMVersionedMixin` | `jerm:version` (slot_uri) | `string` | |
| `web_link` | `MIMProject` | `jerm:webLink` (slot_uri) | `uri` | |
| `assay_type` | `MIMAssay` | `jerm:hasType` (broad mapping) | `MIMOntologyTerm` | `jerm:Assay_type` |
| `technology_type` | `MIMAssay` | `jerm:hasType` (broad mapping) | `MIMOntologyTerm` | `jerm:Technology_type` |
| `study_reference` | `MIMAssay` | `jerm:isPartOf` (broad mapping) | `MIMStudy` | `jerm:Study` |
| `processes` | `MIMAssay` | `jerm:hasPart` (broad mapping) | `MIMProcess` | |
| `samples` | `MIMAssay` | `jerm:hasInput` (broad mapping) | `MIMSample` | |
| `assays` | `MIMStudy` | `jerm:hasPart` (broad mapping) | `MIMAssay` | |
| `studies` | `MIMInvestigation` | `jerm:hasPart` (broad mapping) | `MIMStudy` | |
| `input_data`, `input_materials` | `MIMProcess` | `jerm:hasInput` (broad mapping) | `MIMDataFile`, `MIMMaterial` | |
| `output_data`, `output_materials` | `MIMProcess` | `jerm:hasOutput` (broad mapping) | `MIMDataFile`, `MIMMaterial` | |
| `performers` | `MIMProcess` | `jerm:hasContributor` (broad mapping) | `MIMAgent` | |
| `refseq_accession` | `MIMScreeningReagent` | `jerm:sequenceAccession` (broad mapping) | `string` | |
| `manufacturer` | `MIMManufacturerMixin` | `jerm:manufacturer` (narrow mapping) | `string` | |
| `contributors` | `MIMContributorsMixin` | `jerm:hasContributor` (close mapping) | `MIMContribution` | |
| `license` | `MIMLicenseMixin` | `jerm:termsOfDistribution` (close mapping) | `MIMLicense` | |
| `members` | `MIMProject` | `jerm:isAssociatedWith` (close mapping) | `MIMContribution` | |
| `taxon` | `MIMOrganism` | `jerm:NCBI_ID` (close mapping) | `MIMOntologyTerm` | |
| `unit` | `MIMUnitMixin` | `jerm:units` (close mapping) | `MIMOntologyTerm` | |

`MIMMeasurement.attribution` uses `prov:wasAttributedTo`, the PROV-O property that `jerm:hasContributor` specializes.

Why some exact matches are mappings, not URIs:

- `jerm:hasPart` already identifies `MIMSOP.factors_studied` (JERM: an SOP has part some factors studied).
- `jerm:isPartOf` already identifies `assay_reference`.
- `contributors` and `members` hold contributions (`MIMContribution`: an agent and the roles it had in the record), not persons, so `jerm:hasContributor` and `jerm:isAssociatedWith`, which link a record to a person, are close mappings. A contribution's `agent` is `prov:agent` and its `roles` are `prov:hadRole`, as in PROV-O's qualified attribution.

Making another attribute name share one of these URIs would map two JSON-LD terms to one property. Where two classes hold the same thing, they share one attribute instead: data files and models both use `format`, defined once in `MIMFormatMixin` with `jerm:hasFormat`, and each class records its JERM range (`jerm:Data_file_format`, `jerm:Model_format`) in `slot_usage`.

- `jerm:manufacturer` has the domain `jerm:Instrument`. Using it on plates or screening libraries would make them instruments in OWL, so the shared `manufacturer` attribute keeps `mim:hasManufacturer`.

## JERM vocabularies as values

Several MIM attributes hold ontology terms (`MIMOntologyTerm`, with a `curie` and a `label`), and JERM provides term lists that fit them:

| MIM attribute | JERM terms | Examples |
|---|---|---|
| `MIMAssay.assay_type` | `jerm:Assay_type` subtree (75 terms) | `jerm:Single_cell`, `jerm:Cell_count`, `jerm:Cell_cycle` |
| `MIMAssay.technology_type` | `jerm:Technology_type` subtree (70 terms) | `jerm:Imaging`, `jerm:Microscopy`, `jerm:Flow_cytometry`, `jerm:RNA-Seq` |
| `MIMSampleCharacteristicDefinition.characteristic_term` | `jerm:Characteristics_for_sample` subtree (37 terms) | `jerm:cell_type`, `jerm:genotype`, `jerm:phenotype`, `jerm:disease_state`, `jerm:organism_part` |
| `MIMFactor.factor_type` | `jerm:Factors_studied` subtree (22 terms) | `jerm:Concentration`, `jerm:Temperature`, `jerm:Time_series`, `jerm:pH` |
| `MIMFileFormat.format_term` | `jerm:Data_file_format`, `jerm:Model_format`, `jerm:SOP_file_format` | `jerm:MAGE-TAB`, `jerm:SBML_format`, `jerm:CellML` |
| `MIMMaterial.material_type` | `jerm:Biological_entity` subtree (17 terms) | `jerm:Cell_line`, `jerm:Compound`, `jerm:Protein`, `jerm:tissue` |
| `MIMStrain.phenotype` | `jerm:phenotype` subtree (9 terms) | `jerm:carbonSourcePhenotype`, `jerm:energySourcePhenotype` |
| `MIMStrain.genotype` | `jerm:mutationType` and `jerm:ploidy` subtrees (`jerm:genotype` itself has no subterms) | `jerm:deletion`, `jerm:insertion`, `jerm:haploid` |

The HCS example uses EFO for `assay_type` and FBbi for `technology_type`. Those vocabularies are more specific for screening and imaging. JERM's `jerm:Microscopy` and `jerm:Imaging` can be recorded as well, for SEEK compatibility. JERM has no assay type for high-content screening.

## What JERM does not cover

### General concepts (candidates for JERM updates)

These concepts are not specific to a domain and fit the scope of JERM and SEEK.

| Concept | MIM elements | In JERM | Suggested update |
|---|---|---|---|
| Agents other than persons | `MIMAgent`, `MIMInstitution`, `MIMDepartment`, `MIMGroup`, `MIMSoftwareAgent` | Only `jerm:Person`; `jerm:hasContributor` and `jerm:hasCreator` have the range `jerm:Person` | Widen the range of `hasContributor`/`hasCreator` to `prov:Agent` (JERM already makes `jerm:Person` a `prov:Person`); add organization and group classes, or reuse `prov:Organization` |
| Person details | `MIMPerson.first_name`, `middle_name`, `last_name`, `orcid`, `affiliations`; `MIMAgent.email` | `jerm:Person` has only `seekID` | Add name, ORCID, email and affiliation properties (or reuse FOAF/schema.org) |
| Contributor roles | `MIMContribution` (`agent`, `roles`) in `contributors` and `members` | `jerm:hasContributor` links a record to a person directly, with no place for the role the person had in that record | Add a qualified contribution (an agent with its roles), or reuse PROV-O `qualifiedAttribution` with `hadRole` |
| Institutions | `MIMInstitution` (`ror`, `address`, `web_page`), `MIMDepartment.part_of`, `MIMGroup.part_of` | None | Add an institution class with a ROR identifier, as a subclass of `prov:Organization` |
| Funding | `MIMFunding` (`funder`, `award_number`, `award_url`, `applicants`), `funding` | `jerm:Programme` ("multiple scientific investigations from the same funding initiative") is the closest | Add a funding/grant class and a `hasFunding` property |
| Licenses | `MIMLicense`, `license` | `jerm:termsOfDistribution`, a string, used only on `jerm:Model` | Use `dct:license` (with a license resource) for every asset |
| Asset types | `MIMDocument`, `MIMPresentation`, `MIMWorkflow`, `file` | None (SEEK has documents, presentations and workflows) | Add `jerm:Document`, `jerm:Presentation`, `jerm:Workflow` under `jerm:Asset` |
| External references | `MIMExternalReference`, `external_references` | Only identifier data properties (`DOI`, `pubmedID`, `NCBI_ID`, `sequenceAccession`) | Add a cross-reference property, or reuse `dct:identifier`/`rdfs:seeAlso` |
| Publication details | `journal`, `publication_year` | Only `DOI` and `pubmedID` | Add venue and year, or reuse `dct:bibliographicCitation`/BIBO |
| Study design | `MIMStudyDesign` (`design_type`, `factors`) | `jerm:Experimental_design_type` is only a term (under `Microarray_factors`) | Add a study design class linked to factors |
| Protocol execution | `MIMProcess.protocol`, `performed_on`, `parameter_values`, `measurements` | `jerm:process` has inputs, outputs and contributors, but no link to the protocol it executes | Add an `executesProtocol` property (or reuse `prov:used`/OBI `realizes`) |
| Parameters | `MIMParameterSpecification`, `MIMParameterValue` | None | Add parameter classes (protocol parameter, parameter value) |
| Treatment conditions | `MIMHCSPackage.screen_treatments`: a treatment (agent, dose, duration) declared once and referenced from every well that received it | `jerm:treatment` is a process, that is one event; nothing describes a condition that many samples share apart from the events that applied it | Distinguish a treatment condition (what is applied, as factor values) from a treatment process (one application, with date and performer). MIM uses a shared `MIMScreenTreatment` for the condition and leaves its date and performers empty |
| Measurements and typed values | `MIMMeasurement`, `MIMValue` and its subclasses (quantity with unit, categorical, date, text) | `jerm:units` (a string) and `jerm:timepoint` (an integer) on factors studied; `jerm:Measured_item` has no terms | Add a value pattern with units (or reuse QUDT/OBI/schema.org `QuantitativeValue`) |
| Reagents and protocol components | `MIMProtocolComponent`, `MIMReagentComponent` (`catalog_number`, `lot_number`, `manufacturer`) | `jerm:Instrument` and `jerm:Software` exist; `jerm:Compound` is a biological entity, not a reagent; no "protocol has component" property | Add a reagent class and a `hasComponent` property for protocols |
| File details | `MIMDataFile.location`, `checksum`; `MIMFileFormat.media_type`, `file_extension` | None | Reuse DCAT (`dcat:downloadURL`, `dcat:mediaType`) and SPDX (`spdx:checksum`) |
| Ontology-term records | `MIMOntologyTerm`, `MIMOntologySource` | Not needed: JERM terms are themselves classes | No update; these classes are how MIM records terms from any ontology |

### Domain-specific concepts (better covered by domain standards)

- **High-content screening (MIHCSME):** `MIMScreen` (broad mapping to `jerm:Experimental_assay`), `MIMScreeningLibrary`, `MIMScreeningReagent`, `MIMScreenTreatment`, `MIMPlate`, `MIMWell`, and `MIMHCSPackage`. JERM's `Assay_type` has no screening term. A screening assay type would be useful in JERM for SEEK users, and plate and well classes could be added if SEEK wants to describe screens.
- **Imaging (REMBI):** `MIMImageAcquisition`, `MIMImageData`, `MIMImagingChannel`, and `MIMImagingInstrument`. JERM has only the technology types `Imaging`, `Microscopy`, `FRAP`, and `Electron_scanning_microscopy`. REMBI, OME, and FBbi describe these in detail.

### MIM infrastructure (no JERM counterpart needed)

`MIMPackage`, `MIMProfileSpecificMetadata`, and the type designators (`asset_type`, `process_type`, `agent_type`, ...) describe how MIM instance data are serialized, not the research itself.

## Issues in JERM found while aligning

1. **Contributor range.** `jerm:hasContributor` and `jerm:hasCreator` accept only `jerm:Person`, but organizations and software also contribute. JERM already makes these properties sub-properties of `prov:wasAttributedTo`, whose range is `prov:Agent`.
2. **Domain of `manufacturer`.** `jerm:manufacturer` has the domain `jerm:Instrument`, so it cannot be reused for reagents, plates, or libraries without making them instruments.
3. **Dublin Core links.** `jerm:title`, `jerm:description`, and `jerm:identifier` are not sub-properties of `dct:title`, `dct:description`, and `dct:identifier`, although JERM declares those properties.
4. **Software is material.** `jerm:Software` is a subclass of `jerm:Equipment` and so of `jerm:Material_entity`.
5. **SEEK-specific definition of Person.** `jerm:Person` is defined as "a Person who is associated with a SEEK project".
6. **Naming.** Some class names are lower-case (`jerm:process`, `jerm:treatment`, `jerm:cell`, `jerm:tissue`) or mixed-case (`jerm:Intracellular_metabolite_Concentration`).
7. **Duplicate terms.** `jerm:Post-translational_modification` (under `jerm:Proteomics`) and `jerm:Post_translational_modification` (under `jerm:Model_analysis_type`) differ only in punctuation.
8. **Empty class.** `jerm:Measured_item` has no subclasses.
9. **`webLink` as identifier.** `jerm:webLink` is a sub-property of `jerm:identifier`, although a web link is not necessarily an identifier.
10. **Generic `isAssociatedWith`.** `jerm:isAssociatedWith` has no domain or range and links both projects with persons and samples with data. A dedicated property for project members would be clearer.

## JERM terms MIM does not use

- **Structural classes:**
  - `jerm:Programme`, `jerm:Data_sample`, and `jerm:Sample_preparation_protocol`: candidates if MIM needs them;
  - `jerm:Modelling_analysis`, `jerm:Informatics_analysis`, `jerm:Simulation_data`, and `jerm:SBML_model`: modelling, which is outside MIM's current profiles;
  - `jerm:Information_entity`, `jerm:Equipment`, and `jerm:Biological_entity`: upper classes.
- **Properties MIM could add:**
  - `jerm:pubmedID` (publications);
  - `jerm:samplingDate` (samples), and `jerm:ageOfSpecimen`, `jerm:donationDate` and `jerm:dateOfDeath` (no domain in JERM; for specimens and donors). MIM records these as sample characteristics today;
  - `jerm:externalSupplierID` (strains);
  - `jerm:investigates` (assay or project to organism; in MIM the organism is reached through the assay's samples).
- **Properties MIM does not need:**
  - `jerm:ECNumber`, `jerm:sabioRKID`, `jerm:reactionCatalyst`, and `jerm:timepoint`;
  - `jerm:identifier`, which MIM covers with more specific properties;
  - `jerm:isConstructedFrom` and `jerm:isValidatedBy`, which describe modelling;
  - `jerm:usesTechnology`, which links assay types to technology types, not assays;
  - the inverse properties `jerm:isContributorOf`, `jerm:isCreatorOf`, `jerm:isFormatOf`, `jerm:isInvestigatedBy`, `jerm:isTypeOf`, and `jerm:technologyUsedIn`.

## Keeping the alignment consistent

- `scripts/check_schema_graph.py` rejects a JERM property used as the `slot_uri` of two attribute names. It also checks that every CURIE uses a declared prefix and that every annotation (`alignment_status`, `jerm_range`, ...) conforms to `schemas/extensions/mim_annotations.yaml`.
- `tests/test_guidelines.py::test_jerm_terms_are_reused` pins the JERM class and slot URIs listed above. Update it together with this document.
