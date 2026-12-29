# Bioimaging profile

This profile adds microscopy metadata to MIM. It extends the [MIM foundation](../../foundation/) with modules aligned with [REMBI](https://www.ebi.ac.uk/bioimage-archive/rembi-help-overview/) and, for high-content screening (HCS), with [MIHCSME](https://doi.org/10.1038/s41597-023-02367-w) (Hosseini et al., 2023, *FAIR High Content Screening in Bioimaging*).

This repository started as *ISA and REMBI Compliant Modular Metadata Schemas*. The background below comes from that project's README and still explains why this profile exists. For MIM as a whole, see the [main README](../../../README.md).

## The problem

Biological imaging can drive significant biomedical breakthroughs. However, images captured by one laboratory are often not **"interoperable"** and cannot be readily interpreted or utilized by others, leading to inefficiencies and slowing down scientific advances.

**At the heart of this interoperability crisis lies a metadata gap**. High-quality imaging experiments require rich metadata (from experimental conditions to analytical methods) to ensure rigor, reproducibility, interpretability, and data reuse. Without harmonized approaches to capture and share this contextual information, valuable images lose scientific utility.

The [**REMBI recommendations**](https://www.ebi.ac.uk/bioimage-archive/rembi-help-overview/) (REcommended Metadata for Biological Images) offer a framework for the bioimaging community to standardize imaging metadata collection, enhancing both pre-publication data management and post-publication archiving and reuse. Developed as a community-driven initiative, REMBI addresses a broad range of bioimaging use cases and is supported by public repositories like the [BioImage Archive (BIA)](https://www.ebi.ac.uk/bioimage-archive/rembi-model-reference/). However, a key limitation of REMBI is its lack of support for integrating bioimaging data with multiomics datasets.

The [**ISA framework**](https://doi.org/10.1093/bioinformatics/btq415) (Investigation-Study-Assay) is a [general-purpose metadata format](https://isa-tools.org/format/specification.html) designed to standardize experimental data management. It facilitates bottom-up metadata curation, supports community-defined reporting standards, and streamlines submissions to public repositories. However, a key limitation of ISA is its lack of native support for imaging experiments.

## The approach

The profile combines the strengths of ISA and REMBI and uses modular schema design to **promote sustainable, community-driven, bottom-up standards**:

- **The experimental structure comes from the MIM foundation.** Projects, investigations, studies, assays, processes, protocols, samples and data files are foundation classes, aligned with JERM. Imaging data therefore sit in the same structure that the planned multiomics profiles will use (their folders, `genomics/`, `proteomics/`, `metabolomics/` and `flowcytometry/`, are reserved).
- **The imaging detail comes from this profile.** Each module extends a foundation class (`MIMProcess`, `MIMDataFile`, `MIMHardwareComponent`, `MIMAssay`, `MIMReagentComponent`, `MIMTreatment`, `MIMPackage`) instead of redefining it.
- **The schemas are written in [LinkML (YAML)](https://linkml.io/linkml/intro/overview.html).** LinkML generates JSON Schema, OWL, SHACL and Python classes from the same source.
- **Every data class accepts extra slots**, so a lab can record a field that the profile does not define yet.

The first version shipped REMBI biosample templates as TAB and YAML files in a `sample/` folder. These are removed: a biosample is now a foundation `MIMSample`, with organism, strain and ontology-backed characteristics.

![REMBI modular community schemas](../../../images/REMBI-compatible_modular-schemas.png "REMBI modular community schemas")

*The original concept: REMBI's components as modular, ontology-enriched templates. In MIM, each component is a LinkML class (see [REMBI components in MIM](#rembi-components-in-mim)).*

## Modules

| Module | Class | Extends | What it records | Aligned with |
|---|---|---|---|---|
| [`bioimaging.yaml`](bioimaging.yaml) | | | Index module: imports the four modules below | REMBI, MIHCSME |
| [`image_acquisition.yaml`](image_acquisition.yaml) | `MIMImageAcquisition` | `MIMProcess` | Imaging method, instrument used, interval between time points | REMBI, MIHCSME |
| [`image_data.yaml`](image_data.yaml) | `MIMImageData` | `MIMDataFile` | Image size in X, Y, Z, C and T; physical pixel size; the acquisition that produced it; its channels | REMBI, MIHCSME |
| [`imaging_channel.yaml`](imaging_channel.yaml) | `MIMImagingChannel` | | Channel index; transmitted light or not; visualization method; visualized entity and its ontology term; label (the channel's title); excitation and emission wavelengths; exposure time | REMBI, MIHCSME |
| [`imaging_instrument.yaml`](imaging_instrument.yaml) | `MIMImagingInstrument` | `MIMHardwareComponent` | Micro-Meta App reference; external references; objective magnification and numerical aperture; immersion medium; detector type | REMBI, with MIM extensions |

## REMBI components in MIM

| REMBI component | In MIM | Module |
|---|---|---|
| Study | `MIMStudy`, inside `MIMInvestigation` and `MIMProject` | foundation |
| Study component | `MIMAssay`; for HCS, `MIMScreen` | foundation; `hcs/screen.yaml` |
| Biosample | `MIMSample`: organism, strain, characteristics | foundation |
| Specimen | No dedicated class yet. Record preparation steps as a `MIMProcess` with a protocol and parameter values; describe staining per channel in `MIMImagingChannel` | foundation; `imaging_channel.yaml` |
| Image acquisition | `MIMImageAcquisition`, `MIMImagingInstrument`, `MIMImagingChannel` | this profile |
| Image data | `MIMImageData` | `image_data.yaml` |
| Image correlation | Not modelled yet | |
| Analysed data | No dedicated class yet. Record outputs as `MIMDataFile` entries produced by a `MIMProcess` | foundation |

## High-content screening (`hcs/`)

The `hcs` sub-profile models MIHCSME screens. Its index module, [`hcs/hcs.yaml`](hcs/hcs.yaml), is the one the MIM root schema imports; it brings in the bioimaging modules above.

| Module | Classes | Extends | What it records |
|---|---|---|---|
| [`hcs.yaml`](hcs/hcs.yaml) | `MIMHCSPackage` | `MIMPackage` | Root object of an HCS package; adds five registries: `imaging_instruments`, `image_data_files`, `screening_libraries`, `screening_reagents`, `screen_treatments` |
| [`screen.yaml`](hcs/screen.yaml) | `MIMScreen` | `MIMAssay` | Screen stage, declared numbers of replicates and plates, library, plates |
| | `MIMScreeningLibrary` | | Library type, experimental conditions, quality control, library file |
| [`plate.yaml`](hcs/plate.yaml) | `MIMPlate` | | Plate type and format, bottom material and thickness, maximum well volume, wells |
| [`well.yaml`](hcs/well.yaml) | `MIMWell` | | Address and coordinates, role (sample or control), quality control status, field layout, sample, treatments, image acquisition, image files |
| [`reagent.yaml`](hcs/reagent.yaml) | `MIMScreeningReagent` | `MIMReagentComponent` | Compound, siRNA, shRNA or gRNA; manufacturer; siRNA duplexes, each with its catalog number and sequences; target gene; annotation builds |
| | `MIMSiRNADuplex` | | One duplex of an siRNA reagent: catalog number, sense and antisense sequence |
| | `MIMScreenTreatment` | `MIMTreatment` | Reagent, dose, duration, solvent or vehicle |

`well.yaml` also defines two mixins: `MIMReplicateMixin` (replicate identifier, used by plates and wells) and `MIMSitesPerWellMixin` (fields imaged per well, used by screens and wells).

An HCS package nests the experiment and keeps shared things in registries, referenced by `id`:

```text
MIMHCSPackage
├── project: MIMProject
│   └── investigations → studies → assays: MIMScreen
│       ├── library                  → screening_libraries
│       ├── processes: MIMImageAcquisition (instrument → imaging_instruments)
│       └── plates: MIMPlate
│           └── wells: MIMWell
│               ├── treatments: MIMScreenTreatment, written in the well (reagent → screening_reagents)
│               ├── sample_reference → samples
│               ├── image_acquisition → a MIMImageAcquisition in the screen's processes
│               └── image_files      → image_data_files (images) or data_files (other files)
├── foundation registries: agents, institutions, protocols, samples, data_files, ontology_sources, …
└── HCS registries: imaging_instruments, image_data_files, screening_libraries, screening_reagents
```

## Using the profile

- **Publication URIs.** Each module's id is `https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/<module>`. The HCS index is `https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs`. Classes and attributes use the term namespace `mim: https://w3id.org/mim/v0/`.
- **Validating an HCS package.** From the repository root, with LinkML installed:

  ```bash
  linkml-validate -s schemas/mim.yaml -C MIMHCSPackage my_package.yaml
  ```

- **Adding another imaging technique.** Add a sub-profile folder next to `hcs/`. Import `../bioimaging` and the foundation modules you need, and extend foundation classes instead of copying their attributes.

The modules have status `draft`. Comments and contributions are welcome through issues and pull requests.
