from __future__ import annotations

import re
import sys
from datetime import (
    date,
    datetime,
    time
)
from decimal import Decimal
from enum import Enum
from typing import (
    Any,
    ClassVar,
    Literal,
    Optional,
    Union
)

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    RootModel,
    SerializationInfo,
    SerializerFunctionWrapHandler,
    field_validator,
    model_serializer
)


metamodel_version = "1.12.0"
version = "0.1.0"


class ConfiguredBaseModel(BaseModel):
    model_config = ConfigDict(
        serialize_by_alias = True,
        validate_by_name = True,
        validate_assignment = True,
        validate_default = True,
        extra = "allow",
        arbitrary_types_allowed = True,
        use_enum_values = True,
        strict = False,
    )





class LinkMLMeta(RootModel):
    root: dict[str, Any] = {}
    model_config = ConfigDict(frozen=True)

    def __getattr__(self, key:str):
        return getattr(self.root, key)

    def __getitem__(self, key:str):
        return self.root[key]

    def __setitem__(self, key:str, value):
        self.root[key] = value

    def __contains__(self, key:str) -> bool:
        return key in self.root


linkml_meta = LinkMLMeta({'default_prefix': 'mim',
     'default_range': 'string',
     'description': 'Unified LinkML schema combining MIM foundation, domain '
                    'specific profiles.',
     'id': 'https://w3id.org/mim/schemas/0.1.0/mim',
     'imports': ['linkml:types',
                 'foundation/package',
                 'profiles/bioimaging/hcs/hcs'],
     'license': 'https://creativecommons.org/licenses/by/4.0/',
     'name': 'mim',
     'prefixes': {'jerm': {'prefix_prefix': 'jerm',
                           'prefix_reference': 'http://jermontology.org/ontology/JERMOntology#'},
                  'linkml': {'prefix_prefix': 'linkml',
                             'prefix_reference': 'https://w3id.org/linkml/'},
                  'mim': {'prefix_prefix': 'mim',
                          'prefix_reference': 'https://w3id.org/mim/v0/'},
                  'orcid': {'prefix_prefix': 'orcid',
                            'prefix_reference': 'https://orcid.org/'},
                  'prov': {'prefix_prefix': 'prov',
                           'prefix_reference': 'http://www.w3.org/ns/prov#'}},
     'source_file': 'schemas/mim.yaml',
     'title': 'Multiomics & bioImaging Metadata (MIM) Schema'} )

class MIMWellQCStatus(str, Enum):
    """
    Standardized well-level quality control status.
    """
    pass_ = "pass"
    """
    Well passed quality control checks.
    """
    fail = "fail"
    """
    Well failed quality control checks and should be excluded or flagged.
    """
    warning = "warning"
    """
    Well exhibited minor quality anomalies requiring review.
    """
    unassessed = "unassessed"
    """
    Well has not undergone quality control evaluation.
    """



class MIMProvenanceMixin(ConfiguredBaseModel):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:ProvenanceMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/common',
         'mixin': True})

    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })


class MIMIdentifiedMixin(ConfiguredBaseModel):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:IdentifiedMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/common',
         'mixin': True})

    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })


class MIMSeekIDMixin(ConfiguredBaseModel):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:SeekIDMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/common',
         'mixin': True})

    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })


class MIMInternalIdMixin(ConfiguredBaseModel):
    """
    Adds the identifier that the lab uses for the record, for example in an electronic lab notebook.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:InternalIdMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/common',
         'mixin': True})

    internal_id: Optional[str] = Field(default=None, description="""Internal experimental or ELN identifier of the record, kept as written (for example the MIHCSME Investigation, Study or Assay internal ID).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMInternalIdMixin'], 'slot_uri': 'jerm:labInternalID'} })


class MIMNamedMixin(ConfiguredBaseModel):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:NamedMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/common',
         'mixin': True})

    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })


class MIMDescribedMixin(ConfiguredBaseModel):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:DescribedMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/common',
         'mixin': True})

    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })


class MIMCommentedMixin(ConfiguredBaseModel):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:CommentedMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/common',
         'mixin': True})

    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })


class MIMVersionedMixin(ConfiguredBaseModel):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:VersionedMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/common',
         'mixin': True})

    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })


class MIMCatalogItemMixin(ConfiguredBaseModel):
    """
    Adds the vendor catalog and lot numbers of a commercial product.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:CatalogItemMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/common',
         'mixin': True})

    catalog_number: Optional[str] = Field(default=None, description="""Vendor catalog, product, or part number (e.g., 781081).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCatalogItemMixin'], 'slot_uri': 'mim:hasCatalogNumber'} })
    lot_number: Optional[str] = Field(default=None, description="""Manufacturing batch or lot number.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCatalogItemMixin'], 'slot_uri': 'mim:hasLotNumber'} })


class MIMManufacturerMixin(ConfiguredBaseModel):
    """
    Adds the commercial manufacturer or vendor of a product.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:ManufacturerMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/common',
         'mixin': True})

    manufacturer: Optional[str] = Field(default=None, description="""Commercial manufacturer or vendor (e.g., Greiner Bio-One for a microplate, Ambion for a screening library).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMManufacturerMixin'],
         'narrow_mappings': ['jerm:manufacturer'],
         'slot_uri': 'mim:hasManufacturer'} })


class MIMProfileSpecificMetadata(MIMCommentedMixin, MIMIdentifiedMixin):
    """
    Open profile-scoped metadata block. conforms_to names the published schema, with its version, that the package and the profile-owned fields of this block follow. Profile-owned fields are permitted through extra_slots and should follow that profile's schema.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:ProfileSpecificMetadata',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/profile_specific_metadata',
         'mixins': ['MIMIdentifiedMixin', 'MIMCommentedMixin']})

    conforms_to: str = Field(default=..., description="""Publication URI of the schema or profile that the data follow, which includes its version (for example https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProfileSpecificMetadata'], 'slot_uri': 'mim:conformsTo'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })


class MIMAgent(MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin):
    """
    Agent participating in MIM metadata, such as a person, institution, department, group, or software agent. Abstract; agent_type names the concrete subclass of each agent record.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'abstract': True,
         'class_uri': 'prov:Agent',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/agent',
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin']})

    agent_type: Literal["MIMAgent"] = Field(default="MIMAgent", description="""Type designator naming the concrete agent class of this record (MIMPerson, MIMInstitution, MIMDepartment, MIMGroup, or MIMSoftwareAgent).""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAgent'],
         'slot_uri': 'mim:hasAgentType'} })
    email: Optional[str] = Field(default=None, description="""Contact email address of the agent.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMAgent'], 'slot_uri': 'mim:hasEmail'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })

    @field_validator('email')
    def pattern_email(cls, v):
        pattern=re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.search(element):
                    err_msg = f"Invalid email format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.search(v):
            err_msg = f"Invalid email format: {v}"
            raise ValueError(err_msg)
        return v


class MIMSoftwareAgent(MIMAgent):
    """
    Software acting as an agent, for example an analysis pipeline credited with a measurement.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'prov:SoftwareAgent',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/agent',
         'slot_usage': {'agent_type': {'equals_string': 'MIMSoftwareAgent',
                                       'name': 'agent_type'}}})

    agent_type: Literal["MIMSoftwareAgent"] = Field(default="MIMSoftwareAgent", description="""Type designator naming the concrete agent class of this record (MIMPerson, MIMInstitution, MIMDepartment, MIMGroup, or MIMSoftwareAgent).""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAgent'],
         'equals_string': 'MIMSoftwareAgent',
         'slot_uri': 'mim:hasAgentType'} })
    email: Optional[str] = Field(default=None, description="""Contact email address of the agent.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMAgent'], 'slot_uri': 'mim:hasEmail'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })

    @field_validator('email')
    def pattern_email(cls, v):
        pattern=re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.search(element):
                    err_msg = f"Invalid email format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.search(v):
            err_msg = f"Invalid email format: {v}"
            raise ValueError(err_msg)
        return v


class MIMContributorsMixin(ConfiguredBaseModel):
    """
    Adds the agents who contributed to a record.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:ContributorsMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/agent',
         'mixin': True})

    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })


class MIMContribution(ConfiguredBaseModel):
    """
    One agent's part in a record, with the roles the agent had in it. A person can have different roles in different records (for example the investigation role in one study and the software role in another), so the roles belong to the contribution, not to the agent's record.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:Contribution',
         'close_mappings': ['prov:Attribution'],
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/agent'})

    agent: str = Field(default=..., description="""The agent who contributed, declared in the package's agents or institutions registry.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMContribution'], 'slot_uri': 'prov:agent'} })
    roles: Optional[list[MIMOntologyTerm]] = Field(default=None, description="""Ontology terms naming the roles the agent had in this record (for example CRediT or CRO terms). Optional, because a contribution is often recorded without its roles.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMContribution'], 'slot_uri': 'prov:hadRole'} })


class MIMInstitution(MIMAgent, MIMSeekIDMixin):
    """
    An institution, such as a university, research institute, hospital, company, or funder. It is an agent (a prov:Organization is a prov:Agent), so it can be credited as a contributor or member like a person. Persons name it in affiliations, departments and groups in part_of, and funding records as funder. A package declares it in its institutions registry.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'PROV-O'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'mim_extended_with_mapping'}},
         'class_uri': 'prov:Organization',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/institution',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMSeekIDMixin'],
         'slot_usage': {'agent_type': {'equals_string': 'MIMInstitution',
                                       'name': 'agent_type'}}})

    ror: Optional[str] = Field(default=None, description="""Research Organization Registry (ROR) identifier for the institution.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMInstitution'], 'slot_uri': 'mim:hasRor'} })
    address: Optional[str] = Field(default=None, description="""Physical or postal address of the institution.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMInstitution'], 'slot_uri': 'mim:hasAddress'} })
    web_page: Optional[str] = Field(default=None, description="""Official homepage URL of the institution.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMInstitution'], 'slot_uri': 'mim:hasWebPage'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    agent_type: Literal["MIMInstitution"] = Field(default="MIMInstitution", description="""Type designator naming the concrete agent class of this record (MIMPerson, MIMInstitution, MIMDepartment, MIMGroup, or MIMSoftwareAgent).""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAgent'],
         'equals_string': 'MIMInstitution',
         'slot_uri': 'mim:hasAgentType'} })
    email: Optional[str] = Field(default=None, description="""Contact email address of the agent.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMAgent'], 'slot_uri': 'mim:hasEmail'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })

    @field_validator('email')
    def pattern_email(cls, v):
        pattern=re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.search(element):
                    err_msg = f"Invalid email format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.search(v):
            err_msg = f"Invalid email format: {v}"
            raise ValueError(err_msg)
        return v


class MIMPartOfMixin(ConfiguredBaseModel):
    """
    Adds the institutions that a department or group is part of.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:PartOfMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/institution',
         'mixin': True})

    part_of: Optional[list[str]] = Field(default=None, description="""Institutions this department or group is part of, for example the university of a department or of a research group.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPartOfMixin'], 'slot_uri': 'mim:partOf'} })


class MIMDepartment(MIMPartOfMixin, MIMAgent):
    """
    A department or other organizational unit acting as an agent.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'broad_mappings': ['prov:Organization'],
         'class_uri': 'mim:Department',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/institution',
         'mixins': ['MIMPartOfMixin'],
         'slot_usage': {'agent_type': {'equals_string': 'MIMDepartment',
                                       'name': 'agent_type'}}})

    part_of: Optional[list[str]] = Field(default=None, description="""Institutions this department or group is part of, for example the university of a department or of a research group.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPartOfMixin'], 'slot_uri': 'mim:partOf'} })
    agent_type: Literal["MIMDepartment"] = Field(default="MIMDepartment", description="""Type designator naming the concrete agent class of this record (MIMPerson, MIMInstitution, MIMDepartment, MIMGroup, or MIMSoftwareAgent).""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAgent'],
         'equals_string': 'MIMDepartment',
         'slot_uri': 'mim:hasAgentType'} })
    email: Optional[str] = Field(default=None, description="""Contact email address of the agent.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMAgent'], 'slot_uri': 'mim:hasEmail'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })

    @field_validator('email')
    def pattern_email(cls, v):
        pattern=re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.search(element):
                    err_msg = f"Invalid email format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.search(v):
            err_msg = f"Invalid email format: {v}"
            raise ValueError(err_msg)
        return v


class MIMGroup(MIMPartOfMixin, MIMAgent):
    """
    A group of people acting as an agent, for example a research group or a consortium.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'broad_mappings': ['prov:Organization'],
         'class_uri': 'mim:Group',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/institution',
         'mixins': ['MIMPartOfMixin'],
         'slot_usage': {'agent_type': {'equals_string': 'MIMGroup',
                                       'name': 'agent_type'}}})

    part_of: Optional[list[str]] = Field(default=None, description="""Institutions this department or group is part of, for example the university of a department or of a research group.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPartOfMixin'], 'slot_uri': 'mim:partOf'} })
    agent_type: Literal["MIMGroup"] = Field(default="MIMGroup", description="""Type designator naming the concrete agent class of this record (MIMPerson, MIMInstitution, MIMDepartment, MIMGroup, or MIMSoftwareAgent).""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAgent'],
         'equals_string': 'MIMGroup',
         'slot_uri': 'mim:hasAgentType'} })
    email: Optional[str] = Field(default=None, description="""Contact email address of the agent.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMAgent'], 'slot_uri': 'mim:hasEmail'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })

    @field_validator('email')
    def pattern_email(cls, v):
        pattern=re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.search(element):
                    err_msg = f"Invalid email format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.search(v):
            err_msg = f"Invalid email format: {v}"
            raise ValueError(err_msg)
        return v


class MIMPerson(MIMAgent, MIMSeekIDMixin):
    """
    A person acting as an agent, for example a contributor, author, applicant, or contact person.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'broad_mappings': ['prov:Person'],
         'class_uri': 'jerm:Person',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/person',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMSeekIDMixin'],
         'slot_usage': {'agent_type': {'equals_string': 'MIMPerson',
                                       'name': 'agent_type'}}})

    first_name: Optional[str] = Field(default=None, description="""Given name of the person.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPerson'], 'slot_uri': 'mim:hasFirstName'} })
    middle_name: Optional[str] = Field(default=None, description="""Middle name or initials of the person.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPerson'], 'slot_uri': 'mim:hasMiddleName'} })
    last_name: Optional[str] = Field(default=None, description="""Family name of the person.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPerson'], 'slot_uri': 'mim:hasLastName'} })
    orcid: Optional[str] = Field(default=None, description="""ORCID identifier (URI or CURIE) of the person.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPerson'], 'slot_uri': 'mim:hasOrcid'} })
    affiliations: Optional[list[str]] = Field(default=None, description="""Institutions with which the person is affiliated.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPerson'], 'slot_uri': 'mim:hasAffiliations'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    agent_type: Literal["MIMPerson"] = Field(default="MIMPerson", description="""Type designator naming the concrete agent class of this record (MIMPerson, MIMInstitution, MIMDepartment, MIMGroup, or MIMSoftwareAgent).""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAgent'],
         'equals_string': 'MIMPerson',
         'slot_uri': 'mim:hasAgentType'} })
    email: Optional[str] = Field(default=None, description="""Contact email address of the agent.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMAgent'], 'slot_uri': 'mim:hasEmail'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })

    @field_validator('email')
    def pattern_email(cls, v):
        pattern=re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.search(element):
                    err_msg = f"Invalid email format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.search(v):
            err_msg = f"Invalid email format: {v}"
            raise ValueError(err_msg)
        return v


class MIMFileMixin(ConfiguredBaseModel):
    """
    Adds the data file that holds the content of a research asset.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:FileMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/data_file',
         'mixin': True})

    file: Optional[str] = Field(default=None, description="""Data file that holds this record's content (the document, presentation, standard operating procedure, or workflow definition). The file format is recorded on the referenced MIMDataFile.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFileMixin'], 'slot_uri': 'mim:hasFile'} })


class MIMFormatMixin(ConfiguredBaseModel):
    """
    Adds the file format of a digital research asset (a data file or a model). Each class that uses it records the JERM range of its format in slot_usage (jerm_range).
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:FormatMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/file_format',
         'mixin': True})

    format: Optional[MIMFileFormat] = Field(default=None, description="""File format of the data file or model.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFormatMixin'],
         'recommended': True,
         'slot_uri': 'jerm:hasFormat'} })


class MIMFileFormat(MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'},
                         'identical_repeats_allowed': {'tag': 'identical_repeats_allowed',
                                                       'value': True}},
         'class_uri': 'jerm:Format',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/file_format',
         'instantiates': ['mim:AlignmentMetadata', 'mim:IdenticalRepeatsMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin']})

    media_type: Optional[str] = Field(default=None, description="""IANA media type (MIME type) for the file format (e.g., text/csv).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFileFormat'], 'slot_uri': 'mim:hasMediaType'} })
    file_extension: Optional[list[str]] = Field(default=None, description="""Common filename extensions associated with this format (e.g., csv, tiff).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFileFormat'], 'slot_uri': 'mim:hasFileExtension'} })
    format_term: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term (e.g., EDAM) identifying the file format.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFileFormat'], 'slot_uri': 'mim:hasFormatTerm'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })


class MIMFactor(MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin, MIMProvenanceMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'broad_mappings': ['jerm:Experimental_factors'],
         'class_uri': 'mim:Factor',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/factor',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMProvenanceMixin'],
         'related_mappings': ['jerm:Factors_studied']})

    factor_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term classifying the experimental factor.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFactor'], 'slot_uri': 'mim:hasFactorType'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })


class MIMValue(ConfiguredBaseModel):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'abstract': True,
         'class_uri': 'mim:Value',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/value'})

    value_type: Literal["MIMValue"] = Field(default="MIMValue", description="""Concrete polymorphic value class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMValue'],
         'slot_uri': 'mim:hasValueType'} })


class MIMAssignedValueMixin(ConfiguredBaseModel):
    """
    Adds the typed value assigned to a parameter or a sample characteristic.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:AssignedValueMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/value',
         'mixin': True})

    assigned_value: Union[MIMQuantityValue,MIMCategoricalValue,MIMDateValue,MIMTextValue] = Field(default=..., description="""Typed value assigned to the parameter during process execution, or to the sample characteristic.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMAssignedValueMixin'], 'slot_uri': 'mim:hasAssignedValue'} })


class MIMOntologyTerm(ConfiguredBaseModel):
    """
    Reference to a concept defined by an ontology or controlled vocabulary. The ontology concept is stored in the required curie attribute.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:OntologyTerm',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/ontology_term'})

    curie: str = Field(default=..., description="""Ontology concept URI or CURIE (for example, EFO:0007550).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMOntologyTerm'], 'slot_uri': 'mim:hasCurie'} })
    label: str = Field(default=..., description="""Human-readable label of the ontology concept.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMOntologyTerm'], 'slot_uri': 'mim:hasLabel'} })
    source: Optional[str] = Field(default=None, description="""Ontology or controlled vocabulary that defines the concept.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMOntologyTerm'], 'slot_uri': 'mim:hasSource'} })


class MIMUnitMixin(ConfiguredBaseModel):
    """
    Adds an ontology unit term.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:UnitMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/ontology_term',
         'mixin': True})

    unit: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology unit term (e.g., from UO). On a quantity value it is the unit of the numeric value; on a sample characteristic definition it is the default unit for numeric values of the characteristic.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:units'],
         'domain_of': ['MIMUnitMixin'],
         'slot_uri': 'mim:hasUnit'} })


class MIMSampleCharacteristicDefinition(MIMUnitMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:SampleCharacteristicDefinition',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/sample_characteristic_definition',
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMUnitMixin'],
         'related_mappings': ['jerm:Characteristics_for_sample']})

    characteristic_term: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term defining the sample characteristic property.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSampleCharacteristicDefinition'],
         'slot_uri': 'mim:hasCharacteristicTerm'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    unit: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology unit term (e.g., from UO). On a quantity value it is the unit of the numeric value; on a sample characteristic definition it is the default unit for numeric values of the characteristic.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:units'],
         'domain_of': ['MIMUnitMixin'],
         'slot_uri': 'mim:hasUnit'} })


class MIMQuantityValue(MIMUnitMixin, MIMValue):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:QuantityValue',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/quantity_value',
         'mixins': ['MIMUnitMixin'],
         'slot_usage': {'unit': {'description': 'Ontology unit term (e.g., from UO) of '
                                                'the numeric value. Recommended, since '
                                                'a quantity without its unit cannot be '
                                                'compared.',
                                 'name': 'unit',
                                 'recommended': True},
                        'value_type': {'equals_string': 'MIMQuantityValue',
                                       'name': 'value_type'}}})

    numeric_value: float = Field(default=..., description="""Numeric magnitude of the quantity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMQuantityValue'], 'slot_uri': 'mim:hasNumericValue'} })
    unit: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology unit term (e.g., from UO) of the numeric value. Recommended, since a quantity without its unit cannot be compared.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:units'],
         'domain_of': ['MIMUnitMixin'],
         'recommended': True,
         'slot_uri': 'mim:hasUnit'} })
    value_type: Literal["MIMQuantityValue"] = Field(default="MIMQuantityValue", description="""Concrete polymorphic value class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMValue'],
         'equals_string': 'MIMQuantityValue',
         'slot_uri': 'mim:hasValueType'} })


class MIMCategoricalValue(MIMValue):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:CategoricalValue',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/categorical_value',
         'slot_usage': {'value_type': {'equals_string': 'MIMCategoricalValue',
                                       'name': 'value_type'}}})

    term_value: MIMOntologyTerm = Field(default=..., description="""Ontology term representing the categorical value.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCategoricalValue'], 'slot_uri': 'mim:hasTermValue'} })
    value_type: Literal["MIMCategoricalValue"] = Field(default="MIMCategoricalValue", description="""Concrete polymorphic value class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMValue'],
         'equals_string': 'MIMCategoricalValue',
         'slot_uri': 'mim:hasValueType'} })


class MIMDateValue(MIMValue):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:DateValue',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/date_value',
         'slot_usage': {'value_type': {'equals_string': 'MIMDateValue',
                                       'name': 'value_type'}}})

    date_value: date = Field(default=..., description="""ISO-8601 calendar date value.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDateValue'], 'slot_uri': 'mim:hasDateValue'} })
    value_type: Literal["MIMDateValue"] = Field(default="MIMDateValue", description="""Concrete polymorphic value class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMValue'],
         'equals_string': 'MIMDateValue',
         'slot_uri': 'mim:hasValueType'} })


class MIMTextValue(MIMValue):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:TextValue',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/text_value',
         'slot_usage': {'value_type': {'equals_string': 'MIMTextValue',
                                       'name': 'value_type'}}})

    text_value: str = Field(default=..., description="""Plain-text string value.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMTextValue'], 'slot_uri': 'mim:hasTextValue'} })
    value_type: Literal["MIMTextValue"] = Field(default="MIMTextValue", description="""Concrete polymorphic value class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMValue'],
         'equals_string': 'MIMTextValue',
         'slot_uri': 'mim:hasValueType'} })


class MIMOntologySource(MIMVersionedMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin):
    """
    Identifiable ontology or controlled-vocabulary release.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:OntologySource',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/ontology_source',
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMVersionedMixin']})

    release_date: Optional[date] = Field(default=None, description="""Release date of the ontology or controlled vocabulary.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMOntologySource'], 'slot_uri': 'mim:hasReleaseDate'} })
    homepage: Optional[str] = Field(default=None, description="""Homepage of the ontology or controlled vocabulary.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMOntologySource'], 'slot_uri': 'mim:hasHomepage'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })


class MIMPublicationsMixin(ConfiguredBaseModel):
    """
    Adds the publications associated with a record.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:PublicationsMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/publication',
         'mixin': True})

    publications: Optional[list[str]] = Field(default=None, description="""Publications associated with this investigation or study.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMPublicationsMixin'],
         'slot_uri': 'mim:hasPublications'} })


class MIMFunding(MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin, MIMProvenanceMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:Funding',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/funding',
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMProvenanceMixin']})

    funder: Optional[str] = Field(default=None, description="""Funding institution or organization providing the grant or award.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFunding'], 'slot_uri': 'mim:hasFunder'} })
    award_number: Optional[str] = Field(default=None, description="""Grant or award identifier assigned by the funder.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFunding'], 'slot_uri': 'mim:hasAwardNumber'} })
    award_url: Optional[str] = Field(default=None, description="""Resolvable web URL for the grant or award record.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFunding'], 'slot_uri': 'mim:hasAwardUrl'} })
    applicants: Optional[list[str]] = Field(default=None, description="""Agents named as applicants or principal investigators on the award.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFunding'], 'slot_uri': 'mim:hasApplicants'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })


class MIMFundingMixin(ConfiguredBaseModel):
    """
    Adds the funding awards that support a record.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:FundingMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/funding',
         'mixin': True})

    funding: Optional[list[str]] = Field(default=None, description="""Funding awards supporting this project, investigation, or study.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMFundingMixin'], 'slot_uri': 'mim:hasFunding'} })


class MIMProject(MIMFundingMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMSeekIDMixin, MIMIdentifiedMixin, MIMProvenanceMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Project',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/project',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMProvenanceMixin',
                    'MIMSeekIDMixin',
                    'MIMFundingMixin']})

    institutions: Optional[list[str]] = Field(default=None, description="""Institutions participating in this project.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMProject'], 'slot_uri': 'mim:hasInstitutions'} })
    members: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who are members of this project, each with the roles the agent has in it.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:isAssociatedWith'],
         'domain_of': ['MIMProject'],
         'slot_uri': 'mim:hasMembers'} })
    investigations: Optional[list[MIMInvestigation]] = Field(default=None, description="""Embedded investigations belonging to this project.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProject'], 'slot_uri': 'jerm:hasItem'} })
    web_link: Optional[str] = Field(default=None, description="""Web link for the project.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProject'], 'slot_uri': 'jerm:webLink'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    funding: Optional[list[str]] = Field(default=None, description="""Funding awards supporting this project, investigation, or study.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMFundingMixin'], 'slot_uri': 'mim:hasFunding'} })


class MIMLicense(MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:License',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/license',
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin']})

    url: Optional[str] = Field(default=None, description="""Canonical URL for the license text or specification.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMLicense'], 'slot_uri': 'mim:hasUrl'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })


class MIMLicenseMixin(ConfiguredBaseModel):
    """
    Adds the license that governs reuse of a record.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:LicenseMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/license',
         'mixin': True})

    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMPackage(MIMLicenseMixin, MIMContributorsMixin, MIMVersionedMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin, MIMProvenanceMixin):
    """
    Root object for one serialized MIM metadata package. The project hierarchy is embedded; reusable entities are declared once in registries and referenced by identifier elsewhere.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:Package',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/package',
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMVersionedMixin',
                    'MIMCommentedMixin',
                    'MIMProvenanceMixin',
                    'MIMLicenseMixin',
                    'MIMContributorsMixin'],
         'slot_usage': {'id': {'description': 'Identifier of the package. The software '
                                              'that writes the package (for example '
                                              'the MIM Portal or the HCS workbook '
                                              'reader) fills it in, as a '
                                              'urn:uuid:<uuid> or as a URI in the '
                                              'namespace where the software is '
                                              'deployed; researchers do not enter it. '
                                              'The schema and profile that the package '
                                              'follows are named in its '
                                              'profile_specific_metadata, not in this '
                                              'identifier.',
                               'name': 'id'}},
         'tree_root': True})

    project: MIMProject = Field(default=..., description="""Embedded top-level project hierarchy (investigations, studies, assays, processes).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasProject'} })
    profile_specific_metadata: Optional[list[MIMProfileSpecificMetadata]] = Field(default=None, description="""Profile-scoped metadata records describing conformance and profile versions.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasProfileSpecificMetadata'} })
    agents: Optional[list[Union[MIMSoftwareAgent,MIMInstitution,MIMDepartment,MIMGroup,MIMPerson]]] = Field(default=None, description="""Registry of reusable agent records (persons, departments, groups, software) referenced by ID. Institutions are agents too, but are declared in institutions.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasAgents'} })
    institutions: Optional[list[MIMInstitution]] = Field(default=None, description="""Registry of reusable institution records referenced by ID, for example from affiliations, funders, projects, or contributors.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMProject'], 'slot_uri': 'mim:hasInstitutions'} })
    protocols: Optional[list[Union[MIMProtocol,MIMSOP]]] = Field(default=None, description="""Registry of reusable protocol and SOP records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasProtocols'} })
    samples: Optional[list[MIMSample]] = Field(default=None, description="""Registry of reusable biological or experimental sample records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMAssay'], 'slot_uri': 'mim:hasSamples'} })
    sample_characteristic_definitions: Optional[list[MIMSampleCharacteristicDefinition]] = Field(default=None, description="""Registry of reusable sample characteristic definitions referenced by ID from samples[].characteristics[].definition.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'],
         'slot_uri': 'mim:hasSampleCharacteristicDefinitions'} })
    organisms: Optional[list[MIMOrganism]] = Field(default=None, description="""Registry of reusable organism and strain records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasOrganisms'} })
    factors: Optional[list[MIMFactor]] = Field(default=None, description="""Registry of reusable experimental factor records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMStudyDesign'], 'slot_uri': 'mim:hasFactors'} })
    publications: Optional[list[MIMPublication]] = Field(default=None, description="""Registry of reusable publication records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMPublicationsMixin'],
         'slot_uri': 'mim:hasPublications'} })
    funding: Optional[list[MIMFunding]] = Field(default=None, description="""Registry of reusable funding award records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMFundingMixin'], 'slot_uri': 'mim:hasFunding'} })
    licenses: Optional[list[MIMLicense]] = Field(default=None, description="""Registry of reusable license records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasLicenses'} })
    data_files: Optional[list[Union[MIMDataFile,MIMImageData]]] = Field(default=None, description="""Registry of reusable digital data file records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasDataFiles'} })
    ontology_sources: Optional[list[MIMOntologySource]] = Field(default=None, description="""Registry of ontology and controlled-vocabulary release metadata referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasOntologySources'} })
    documents: Optional[list[MIMDocument]] = Field(default=None, description="""Registry of reusable document asset records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasDocuments'} })
    models: Optional[list[MIMModel]] = Field(default=None, description="""Registry of reusable computational or mathematical model records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasModels'} })
    presentations: Optional[list[MIMPresentation]] = Field(default=None, description="""Registry of reusable presentation asset records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasPresentations'} })
    workflows: Optional[list[MIMWorkflow]] = Field(default=None, description="""Registry of reusable computational workflow records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasWorkflows'} })
    id: str = Field(default=..., description="""Identifier of the package. The software that writes the package (for example the MIM Portal or the HCS workbook reader) fills it in, as a urn:uuid:<uuid> or as a URI in the namespace where the software is deployed; researchers do not enter it. The schema and profile that the package follows are named in its profile_specific_metadata, not in this identifier.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })


class MIMOrganism(MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMSeekIDMixin, MIMIdentifiedMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Organism',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/organism',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMSeekIDMixin']})

    taxon: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology-backed taxonomic concept for the organism.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:NCBI_ID'],
         'domain_of': ['MIMOrganism'],
         'slot_uri': 'mim:hasTaxon'} })
    common_name: Optional[str] = Field(default=None, description="""Common (vernacular) name of the organism, for example Human. The title holds the taxon's scientific name.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['dwc:vernacularName'],
         'domain_of': ['MIMOrganism'],
         'slot_uri': 'mim:hasCommonName'} })
    strains: Optional[list[MIMStrain]] = Field(default=None, description="""Strains of the organism.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMOrganism'], 'slot_uri': 'mim:hasStrains'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })


class MIMStrain(MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMSeekIDMixin, MIMIdentifiedMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Strain',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/strain',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMSeekIDMixin']})

    phenotype: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology-backed phenotype associated with the strain.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMStrain'], 'slot_uri': 'mim:hasPhenotype'} })
    genotype: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology-backed genotype associated with the strain.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMStrain'], 'slot_uri': 'mim:hasGenotype'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })


class MIMImagingChannel(MIMCommentedMixin, MIMNamedMixin, MIMIdentifiedMixin):
    """
    Single optical/fluorescent or transmitted-light channel describing visualization method, target entity, and label.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'REMBI / MIHCSME'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned'}},
         'class_uri': 'mim:ImagingChannel',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/imaging_channel',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin', 'MIMNamedMixin', 'MIMCommentedMixin'],
         'slot_usage': {'title': {'description': 'Short label of the channel, as image '
                                                 'viewers and analysis pipelines show '
                                                 'it (e.g., Nuclei, CHOP-GFP, PI, '
                                                 'AnV).',
                                  'name': 'title'}}})

    channel_index: int = Field(default=..., description="""Sequential 1-based channel order identifier in the image stack.""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingChannel'], 'slot_uri': 'mim:hasChannelIndex'} })
    is_transmission_channel: Optional[bool] = Field(default=None, description="""Flag indicating whether this channel captures transmitted/bright-field light rather than fluorescence.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingChannel'], 'slot_uri': 'mim:isTransmissionChannel'} })
    visualization_method: Optional[MIMOntologyTerm] = Field(default=None, description="""FBbi ontology term describing the visualization or staining method (e.g., Hoechst 33342, EGFP, mCherryFP, propidium iodide).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingChannel'], 'slot_uri': 'mim:hasVisualizationMethod'} })
    visualized_entity: Optional[str] = Field(default=None, description="""Biological structure, macromolecule, or gene/protein visualized in this channel (e.g., DNA, DDIT3, LMNA, TNFAIP3).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingChannel'], 'slot_uri': 'mim:hasVisualizedEntity'} })
    visualized_entity_reference: Optional[MIMOntologyTerm] = Field(default=None, description="""Optional ontology or database term for the visualized biological entity, as a CURIE with its label (e.g., an HGNC, Ensembl, UniProt or GO identifier). visualized_entity keeps the text as written.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingChannel'],
         'slot_uri': 'mim:hasVisualizedEntityReference'} })
    excitation_wavelength: Optional[MIMQuantityValue] = Field(default=None, description="""Excitation wavelength setting with unit (e.g., 488 nm).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingChannel'], 'slot_uri': 'mim:hasExcitationWavelength'} })
    emission_wavelength: Optional[MIMQuantityValue] = Field(default=None, description="""Emission wavelength or filter center with unit (e.g., 525 nm).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingChannel'], 'slot_uri': 'mim:hasEmissionWavelength'} })
    exposure_time: Optional[MIMQuantityValue] = Field(default=None, description="""Detector exposure duration for this channel with unit (e.g., 100 ms).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingChannel'], 'slot_uri': 'mim:hasExposureTime'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Short label of the channel, as image viewers and analysis pipelines show it (e.g., Nuclei, CHOP-GFP, PI, AnV).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })


class MIMAssayReferenceMixin(ConfiguredBaseModel):
    """
    Adds the back-reference to the assay that a record is part of.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:AssayReferenceMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/assay',
         'mixin': True})

    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })


class MIMReplicateMixin(ConfiguredBaseModel):
    """
    Adds the replicate identifier of a plate or well.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:ReplicateMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs/well',
         'mixin': True})

    replicate_id: Optional[str] = Field(default=None, description="""Biological or technical replicate identifier (e.g., Rep1, 1), for plates that correspond to replicate runs and for wells of a replicated condition.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMReplicateMixin'], 'slot_uri': 'mim:hasReplicateId'} })


class MIMSitesPerWellMixin(ConfiguredBaseModel):
    """
    Adds the number of acquisition fields imaged per well.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:SitesPerWellMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs/well',
         'mixin': True})

    sites_per_well: Optional[int] = Field(default=None, description="""Number of acquisition fields (sites) imaged per well. On a screen it is the default for all its wells; on a well it overrides the screen-level value.""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSitesPerWellMixin'], 'slot_uri': 'mim:hasSitesPerWell'} })


class MIMScreeningLibrary(MIMManufacturerMixin, MIMVersionedMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin):
    """
    Reusable screening library metadata shared by one or more screens.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'MIHCSME'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned'}},
         'class_uri': 'mim:ScreeningLibrary',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs/screen',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMVersionedMixin',
                    'MIMCommentedMixin',
                    'MIMManufacturerMixin']})

    library_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Perturbation library modality or type (e.g., siRNA library, compound library).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningLibrary'], 'slot_uri': 'mim:hasLibraryType'} })
    experimental_conditions: Optional[str] = Field(default=None, description="""Special growth or environmental conditions applied to cells with this library.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningLibrary'],
         'slot_uri': 'mim:hasExperimentalConditions'} })
    quality_control_description: Optional[str] = Field(default=None, description="""Summary of quality control measures applied to the screening library.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningLibrary'],
         'slot_uri': 'mim:hasQualityControlDescription'} })
    library_file: Optional[str] = Field(default=None, description="""Reference to the MIMDataFile in package data_files describing the library manifest/annotation file.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningLibrary'], 'slot_uri': 'mim:hasLibraryFile'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    manufacturer: Optional[str] = Field(default=None, description="""Commercial manufacturer or vendor (e.g., Greiner Bio-One for a microplate, Ambion for a screening library).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMManufacturerMixin'],
         'narrow_mappings': ['jerm:manufacturer'],
         'slot_uri': 'mim:hasManufacturer'} })


class MIMExternalReference(MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'identical_repeats_allowed': {'tag': 'identical_repeats_allowed',
                                                       'value': True}},
         'class_uri': 'mim:ExternalReference',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/external_reference',
         'instantiates': ['mim:IdenticalRepeatsMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin'],
         'slot_usage': {'id': {'description': 'The address of the referenced record, '
                                              'for example an IDR well URL or a '
                                              'PubChem compound URL; it is the only '
                                              'place for it. References with the same '
                                              'address are the same reference, and may '
                                              'repeat with identical content.',
                               'name': 'id'}}})

    reference_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term classifying the external repository or reference type.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReference'], 'slot_uri': 'mim:hasReferenceType'} })
    id: str = Field(default=..., description="""The address of the referenced record, for example an IDR well URL or a PubChem compound URL; it is the only place for it. References with the same address are the same reference, and may repeat with identical content.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })


class MIMExternalReferencesMixin(ConfiguredBaseModel):
    """
    Adds cross-references to records in external repositories or databases.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:ExternalReferencesMixin',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/external_reference',
         'mixin': True})

    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })


class MIMProtocolComponent(MIMExternalReferencesMixin, MIMVersionedMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:ProtocolComponent',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/protocol_component',
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMVersionedMixin',
                    'MIMCommentedMixin',
                    'MIMExternalReferencesMixin']})

    component_type: Literal["MIMProtocolComponent"] = Field(default="MIMProtocolComponent", description="""Concrete polymorphic protocol component class name.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMProtocolComponent'],
         'ifabsent': 'string(MIMProtocolComponent)',
         'slot_uri': 'mim:hasComponentType'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })


class MIMHardwareComponent(MIMProtocolComponent, MIMManufacturerMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Instrument',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/hardware_component',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMManufacturerMixin'],
         'slot_usage': {'component_type': {'equals_string': 'MIMHardwareComponent',
                                           'name': 'component_type'}}})

    model_number: Optional[str] = Field(default=None, description="""Manufacturer model name or part number of the hardware component.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMHardwareComponent'], 'slot_uri': 'jerm:instrumentModel'} })
    manufacturer: Optional[str] = Field(default=None, description="""Commercial manufacturer or vendor (e.g., Greiner Bio-One for a microplate, Ambion for a screening library).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMManufacturerMixin'],
         'narrow_mappings': ['jerm:manufacturer'],
         'slot_uri': 'mim:hasManufacturer'} })
    component_type: Literal["MIMHardwareComponent"] = Field(default="MIMHardwareComponent", description="""Concrete polymorphic protocol component class name.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMProtocolComponent'],
         'equals_string': 'MIMHardwareComponent',
         'ifabsent': 'string(MIMProtocolComponent)',
         'slot_uri': 'mim:hasComponentType'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })


class MIMSoftwareComponent(MIMProtocolComponent):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Software',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/software_component',
         'instantiates': ['mim:AlignmentMetadata'],
         'slot_usage': {'component_type': {'equals_string': 'MIMSoftwareComponent',
                                           'name': 'component_type'}}})

    developer: Optional[str] = Field(default=None, description="""Agent (a person, group, institution or software agent) that develops or maintains the software component.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSoftwareComponent'], 'slot_uri': 'mim:hasDeveloper'} })
    repository_url: Optional[str] = Field(default=None, description="""Source code repository or homepage URL for the software component.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSoftwareComponent'], 'slot_uri': 'mim:hasRepositoryUrl'} })
    component_type: Literal["MIMSoftwareComponent"] = Field(default="MIMSoftwareComponent", description="""Concrete polymorphic protocol component class name.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMProtocolComponent'],
         'equals_string': 'MIMSoftwareComponent',
         'ifabsent': 'string(MIMProtocolComponent)',
         'slot_uri': 'mim:hasComponentType'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })


class MIMReagentComponent(MIMProtocolComponent, MIMManufacturerMixin, MIMCatalogItemMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:ReagentComponent',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/reagent_component',
         'mixins': ['MIMCatalogItemMixin', 'MIMManufacturerMixin'],
         'slot_usage': {'component_type': {'equals_string': 'MIMReagentComponent',
                                           'name': 'component_type'}}})

    catalog_number: Optional[str] = Field(default=None, description="""Vendor catalog, product, or part number (e.g., 781081).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCatalogItemMixin'], 'slot_uri': 'mim:hasCatalogNumber'} })
    lot_number: Optional[str] = Field(default=None, description="""Manufacturing batch or lot number.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCatalogItemMixin'], 'slot_uri': 'mim:hasLotNumber'} })
    manufacturer: Optional[str] = Field(default=None, description="""Commercial manufacturer or vendor (e.g., Greiner Bio-One for a microplate, Ambion for a screening library).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMManufacturerMixin'],
         'narrow_mappings': ['jerm:manufacturer'],
         'slot_uri': 'mim:hasManufacturer'} })
    component_type: Literal["MIMReagentComponent"] = Field(default="MIMReagentComponent", description="""Concrete polymorphic protocol component class name.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMProtocolComponent'],
         'equals_string': 'MIMReagentComponent',
         'ifabsent': 'string(MIMProtocolComponent)',
         'slot_uri': 'mim:hasComponentType'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })


class MIMAsset(MIMExternalReferencesMixin, MIMAssayReferenceMixin, MIMLicenseMixin, MIMContributorsMixin, MIMVersionedMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMSeekIDMixin, MIMIdentifiedMixin, MIMProvenanceMixin):
    """
    all shareable entities in the SEEK are kinds of Assets
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'abstract': True,
         'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Asset',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/asset',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMVersionedMixin',
                    'MIMCommentedMixin',
                    'MIMProvenanceMixin',
                    'MIMSeekIDMixin',
                    'MIMContributorsMixin',
                    'MIMAssayReferenceMixin',
                    'MIMExternalReferencesMixin',
                    'MIMLicenseMixin']})

    asset_type: Literal["MIMAsset"] = Field(default="MIMAsset", description="""Concrete polymorphic research asset class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAsset'],
         'slot_uri': 'mim:hasAssetType'} })
    produced_by_project_reference: Optional[str] = Field(default=None, description="""Reference to the project that produced this research asset.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Project'}},
         'domain_of': ['MIMAsset'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'jerm:itemProducedBy'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMProtocol(MIMAsset):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Protocol',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/protocol',
         'instantiates': ['mim:AlignmentMetadata'],
         'slot_usage': {'asset_type': {'equals_string': 'MIMProtocol',
                                       'name': 'asset_type'}}})

    protocol_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term classifying the type of protocol.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProtocol'], 'slot_uri': 'mim:hasProtocolType'} })
    components: Optional[list[Union[MIMProtocolComponent,MIMHardwareComponent,MIMSoftwareComponent,MIMReagentComponent,MIMScreeningReagent,MIMImagingInstrument]]] = Field(default=None, description="""Hardware, software, or reagent components used by the protocol.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProtocol'], 'slot_uri': 'mim:hasComponents'} })
    parameters: Optional[list[MIMParameterSpecification]] = Field(default=None, description="""Parameter specifications configurable when executing the protocol.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProtocol'], 'slot_uri': 'mim:hasParameters'} })
    asset_type: Literal["MIMProtocol"] = Field(default="MIMProtocol", description="""Concrete polymorphic research asset class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAsset'],
         'equals_string': 'MIMProtocol',
         'slot_uri': 'mim:hasAssetType'} })
    produced_by_project_reference: Optional[str] = Field(default=None, description="""Reference to the project that produced this research asset.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Project'}},
         'domain_of': ['MIMAsset'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'jerm:itemProducedBy'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMDataFile(MIMAsset, MIMFormatMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Data',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/data_file',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMFormatMixin'],
         'slot_usage': {'asset_type': {'equals_string': 'MIMDataFile',
                                       'name': 'asset_type'},
                        'format': {'annotations': {'jerm_range': {'tag': 'jerm_range',
                                                                  'value': 'jerm:Data_file_format'}},
                                   'description': 'Digital file format specification '
                                                  'for this data file.',
                                   'instantiates': ['mim:JermRangeMetadata'],
                                   'name': 'format'}}})

    location: Optional[str] = Field(default=None, description="""Resolvable URI or storage location for the data file.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDataFile'], 'slot_uri': 'mim:hasLocation'} })
    checksum: Optional[str] = Field(default=None, description="""Cryptographic checksum (e.g., SHA-256 or MD5) for integrity verification.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDataFile'], 'slot_uri': 'mim:hasChecksum'} })
    format: Optional[MIMFileFormat] = Field(default=None, description="""Digital file format specification for this data file.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range',
                                        'value': 'jerm:Data_file_format'}},
         'domain_of': ['MIMFormatMixin'],
         'instantiates': ['mim:JermRangeMetadata'],
         'recommended': True,
         'slot_uri': 'jerm:hasFormat'} })
    asset_type: Literal["MIMDataFile"] = Field(default="MIMDataFile", description="""Concrete polymorphic research asset class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAsset'],
         'equals_string': 'MIMDataFile',
         'slot_uri': 'mim:hasAssetType'} })
    produced_by_project_reference: Optional[str] = Field(default=None, description="""Reference to the project that produced this research asset.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Project'}},
         'domain_of': ['MIMAsset'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'jerm:itemProducedBy'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMDocument(MIMAsset, MIMFileMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:Document',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/document',
         'mixins': ['MIMFileMixin'],
         'slot_usage': {'asset_type': {'equals_string': 'MIMDocument',
                                       'name': 'asset_type'}}})

    file: Optional[str] = Field(default=None, description="""Data file that holds this record's content (the document, presentation, standard operating procedure, or workflow definition). The file format is recorded on the referenced MIMDataFile.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFileMixin'], 'slot_uri': 'mim:hasFile'} })
    asset_type: Literal["MIMDocument"] = Field(default="MIMDocument", description="""Concrete polymorphic research asset class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAsset'],
         'equals_string': 'MIMDocument',
         'slot_uri': 'mim:hasAssetType'} })
    produced_by_project_reference: Optional[str] = Field(default=None, description="""Reference to the project that produced this research asset.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Project'}},
         'domain_of': ['MIMAsset'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'jerm:itemProducedBy'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMModel(MIMAsset, MIMFormatMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Model',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/model',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMFormatMixin'],
         'slot_usage': {'asset_type': {'equals_string': 'MIMModel',
                                       'name': 'asset_type'},
                        'format': {'annotations': {'jerm_range': {'tag': 'jerm_range',
                                                                  'value': 'jerm:Model_format'}},
                                   'description': 'File format specification of the '
                                                  'computational or mathematical '
                                                  'model.',
                                   'instantiates': ['mim:JermRangeMetadata'],
                                   'name': 'format'}}})

    source_files: Optional[list[str]] = Field(default=None, description="""Data files composing or backing the model.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMModel'], 'slot_uri': 'mim:hasSourceFiles'} })
    format: Optional[MIMFileFormat] = Field(default=None, description="""File format specification of the computational or mathematical model.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range',
                                        'value': 'jerm:Model_format'}},
         'domain_of': ['MIMFormatMixin'],
         'instantiates': ['mim:JermRangeMetadata'],
         'recommended': True,
         'slot_uri': 'jerm:hasFormat'} })
    asset_type: Literal["MIMModel"] = Field(default="MIMModel", description="""Concrete polymorphic research asset class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAsset'],
         'equals_string': 'MIMModel',
         'slot_uri': 'mim:hasAssetType'} })
    produced_by_project_reference: Optional[str] = Field(default=None, description="""Reference to the project that produced this research asset.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Project'}},
         'domain_of': ['MIMAsset'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'jerm:itemProducedBy'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMPresentation(MIMAsset, MIMFileMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:Presentation',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/presentation',
         'mixins': ['MIMFileMixin'],
         'slot_usage': {'asset_type': {'equals_string': 'MIMPresentation',
                                       'name': 'asset_type'}}})

    file: Optional[str] = Field(default=None, description="""Data file that holds this record's content (the document, presentation, standard operating procedure, or workflow definition). The file format is recorded on the referenced MIMDataFile.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFileMixin'], 'slot_uri': 'mim:hasFile'} })
    asset_type: Literal["MIMPresentation"] = Field(default="MIMPresentation", description="""Concrete polymorphic research asset class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAsset'],
         'equals_string': 'MIMPresentation',
         'slot_uri': 'mim:hasAssetType'} })
    produced_by_project_reference: Optional[str] = Field(default=None, description="""Reference to the project that produced this research asset.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Project'}},
         'domain_of': ['MIMAsset'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'jerm:itemProducedBy'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMSOP(MIMProtocol, MIMFileMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:SOP',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/sop',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMFileMixin'],
         'slot_usage': {'asset_type': {'equals_string': 'MIMSOP',
                                       'name': 'asset_type'}}})

    factors_studied: Optional[list[str]] = Field(default=None, description="""Experimental factors addressed or controlled by this standard operating procedure.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range',
                                        'value': 'jerm:Factors_studied'}},
         'domain_of': ['MIMSOP'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'jerm:hasPart'} })
    file: Optional[str] = Field(default=None, description="""Data file that holds this record's content (the document, presentation, standard operating procedure, or workflow definition). The file format is recorded on the referenced MIMDataFile.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFileMixin'], 'slot_uri': 'mim:hasFile'} })
    protocol_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term classifying the type of protocol.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProtocol'], 'slot_uri': 'mim:hasProtocolType'} })
    components: Optional[list[Union[MIMProtocolComponent,MIMHardwareComponent,MIMSoftwareComponent,MIMReagentComponent,MIMScreeningReagent,MIMImagingInstrument]]] = Field(default=None, description="""Hardware, software, or reagent components used by the protocol.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProtocol'], 'slot_uri': 'mim:hasComponents'} })
    parameters: Optional[list[MIMParameterSpecification]] = Field(default=None, description="""Parameter specifications configurable when executing the protocol.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProtocol'], 'slot_uri': 'mim:hasParameters'} })
    asset_type: Literal["MIMSOP"] = Field(default="MIMSOP", description="""Concrete polymorphic research asset class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAsset'],
         'equals_string': 'MIMSOP',
         'slot_uri': 'mim:hasAssetType'} })
    produced_by_project_reference: Optional[str] = Field(default=None, description="""Reference to the project that produced this research asset.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Project'}},
         'domain_of': ['MIMAsset'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'jerm:itemProducedBy'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMWorkflow(MIMAsset, MIMFileMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:Workflow',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/workflow',
         'mixins': ['MIMFileMixin'],
         'slot_usage': {'asset_type': {'equals_string': 'MIMWorkflow',
                                       'name': 'asset_type'}}})

    file: Optional[str] = Field(default=None, description="""Data file that holds this record's content (the document, presentation, standard operating procedure, or workflow definition). The file format is recorded on the referenced MIMDataFile.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMFileMixin'], 'slot_uri': 'mim:hasFile'} })
    asset_type: Literal["MIMWorkflow"] = Field(default="MIMWorkflow", description="""Concrete polymorphic research asset class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAsset'],
         'equals_string': 'MIMWorkflow',
         'slot_uri': 'mim:hasAssetType'} })
    produced_by_project_reference: Optional[str] = Field(default=None, description="""Reference to the project that produced this research asset.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Project'}},
         'domain_of': ['MIMAsset'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'jerm:itemProducedBy'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMPublication(MIMAsset):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Publication',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/publication',
         'instantiates': ['mim:AlignmentMetadata'],
         'slot_usage': {'asset_type': {'equals_string': 'MIMPublication',
                                       'name': 'asset_type'}}})

    authors: Optional[list[str]] = Field(default=None, description="""Agents listed as authors of the publication.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Person'}},
         'domain_of': ['MIMPublication'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'jerm:hasCreator'} })
    publication_year: Optional[int] = Field(default=None, description="""Calendar year in which the publication appeared.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPublication'], 'slot_uri': 'mim:hasPublicationYear'} })
    journal: Optional[str] = Field(default=None, description="""Journal, venue, or publisher name for the publication.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPublication'], 'slot_uri': 'mim:hasJournal'} })
    doi: Optional[str] = Field(default=None, description="""Digital Object Identifier (DOI) URI for the publication.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPublication'], 'slot_uri': 'jerm:DOI'} })
    asset_type: Literal["MIMPublication"] = Field(default="MIMPublication", description="""Concrete polymorphic research asset class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAsset'],
         'equals_string': 'MIMPublication',
         'slot_uri': 'mim:hasAssetType'} })
    produced_by_project_reference: Optional[str] = Field(default=None, description="""Reference to the project that produced this research asset.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Project'}},
         'domain_of': ['MIMAsset'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'jerm:itemProducedBy'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMImageData(MIMDataFile):
    """
    Microscopy image data file with encoded image dimensions, physical voxel/pixel spacing, and ordered channel descriptions.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'REMBI / MIHCSME'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned'}},
         'class_uri': 'mim:ImageData',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/image_data',
         'instantiates': ['mim:AlignmentMetadata'],
         'slot_usage': {'asset_type': {'equals_string': 'MIMImageData',
                                       'name': 'asset_type'},
                        'location': {'description': 'Where the image data are, for '
                                                    'example the URL of a screen, '
                                                    'plate or image in OMERO or IDR '
                                                    '(e.g., '
                                                    'https://idr.openmicroscopy.org/webclient/?show=screen-1460).',
                                     'name': 'location'}}})

    size_x: Optional[int] = Field(default=None, description="""Number of pixels along the X axis.""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageData'], 'slot_uri': 'mim:hasSizeX'} })
    size_y: Optional[int] = Field(default=None, description="""Number of pixels along the Y axis.""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageData'], 'slot_uri': 'mim:hasSizeY'} })
    size_z: Optional[int] = Field(default=None, description="""Number of Z planes; use 1 for a single plane.""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageData'], 'slot_uri': 'mim:hasSizeZ'} })
    size_c: Optional[int] = Field(default=None, description="""Number of encoded image channels, including a transmission channel when present.""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageData'], 'slot_uri': 'mim:hasSizeC'} })
    size_t: Optional[int] = Field(default=None, description="""Number of timepoints; use 1 for a non-time-lapse acquisition.""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageData'], 'slot_uri': 'mim:hasSizeT'} })
    pixel_size_x: Optional[MIMQuantityValue] = Field(default=None, description="""Calibrated physical pixel spacing along the X axis with unit (e.g., 0.325 um).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageData'], 'slot_uri': 'mim:hasPixelSizeX'} })
    pixel_size_y: Optional[MIMQuantityValue] = Field(default=None, description="""Calibrated physical pixel spacing along the Y axis with unit (e.g., 0.325 um).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageData'], 'slot_uri': 'mim:hasPixelSizeY'} })
    pixel_size_z: Optional[MIMQuantityValue] = Field(default=None, description="""Calibrated physical Z-step spacing between planes with unit (e.g., 1.0 um).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageData'], 'slot_uri': 'mim:hasPixelSizeZ'} })
    acquisition: Optional[str] = Field(default=None, description="""Reference to the MIMImageAcquisition process that generated this image file.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageData'], 'slot_uri': 'mim:hasAcquisition'} })
    channels: Optional[list[MIMImagingChannel]] = Field(default=None, description="""Ordered channel descriptions corresponding to the encoded channel dimension.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageData'], 'slot_uri': 'mim:hasChannels'} })
    location: Optional[str] = Field(default=None, description="""Where the image data are, for example the URL of a screen, plate or image in OMERO or IDR (e.g., https://idr.openmicroscopy.org/webclient/?show=screen-1460).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDataFile'], 'slot_uri': 'mim:hasLocation'} })
    checksum: Optional[str] = Field(default=None, description="""Cryptographic checksum (e.g., SHA-256 or MD5) for integrity verification.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDataFile'], 'slot_uri': 'mim:hasChecksum'} })
    format: Optional[MIMFileFormat] = Field(default=None, description="""Digital file format specification for this data file.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range',
                                        'value': 'jerm:Data_file_format'}},
         'domain_of': ['MIMFormatMixin'],
         'instantiates': ['mim:JermRangeMetadata'],
         'recommended': True,
         'slot_uri': 'jerm:hasFormat'} })
    asset_type: Literal["MIMImageData"] = Field(default="MIMImageData", description="""Concrete polymorphic research asset class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAsset'],
         'equals_string': 'MIMImageData',
         'slot_uri': 'mim:hasAssetType'} })
    produced_by_project_reference: Optional[str] = Field(default=None, description="""Reference to the project that produced this research asset.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Project'}},
         'domain_of': ['MIMAsset'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'jerm:itemProducedBy'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMImagingInstrument(MIMHardwareComponent):
    """
    Microscope system and optical hardware extending foundation MIMHardwareComponent (inheriting id, title, description, version, comments, external_references, manufacturer, and model_number).
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'REMBI'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'mim:ImagingInstrument',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/imaging_instrument',
         'instantiates': ['mim:AlignmentMetadata'],
         'slot_usage': {'component_type': {'equals_string': 'MIMImagingInstrument',
                                           'name': 'component_type'}}})

    micrometa_reference: Optional[MIMExternalReference] = Field(default=None, description="""Resolvable reference to a Micro-Meta App hardware configuration file or instrument record.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingInstrument'], 'slot_uri': 'mim:hasMicrometaReference'} })
    objective_magnification: Optional[float] = Field(default=None, description="""Nominal magnification of the objective lens (e.g., 10, 20, 40, 63).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingInstrument'],
         'slot_uri': 'mim:hasObjectiveMagnification'} })
    objective_numerical_aperture: Optional[float] = Field(default=None, description="""Numerical aperture (NA) of the objective lens.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingInstrument'],
         'slot_uri': 'mim:hasObjectiveNumericalAperture'} })
    immersion_medium: Optional[MIMOntologyTerm] = Field(default=None, description="""Optical immersion medium used with the objective lens (e.g., air, water, immersion oil).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingInstrument'], 'slot_uri': 'mim:hasImmersionMedium'} })
    detector_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Detector or camera sensor type (e.g., sCMOS, CCD, PMT, GaAsP).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImagingInstrument'], 'slot_uri': 'mim:hasDetectorType'} })
    model_number: Optional[str] = Field(default=None, description="""Manufacturer model name or part number of the hardware component.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMHardwareComponent'], 'slot_uri': 'jerm:instrumentModel'} })
    manufacturer: Optional[str] = Field(default=None, description="""Commercial manufacturer or vendor (e.g., Greiner Bio-One for a microplate, Ambion for a screening library).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMManufacturerMixin'],
         'narrow_mappings': ['jerm:manufacturer'],
         'slot_uri': 'mim:hasManufacturer'} })
    component_type: Literal["MIMImagingInstrument"] = Field(default="MIMImagingInstrument", description="""Concrete polymorphic protocol component class name.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMProtocolComponent'],
         'equals_string': 'MIMImagingInstrument',
         'ifabsent': 'string(MIMProtocolComponent)',
         'slot_uri': 'mim:hasComponentType'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })


class MIMAssay(MIMExternalReferencesMixin, MIMLicenseMixin, MIMContributorsMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMInternalIdMixin, MIMSeekIDMixin, MIMIdentifiedMixin, MIMProvenanceMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Assay',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/assay',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMInternalIdMixin',
                    'MIMProvenanceMixin',
                    'MIMSeekIDMixin',
                    'MIMContributorsMixin',
                    'MIMExternalReferencesMixin',
                    'MIMLicenseMixin']})

    assay_category: Literal["MIMAssay"] = Field(default="MIMAssay", description="""Concrete polymorphic assay class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAssay'],
         'ifabsent': 'string(MIMAssay)',
         'slot_uri': 'mim:hasAssayCategory'} })
    assay_type: Optional[MIMOntologyTerm] = Field(default=None, description="""ontology term describing the type of assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range',
                                        'value': 'jerm:Assay_type'}},
         'broad_mappings': ['jerm:hasType'],
         'domain_of': ['MIMAssay'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'mim:hasAssayType'} })
    technology_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term for the technology the assay uses (for an imaging assay an FBbi imaging method, for example confocal microscopy). It classifies the assay as a whole; the method of each image acquisition is that acquisition's imaging_method.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range',
                                        'value': 'jerm:Technology_type'}},
         'broad_mappings': ['jerm:hasType'],
         'domain_of': ['MIMAssay'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'mim:hasTechnologyType'} })
    processes: Optional[list[Union[MIMProcess,MIMTreatment,MIMImageAcquisition,MIMScreenTreatment]]] = Field(default=None, description="""Experimental or analytical processes executed within this assay.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasPart'],
         'domain_of': ['MIMAssay'],
         'slot_uri': 'mim:hasProcesses'} })
    samples: Optional[list[str]] = Field(default=None, description="""Biological, experimental or analytical samples assayed in this assay.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasInput'],
         'domain_of': ['MIMPackage', 'MIMAssay'],
         'slot_uri': 'mim:hasSamples'} })
    study_reference: Optional[str] = Field(default=None, description="""Optional back-reference to the study that this assay is part of. When the assay is embedded under a study, the value must equal that study's id.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Study'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'broad_mappings': ['jerm:isPartOf'],
         'domain_of': ['MIMAssay'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'mim:hasStudyReference'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    internal_id: Optional[str] = Field(default=None, description="""Internal experimental or ELN identifier of the record, kept as written (for example the MIHCSME Investigation, Study or Assay internal ID).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMInternalIdMixin'], 'slot_uri': 'jerm:labInternalID'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMPlate(MIMExternalReferencesMixin, MIMReplicateMixin, MIMManufacturerMixin, MIMCatalogItemMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin):
    """
    Microtiter plate physical geometry, optical bottom properties, and well layout container.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'MIHCSME / REMBI'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned'}},
         'class_uri': 'mim:Plate',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs/plate',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMCatalogItemMixin',
                    'MIMManufacturerMixin',
                    'MIMExternalReferencesMixin',
                    'MIMReplicateMixin']})

    plate_type: Optional[str] = Field(default=None, description="""Commercial or structural plate model/type name (e.g., uclear, SensoPlate, 384 imaging plate uclear).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPlate'], 'slot_uri': 'mim:hasPlateType'} })
    plate_format: Optional[int] = Field(default=None, description="""Standard well count format of the microplate (e.g., 96, 384, 1536).""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPlate'],
         'recommended': True,
         'slot_uri': 'mim:hasPlateFormat'} })
    bottom_material: Optional[MIMOntologyTerm] = Field(default=None, description="""Optical composition of the well bottom (e.g., borosilicate glass, cyclic olefin copolymer, polystyrene).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPlate'], 'slot_uri': 'mim:hasBottomMaterial'} })
    bottom_thickness: Optional[MIMQuantityValue] = Field(default=None, description="""Physical thickness of the well bottom with unit (e.g., 190 um).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPlate'], 'slot_uri': 'mim:hasBottomThickness'} })
    wells: Optional[list[MIMWell]] = Field(default=None, description="""Individual well annotations belonging to this microplate.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPlate'], 'slot_uri': 'mim:hasWells'} })
    maximum_well_volume: Optional[MIMQuantityValue] = Field(default=None, description="""Maximum supported liquid volume per well with unit.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPlate'], 'slot_uri': 'mim:hasMaximumWellVolume'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    catalog_number: Optional[str] = Field(default=None, description="""Vendor catalog, product, or part number (e.g., 781081).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCatalogItemMixin'], 'slot_uri': 'mim:hasCatalogNumber'} })
    lot_number: Optional[str] = Field(default=None, description="""Manufacturing batch or lot number.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCatalogItemMixin'], 'slot_uri': 'mim:hasLotNumber'} })
    manufacturer: Optional[str] = Field(default=None, description="""Commercial manufacturer or vendor (e.g., Greiner Bio-One for a microplate, Ambion for a screening library).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMManufacturerMixin'],
         'narrow_mappings': ['jerm:manufacturer'],
         'slot_uri': 'mim:hasManufacturer'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    replicate_id: Optional[str] = Field(default=None, description="""Biological or technical replicate identifier (e.g., Rep1, 1), for plates that correspond to replicate runs and for wells of a replicated condition.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMReplicateMixin'], 'slot_uri': 'mim:hasReplicateId'} })


class MIMWell(MIMExternalReferencesMixin, MIMSitesPerWellMixin, MIMReplicateMixin, MIMCommentedMixin, MIMNamedMixin, MIMIdentifiedMixin):
    """
    Single microplate well record linking spatial coordinates and control roles to foundation samples, treatments, image acquisition processes, and image files.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'MIHCSME'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned'}},
         'class_uri': 'mim:Well',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs/well',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMCommentedMixin',
                    'MIMExternalReferencesMixin',
                    'MIMReplicateMixin',
                    'MIMSitesPerWellMixin']})

    well_address: str = Field(default=..., description="""Combined alphanumeric well coordinate (e.g., A01, K09, B02).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMWell'], 'slot_uri': 'mim:hasWellAddress'} })
    row_coordinate: Optional[str] = Field(default=None, description="""Alphabetical row identifier (e.g., A..P).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMWell'], 'slot_uri': 'mim:hasRowCoordinate'} })
    column_coordinate: Optional[int] = Field(default=None, description="""Numerical column identifier (e.g., 1..24).""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMWell'], 'slot_uri': 'mim:hasColumnCoordinate'} })
    well_number: Optional[int] = Field(default=None, description="""Sequential 1-based well index across the plate.""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMWell'], 'slot_uri': 'mim:hasWellNumber'} })
    well_role: Optional[MIMOntologyTerm] = Field(default=None, description="""Experimental role of the well (e.g., sample, positive control, negative control, vehicle control, blank).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMWell'], 'slot_uri': 'mim:hasWellRole'} })
    quality_control_status: Optional[MIMWellQCStatus] = Field(default=None, description="""Well-level quality control outcome.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMWell'], 'slot_uri': 'mim:hasQualityControlStatus'} })
    field_layout_pattern: Optional[str] = Field(default=None, description="""Spatial arrangement of fields within the well (e.g., 6x6_montage, 1x2_grid, single_center).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMWell'], 'slot_uri': 'mim:hasFieldLayoutPattern'} })
    sample_reference: Optional[str] = Field(default=None, description="""Reference to the biological sample/cell line seeded in this well (foundation MIMSample).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMWell'], 'slot_uri': 'mim:hasSampleReference'} })
    treatments: Optional[list[str]] = Field(default=None, description="""References to the treatments applied to this well. Each treatment is declared once in the package's screen_treatments registry and can be shared by many wells; a well with a combination treatment lists several.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMWell'], 'slot_uri': 'mim:hasTreatments'} })
    image_acquisition: Optional[str] = Field(default=None, description="""Reference to the MIMImageAcquisition process record describing how this well was imaged.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMWell'], 'slot_uri': 'mim:hasImageAcquisition'} })
    image_files: Optional[list[str]] = Field(default=None, description="""Acquired microscopy image files or well directories associated with this well (foundation MIMDataFile).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMWell'], 'slot_uri': 'mim:hasImageFiles'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    replicate_id: Optional[str] = Field(default=None, description="""Biological or technical replicate identifier (e.g., Rep1, 1), for plates that correspond to replicate runs and for wells of a replicated condition.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMReplicateMixin'], 'slot_uri': 'mim:hasReplicateId'} })
    sites_per_well: Optional[int] = Field(default=None, description="""Number of acquisition fields (sites) imaged per well. On a screen it is the default for all its wells; on a well it overrides the screen-level value.""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSitesPerWellMixin'], 'slot_uri': 'mim:hasSitesPerWell'} })

    @field_validator('well_address')
    def pattern_well_address(cls, v):
        pattern=re.compile(r"^[A-Za-z]+[0-9]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.search(element):
                    err_msg = f"Invalid well_address format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.search(v):
            err_msg = f"Invalid well_address format: {v}"
            raise ValueError(err_msg)
        return v

    @field_validator('row_coordinate')
    def pattern_row_coordinate(cls, v):
        pattern=re.compile(r"^[A-Za-z]+$")
        if isinstance(v, list):
            for element in v:
                if isinstance(element, str) and not pattern.search(element):
                    err_msg = f"Invalid row_coordinate format: {element}"
                    raise ValueError(err_msg)
        elif isinstance(v, str) and not pattern.search(v):
            err_msg = f"Invalid row_coordinate format: {v}"
            raise ValueError(err_msg)
        return v


class MIMScreen(MIMAssay, MIMSitesPerWellMixin):
    """
    High-content screening assay extending foundation MIMAssay (inheriting title, description, assay_type [EFO], technology_type [FBbi], processes, samples, study_reference, external_references, contributors, and license).
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'MIHCSME'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned'}},
         'broad_mappings': ['jerm:Experimental_assay'],
         'class_uri': 'mim:Screen',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs/screen',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMSitesPerWellMixin'],
         'slot_usage': {'assay_category': {'equals_string': 'MIMScreen',
                                           'name': 'assay_category'}}})

    screen_stage: Optional[MIMOntologyTerm] = Field(default=None, description="""Screening campaign stage (e.g., primary screen, secondary screen, counter screen, validation screen).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreen'], 'slot_uri': 'mim:hasScreenStage'} })
    declared_number_of_biological_replicates: Optional[int] = Field(default=None, description="""Declared number of biological replicates in the complete screen.""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreen'],
         'slot_uri': 'mim:hasDeclaredNumberOfBiologicalReplicates'} })
    declared_number_of_plates: Optional[int] = Field(default=None, description="""Declared total number of plates in the complete screen; may exceed the number of plate objects included in a partial package.""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreen'], 'slot_uri': 'mim:hasDeclaredNumberOfPlates'} })
    library: Optional[str] = Field(default=None, description="""Reference to reusable screening-library metadata.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreen'], 'slot_uri': 'mim:hasLibrary'} })
    plates: Optional[list[MIMPlate]] = Field(default=None, description="""Microplates belonging to this high-content screen.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreen'], 'slot_uri': 'mim:hasPlates'} })
    sites_per_well: Optional[int] = Field(default=None, description="""Number of acquisition fields (sites) imaged per well. On a screen it is the default for all its wells; on a well it overrides the screen-level value.""", ge=1, json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSitesPerWellMixin'], 'slot_uri': 'mim:hasSitesPerWell'} })
    assay_category: Literal["MIMScreen"] = Field(default="MIMScreen", description="""Concrete polymorphic assay class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMAssay'],
         'equals_string': 'MIMScreen',
         'ifabsent': 'string(MIMAssay)',
         'slot_uri': 'mim:hasAssayCategory'} })
    assay_type: Optional[MIMOntologyTerm] = Field(default=None, description="""ontology term describing the type of assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range',
                                        'value': 'jerm:Assay_type'}},
         'broad_mappings': ['jerm:hasType'],
         'domain_of': ['MIMAssay'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'mim:hasAssayType'} })
    technology_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term for the technology the assay uses (for an imaging assay an FBbi imaging method, for example confocal microscopy). It classifies the assay as a whole; the method of each image acquisition is that acquisition's imaging_method.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range',
                                        'value': 'jerm:Technology_type'}},
         'broad_mappings': ['jerm:hasType'],
         'domain_of': ['MIMAssay'],
         'instantiates': ['mim:JermRangeMetadata'],
         'slot_uri': 'mim:hasTechnologyType'} })
    processes: Optional[list[Union[MIMProcess,MIMTreatment,MIMImageAcquisition,MIMScreenTreatment]]] = Field(default=None, description="""Experimental or analytical processes executed within this assay.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasPart'],
         'domain_of': ['MIMAssay'],
         'slot_uri': 'mim:hasProcesses'} })
    samples: Optional[list[str]] = Field(default=None, description="""Biological, experimental or analytical samples assayed in this assay.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasInput'],
         'domain_of': ['MIMPackage', 'MIMAssay'],
         'slot_uri': 'mim:hasSamples'} })
    study_reference: Optional[str] = Field(default=None, description="""Optional back-reference to the study that this assay is part of. When the assay is embedded under a study, the value must equal that study's id.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Study'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'broad_mappings': ['jerm:isPartOf'],
         'domain_of': ['MIMAssay'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'mim:hasStudyReference'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    internal_id: Optional[str] = Field(default=None, description="""Internal experimental or ELN identifier of the record, kept as written (for example the MIHCSME Investigation, Study or Assay internal ID).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMInternalIdMixin'], 'slot_uri': 'jerm:labInternalID'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })


class MIMProcess(MIMAssayReferenceMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin, MIMProvenanceMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'PROV-O / JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'mim_extended_with_mapping'}},
         'broad_mappings': ['jerm:process'],
         'class_uri': 'prov:Activity',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/process',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMProvenanceMixin',
                    'MIMAssayReferenceMixin']})

    process_type: Literal["MIMProcess"] = Field(default="MIMProcess", description="""Concrete polymorphic process class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMProcess'],
         'ifabsent': 'string(MIMProcess)',
         'slot_uri': 'mim:hasProcessType'} })
    protocol: Optional[str] = Field(default=None, description="""Reference to the reusable protocol executed by this process.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:hasProtocol'} })
    performers: Optional[list[str]] = Field(default=None, description="""Agents who performed or executed this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasPerformers'} })
    performed_on: Optional[datetime ] = Field(default=None, description="""Date and time when the process was executed.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:performedOn'} })
    input_materials: Optional[list[str]] = Field(default=None, description="""Biological or experimental input materials consumed by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasInput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasInputMaterials'} })
    output_materials: Optional[list[str]] = Field(default=None, description="""Biological or experimental output materials produced by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasOutput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasOutputMaterials'} })
    input_data: Optional[list[str]] = Field(default=None, description="""Input data files consumed by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasInput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasInputData'} })
    output_data: Optional[list[str]] = Field(default=None, description="""Output data files generated by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasOutput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasOutputData'} })
    parameter_values: Optional[list[MIMParameterValue]] = Field(default=None, description="""Parameter values applied during execution of the protocol.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:hasParameterValues'} })
    measurements: Optional[list[MIMMeasurement]] = Field(default=None, description="""Measurements recorded during this process.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:hasMeasurements'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })


class MIMTreatment(MIMProcess):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:treatment',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/treatment',
         'instantiates': ['mim:AlignmentMetadata'],
         'slot_usage': {'process_type': {'equals_string': 'MIMTreatment',
                                         'name': 'process_type'}}})

    treatment_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term describing the intervention type (e.g., compound treatment, heat shock).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMTreatment'], 'slot_uri': 'mim:hasTreatmentType'} })
    reagent: Optional[str] = Field(default=None, description="""Optional chemical compound, drug, or biological agent used in the treatment.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMTreatment'], 'slot_uri': 'mim:hasReagent'} })
    dose: Optional[MIMQuantityValue] = Field(default=None, description="""Quantity or concentration of the agent administered, with its unit.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMTreatment'], 'slot_uri': 'mim:hasDose'} })
    duration: Optional[MIMQuantityValue] = Field(default=None, description="""Exposure duration for the treatment, with its unit.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMTreatment'], 'slot_uri': 'mim:hasDuration'} })
    process_type: Literal["MIMTreatment"] = Field(default="MIMTreatment", description="""Concrete polymorphic process class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMProcess'],
         'equals_string': 'MIMTreatment',
         'ifabsent': 'string(MIMProcess)',
         'slot_uri': 'mim:hasProcessType'} })
    protocol: Optional[str] = Field(default=None, description="""Reference to the reusable protocol executed by this process.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:hasProtocol'} })
    performers: Optional[list[str]] = Field(default=None, description="""Agents who performed or executed this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasPerformers'} })
    performed_on: Optional[datetime ] = Field(default=None, description="""Date and time when the process was executed.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:performedOn'} })
    input_materials: Optional[list[str]] = Field(default=None, description="""Biological or experimental input materials consumed by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasInput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasInputMaterials'} })
    output_materials: Optional[list[str]] = Field(default=None, description="""Biological or experimental output materials produced by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasOutput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasOutputMaterials'} })
    input_data: Optional[list[str]] = Field(default=None, description="""Input data files consumed by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasInput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasInputData'} })
    output_data: Optional[list[str]] = Field(default=None, description="""Output data files generated by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasOutput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasOutputData'} })
    parameter_values: Optional[list[MIMParameterValue]] = Field(default=None, description="""Parameter values applied during execution of the protocol.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:hasParameterValues'} })
    measurements: Optional[list[MIMMeasurement]] = Field(default=None, description="""Measurements recorded during this process.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:hasMeasurements'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })


class MIMImageAcquisition(MIMProcess):
    """
    Microscopy image acquisition execution extending MIMProcess (inheriting protocol, performers, input_materials, output_data, parameter_values, measurements, and assay_reference).
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'REMBI / MIHCSME'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned'}},
         'class_uri': 'mim:ImageAcquisition',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/image_acquisition',
         'instantiates': ['mim:AlignmentMetadata'],
         'slot_usage': {'process_type': {'equals_string': 'MIMImageAcquisition',
                                         'name': 'process_type'}}})

    imaging_method: Optional[MIMOntologyTerm] = Field(default=None, description="""FBbi ontology term for the imaging method of this acquisition (e.g., confocal microscopy, bright-field microscopy, fluorescence microscopy). The acquisitions of one assay can use different methods; the assay's technology_type classifies the assay as a whole.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageAcquisition'], 'slot_uri': 'mim:hasImagingMethod'} })
    instrument: Optional[str] = Field(default=None, description="""Microscope hardware configuration used during image acquisition.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageAcquisition'], 'slot_uri': 'mim:hasInstrument'} })
    time_interval: Optional[MIMQuantityValue] = Field(default=None, description="""Optional interval between sequential timepoints for time-lapse acquisition.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMImageAcquisition'], 'slot_uri': 'mim:hasTimeInterval'} })
    process_type: Literal["MIMImageAcquisition"] = Field(default="MIMImageAcquisition", description="""Concrete polymorphic process class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMProcess'],
         'equals_string': 'MIMImageAcquisition',
         'ifabsent': 'string(MIMProcess)',
         'slot_uri': 'mim:hasProcessType'} })
    protocol: Optional[str] = Field(default=None, description="""Reference to the reusable protocol executed by this process.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:hasProtocol'} })
    performers: Optional[list[str]] = Field(default=None, description="""Agents who performed or executed this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasPerformers'} })
    performed_on: Optional[datetime ] = Field(default=None, description="""Date and time when the process was executed.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:performedOn'} })
    input_materials: Optional[list[str]] = Field(default=None, description="""Biological or experimental input materials consumed by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasInput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasInputMaterials'} })
    output_materials: Optional[list[str]] = Field(default=None, description="""Biological or experimental output materials produced by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasOutput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasOutputMaterials'} })
    input_data: Optional[list[str]] = Field(default=None, description="""Input data files consumed by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasInput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasInputData'} })
    output_data: Optional[list[str]] = Field(default=None, description="""Output data files generated by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasOutput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasOutputData'} })
    parameter_values: Optional[list[MIMParameterValue]] = Field(default=None, description="""Parameter values applied during execution of the protocol.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:hasParameterValues'} })
    measurements: Optional[list[MIMMeasurement]] = Field(default=None, description="""Measurements recorded during this process.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:hasMeasurements'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })


class MIMScreeningReagent(MIMReagentComponent):
    """
    HCS perturbation reagent (small molecule compound, siRNA, shRNA, gRNA/CRISPR) extending foundation MIMReagentComponent (inheriting id, title, description, version, comments, external_references, catalog_number, lot_number, and manufacturer).
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'MIHCSME'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned'}},
         'class_uri': 'mim:ScreeningReagent',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs/reagent',
         'instantiates': ['mim:AlignmentMetadata'],
         'slot_usage': {'component_type': {'equals_string': 'MIMScreeningReagent',
                                           'name': 'component_type'}}})

    reagent_modality: Optional[MIMOntologyTerm] = Field(default=None, description="""Perturbation modality (e.g., small_molecule, siRNA, shRNA, gRNA_CRISPR, antibody).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningReagent'], 'slot_uri': 'mim:hasReagentModality'} })
    sirna_pool_type: Optional[str] = Field(default=None, description="""Nucleic acid reagent pooling configuration (e.g., smartpool, single).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningReagent'], 'slot_uri': 'mim:hasSirnaPoolType'} })
    duplexes: Optional[list[MIMSiRNADuplex]] = Field(default=None, description="""The siRNA duplexes of this reagent, each with its catalog number and its two strands. A pooled reagent lists several, a single siRNA one.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningReagent'], 'slot_uri': 'mim:hasDuplexes'} })
    target_gene_symbol: Optional[str] = Field(default=None, description="""Official HGNC or species gene symbol targeted by the reagent (e.g., CDC20, AAK1, IRF9).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningReagent'], 'slot_uri': 'mim:hasTargetGeneSymbol'} })
    target_gene_synonyms: Optional[list[str]] = Field(default=None, description="""Alternative gene symbol synonyms.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningReagent'], 'slot_uri': 'mim:hasTargetGeneSynonyms'} })
    target_gene_identifier: Optional[str] = Field(default=None, description="""Primary gene identifier (e.g., Ensembl Gene ID ENSG00000117399 or NCBI Gene ID 22848).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningReagent'],
         'slot_uri': 'mim:hasTargetGeneIdentifier'} })
    refseq_accession: Optional[str] = Field(default=None, description="""Target transcript RefSeq accession (e.g., NM_014911).""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:sequenceAccession'],
         'domain_of': ['MIMScreeningReagent'],
         'slot_uri': 'mim:hasRefseqAccession'} })
    refseq_gi_number: Optional[str] = Field(default=None, description="""Target transcript RefSeq GI number.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningReagent'], 'slot_uri': 'mim:hasRefseqGiNumber'} })
    reagent_design_annotation_build: Optional[str] = Field(default=None, description="""Genome/transcriptome annotation build used when designing the reagent (e.g., GRCh37, Ensembl release 61).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningReagent'],
         'slot_uri': 'mim:hasReagentDesignAnnotationBuild'} })
    analysis_annotation_build: Optional[str] = Field(default=None, description="""Genome/transcriptome annotation build used during downstream screen analysis.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreeningReagent'],
         'slot_uri': 'mim:hasAnalysisAnnotationBuild'} })
    catalog_number: Optional[str] = Field(default=None, description="""Vendor catalog, product, or part number (e.g., 781081).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCatalogItemMixin'], 'slot_uri': 'mim:hasCatalogNumber'} })
    lot_number: Optional[str] = Field(default=None, description="""Manufacturing batch or lot number.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCatalogItemMixin'], 'slot_uri': 'mim:hasLotNumber'} })
    manufacturer: Optional[str] = Field(default=None, description="""Commercial manufacturer or vendor (e.g., Greiner Bio-One for a microplate, Ambion for a screening library).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMManufacturerMixin'],
         'narrow_mappings': ['jerm:manufacturer'],
         'slot_uri': 'mim:hasManufacturer'} })
    component_type: Literal["MIMScreeningReagent"] = Field(default="MIMScreeningReagent", description="""Concrete polymorphic protocol component class name.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMProtocolComponent'],
         'equals_string': 'MIMScreeningReagent',
         'ifabsent': 'string(MIMProtocolComponent)',
         'slot_uri': 'mim:hasComponentType'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })


class MIMSiRNADuplex(MIMCatalogItemMixin):
    """
    One siRNA duplex of a screening reagent, with its catalog number and its two strands. A pooled reagent (for example a SMARTpool) has several duplexes, a single siRNA one.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:SiRNADuplex',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs/reagent',
         'mixins': ['MIMCatalogItemMixin']})

    sense_sequence: Optional[str] = Field(default=None, description="""Nucleotide sequence of the sense strand.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSiRNADuplex'], 'slot_uri': 'mim:hasSenseSequence'} })
    antisense_sequence: Optional[str] = Field(default=None, description="""Nucleotide sequence of the antisense strand.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSiRNADuplex'], 'slot_uri': 'mim:hasAntisenseSequence'} })
    catalog_number: Optional[str] = Field(default=None, description="""Vendor catalog, product, or part number (e.g., 781081).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCatalogItemMixin'], 'slot_uri': 'mim:hasCatalogNumber'} })
    lot_number: Optional[str] = Field(default=None, description="""Manufacturing batch or lot number.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCatalogItemMixin'], 'slot_uri': 'mim:hasLotNumber'} })


class MIMScreenTreatment(MIMTreatment):
    """
    Perturbation treatment applied to wells, extending foundation MIMTreatment (inheriting treatment_type, dose [MIMQuantityValue], duration [MIMQuantityValue], protocol, input_materials, and output_data). Declared once in the package's screen_treatments registry and referenced by id from each well it was applied to.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'MIHCSME'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned'}},
         'class_uri': 'mim:ScreenTreatment',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs/reagent',
         'instantiates': ['mim:AlignmentMetadata'],
         'slot_usage': {'process_type': {'equals_string': 'MIMScreenTreatment',
                                         'name': 'process_type'},
                        'reagent': {'inlined': False,
                                    'name': 'reagent',
                                    'range': 'MIMScreeningReagent'}}})

    solvent_vehicle: Optional[str] = Field(default=None, description="""Solvent or vehicle medium and final concentration used for reagent delivery (e.g., 0.2% v/v DMSO, PBS).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMScreenTreatment'], 'slot_uri': 'mim:hasSolventVehicle'} })
    treatment_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term describing the intervention type (e.g., compound treatment, heat shock).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMTreatment'], 'slot_uri': 'mim:hasTreatmentType'} })
    reagent: Optional[str] = Field(default=None, description="""Optional chemical compound, drug, or biological agent used in the treatment.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMTreatment'], 'slot_uri': 'mim:hasReagent'} })
    dose: Optional[MIMQuantityValue] = Field(default=None, description="""Quantity or concentration of the agent administered, with its unit.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMTreatment'], 'slot_uri': 'mim:hasDose'} })
    duration: Optional[MIMQuantityValue] = Field(default=None, description="""Exposure duration for the treatment, with its unit.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMTreatment'], 'slot_uri': 'mim:hasDuration'} })
    process_type: Literal["MIMScreenTreatment"] = Field(default="MIMScreenTreatment", description="""Concrete polymorphic process class discriminator.""", json_schema_extra = { "linkml_meta": {'designates_type': True,
         'domain_of': ['MIMProcess'],
         'equals_string': 'MIMScreenTreatment',
         'ifabsent': 'string(MIMProcess)',
         'slot_uri': 'mim:hasProcessType'} })
    protocol: Optional[str] = Field(default=None, description="""Reference to the reusable protocol executed by this process.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:hasProtocol'} })
    performers: Optional[list[str]] = Field(default=None, description="""Agents who performed or executed this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasPerformers'} })
    performed_on: Optional[datetime ] = Field(default=None, description="""Date and time when the process was executed.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:performedOn'} })
    input_materials: Optional[list[str]] = Field(default=None, description="""Biological or experimental input materials consumed by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasInput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasInputMaterials'} })
    output_materials: Optional[list[str]] = Field(default=None, description="""Biological or experimental output materials produced by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasOutput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasOutputMaterials'} })
    input_data: Optional[list[str]] = Field(default=None, description="""Input data files consumed by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasInput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasInputData'} })
    output_data: Optional[list[str]] = Field(default=None, description="""Output data files generated by this process.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasOutput'],
         'domain_of': ['MIMProcess'],
         'slot_uri': 'mim:hasOutputData'} })
    parameter_values: Optional[list[MIMParameterValue]] = Field(default=None, description="""Parameter values applied during execution of the protocol.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:hasParameterValues'} })
    measurements: Optional[list[MIMMeasurement]] = Field(default=None, description="""Measurements recorded during this process.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProcess'], 'slot_uri': 'mim:hasMeasurements'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    assay_reference: Optional[str] = Field(default=None, description="""Back-reference to the assay that this record (a research asset or a process) is part of. When the record is embedded under an assay (directly or via plates and wells), the value must equal that assay's id. A process declared in a registry and referenced from inside an assay (a screen treatment referenced from a well) must name that assay.""", json_schema_extra = { "linkml_meta": {'annotations': {'jerm_range': {'tag': 'jerm_range', 'value': 'jerm:Assay'},
                         'must_match_embedding_parent': {'tag': 'must_match_embedding_parent',
                                                         'value': True}},
         'domain_of': ['MIMAssayReferenceMixin'],
         'instantiates': ['mim:JermRangeMetadata', 'mim:BackReferenceMetadata'],
         'slot_uri': 'jerm:isPartOf'} })


class MIMParameterSpecification(MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:ParameterSpecification',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/parameter_specification',
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin']})

    parameter_term: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term defining the protocol or process parameter.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMParameterSpecification'], 'slot_uri': 'mim:hasParameterTerm'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })


class MIMMaterial(MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin, MIMProvenanceMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'abstract': True,
         'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Material_entity',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/material',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMProvenanceMixin',
                    'MIMCommentedMixin']})

    material_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term classifying the biological or experimental material.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMMaterial'],
         'recommended': True,
         'slot_uri': 'mim:hasMaterialType'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })


class MIMSample(MIMMaterial, MIMExternalReferencesMixin, MIMSeekIDMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Sample',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/sample',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMSeekIDMixin', 'MIMExternalReferencesMixin']})

    derived_from: Optional[list[str]] = Field(default=None, description="""Material from which the sample was derived.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSample'], 'slot_uri': 'jerm:isDerivedFrom'} })
    organism: Optional[str] = Field(default=None, description="""Organism associated with the sample.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSample'], 'slot_uri': 'mim:hasOrganism'} })
    strain: Optional[str] = Field(default=None, description="""Reference to the strain of the organism from which the sample was obtained. Strains are declared under organisms[].strains in the package.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSample'], 'slot_uri': 'mim:hasStrain'} })
    characteristics: Optional[list[MIMSampleCharacteristicValue]] = Field(default=None, description="""Characteristic values recorded for the sample.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSample'], 'slot_uri': 'jerm:hasCharacteristics'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    material_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term classifying the biological or experimental material.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMMaterial'],
         'recommended': True,
         'slot_uri': 'mim:hasMaterialType'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })


class MIMParameterValue(MIMAssignedValueMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:ParameterValue',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/parameter_value',
         'mixins': ['MIMAssignedValueMixin']})

    specification: str = Field(default=..., description="""Reference to the parameter specification defining this parameter.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMParameterValue'], 'slot_uri': 'mim:hasSpecification'} })
    assigned_value: Union[MIMQuantityValue,MIMCategoricalValue,MIMDateValue,MIMTextValue] = Field(default=..., description="""Typed value assigned to the parameter during process execution, or to the sample characteristic.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMAssignedValueMixin'], 'slot_uri': 'mim:hasAssignedValue'} })


class MIMMeasurement(MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin, MIMProvenanceMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:Measurement',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/measurement',
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMProvenanceMixin']})

    measurement_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term classifying the measured variable or property.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMMeasurement'], 'slot_uri': 'mim:hasMeasurementType'} })
    measured_value: Optional[Union[MIMQuantityValue,MIMCategoricalValue,MIMDateValue,MIMTextValue]] = Field(default=None, description="""Typed measurement value (quantity, categorical, date, or text).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMMeasurement'], 'slot_uri': 'mim:hasMeasuredValue'} })
    attribution: Optional[list[str]] = Field(default=None, description="""Agents credited with recording or generating the measurement.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMMeasurement'], 'slot_uri': 'prov:wasAttributedTo'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })


class MIMSampleCharacteristicValue(MIMAssignedValueMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Characteristics_for_sample',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/sample_characteristic_value',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMAssignedValueMixin']})

    definition: str = Field(default=..., description="""Reference (by id) to the characteristic definition specifying what property is recorded. Definitions are declared once in the package registry sample_characteristic_definitions.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSampleCharacteristicValue'], 'slot_uri': 'mim:hasDefinition'} })
    assigned_value: Union[MIMQuantityValue,MIMCategoricalValue,MIMDateValue,MIMTextValue] = Field(default=..., description="""Typed value assigned to the parameter during process execution, or to the sample characteristic.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMAssignedValueMixin'], 'slot_uri': 'mim:hasAssignedValue'} })


class MIMStudyDesign(MIMContributorsMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMIdentifiedMixin, MIMProvenanceMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:StudyDesign',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/study_design',
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMProvenanceMixin',
                    'MIMContributorsMixin']})

    design_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term classifying the experimental study design.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMStudyDesign'], 'slot_uri': 'mim:hasDesignType'} })
    factors: Optional[list[str]] = Field(default=None, description="""Experimental factors varied or controlled across the study design.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMStudyDesign'], 'slot_uri': 'mim:hasFactors'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })


class MIMStudy(MIMExternalReferencesMixin, MIMLicenseMixin, MIMFundingMixin, MIMPublicationsMixin, MIMContributorsMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMInternalIdMixin, MIMSeekIDMixin, MIMIdentifiedMixin, MIMProvenanceMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Study',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/study',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMInternalIdMixin',
                    'MIMProvenanceMixin',
                    'MIMSeekIDMixin',
                    'MIMContributorsMixin',
                    'MIMExternalReferencesMixin',
                    'MIMFundingMixin',
                    'MIMLicenseMixin',
                    'MIMPublicationsMixin']})

    submission_accession_number: Optional[str] = Field(default=None, description="""Public repository accession number assigned to the study submission.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMStudy'], 'slot_uri': 'mim:hasSubmissionAccessionNumber'} })
    submission_doi: Optional[str] = Field(default=None, description="""Digital Object Identifier (DOI) URI for the deposited study dataset.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMStudy'], 'slot_uri': 'mim:hasSubmissionDoi'} })
    keywords: Optional[list[str]] = Field(default=None, description="""Descriptive keywords or subject tags characterizing the study.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMStudy'], 'slot_uri': 'mim:hasKeywords'} })
    study_type: Optional[MIMOntologyTerm] = Field(default=None, description="""Ontology term classifying the type of study.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMStudy'], 'slot_uri': 'mim:hasStudyType'} })
    design: Optional[MIMStudyDesign] = Field(default=None, description="""Embedded experimental design specification for this study.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMStudy'], 'slot_uri': 'mim:hasDesign'} })
    assays: Optional[list[Union[MIMAssay,MIMScreen]]] = Field(default=None, description="""Embedded assays and domain-profile screens conducted within this study.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasPart'],
         'domain_of': ['MIMStudy'],
         'slot_uri': 'mim:hasAssays'} })
    related_studies: Optional[list[str]] = Field(default=None, description="""References to related studies within or across investigations.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMStudy'], 'slot_uri': 'mim:hasRelatedStudies'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    internal_id: Optional[str] = Field(default=None, description="""Internal experimental or ELN identifier of the record, kept as written (for example the MIHCSME Investigation, Study or Assay internal ID).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMInternalIdMixin'], 'slot_uri': 'jerm:labInternalID'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    external_references: Optional[list[MIMExternalReference]] = Field(default=None, description="""External repository or database cross-references for this record (e.g., IDR plate or well IDs; PubChem CID, ChEBI ID, or CAS number for a reagent).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMExternalReferencesMixin'],
         'slot_uri': 'mim:hasExternalReferences'} })
    funding: Optional[list[str]] = Field(default=None, description="""Funding awards supporting this project, investigation, or study.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMFundingMixin'], 'slot_uri': 'mim:hasFunding'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })
    publications: Optional[list[str]] = Field(default=None, description="""Publications associated with this investigation or study.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMPublicationsMixin'],
         'slot_uri': 'mim:hasPublications'} })


class MIMInvestigation(MIMFundingMixin, MIMPublicationsMixin, MIMContributorsMixin, MIMCommentedMixin, MIMDescribedMixin, MIMNamedMixin, MIMInternalIdMixin, MIMSeekIDMixin, MIMIdentifiedMixin, MIMProvenanceMixin):
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'annotations': {'aligned_standards': {'tag': 'aligned_standards',
                                               'value': 'JERM'},
                         'alignment_status': {'tag': 'alignment_status',
                                              'value': 'aligned_with_mim_extensions'}},
         'class_uri': 'jerm:Investigation',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/foundation/investigation',
         'instantiates': ['mim:AlignmentMetadata'],
         'mixins': ['MIMIdentifiedMixin',
                    'MIMNamedMixin',
                    'MIMDescribedMixin',
                    'MIMCommentedMixin',
                    'MIMInternalIdMixin',
                    'MIMProvenanceMixin',
                    'MIMSeekIDMixin',
                    'MIMContributorsMixin',
                    'MIMFundingMixin',
                    'MIMPublicationsMixin']})

    studies: Optional[list[MIMStudy]] = Field(default=None, description="""Scientific studies grouped under this investigation.""", json_schema_extra = { "linkml_meta": {'broad_mappings': ['jerm:hasPart'],
         'domain_of': ['MIMInvestigation'],
         'slot_uri': 'mim:hasStudies'} })
    contact_person: Optional[str] = Field(default=None, description="""Primary contact person for this investigation.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMInvestigation'], 'slot_uri': 'mim:hasContactPerson'} })
    id: str = Field(default=..., description="""Identifier of the record. The software that creates the record fills it in (for example the MIM Portal or the HCS workbook reader); researchers do not enter it. It is a URI or CURIE, unique and stable (it stays the same when the record changes), in a namespace the data provider controls or a urn:uuid: URI, and never under mim:, the namespace of the schema's own terms. Records refer to each other by it. External identifiers, such as an ORCID, a ROR identifier, a DOI or a SEEK or OMERO URL, have their own slots and are not repeated here.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    internal_id: Optional[str] = Field(default=None, description="""Internal experimental or ELN identifier of the record, kept as written (for example the MIHCSME Investigation, Study or Assay internal ID).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMInternalIdMixin'], 'slot_uri': 'jerm:labInternalID'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    seek_id: Optional[str] = Field(default=None, description="""SEEK identifier for the entity (e.g., https://www.ebi.ac.uk/seek/projects/1).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMSeekIDMixin'], 'slot_uri': 'jerm:seekID'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })
    funding: Optional[list[str]] = Field(default=None, description="""Funding awards supporting this project, investigation, or study.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMFundingMixin'], 'slot_uri': 'mim:hasFunding'} })
    publications: Optional[list[str]] = Field(default=None, description="""Publications associated with this investigation or study.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMPublicationsMixin'],
         'slot_uri': 'mim:hasPublications'} })


class MIMHCSPackage(MIMPackage):
    """
    Root object for an HCS metadata package. Extends MIMPackage with reusable imaging and screening registries; store MIMImageData objects in image_data_files and non-image files (such as library manifests or SOPs) in inherited data_files, and declare each distinct treatment once in screen_treatments. The integrity check reports image data or a screen treatment declared anywhere else.
    """
    linkml_meta: ClassVar[LinkMLMeta] = LinkMLMeta({'class_uri': 'mim:HCSPackage',
         'extra_slots': {'allowed': True},
         'from_schema': 'https://w3id.org/mim/schemas/0.1.0/profiles/bioimaging/hcs'})

    imaging_instruments: Optional[list[MIMImagingInstrument]] = Field(default=None, description="""Reusable microscope and optical hardware configurations referenced by image acquisitions.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMHCSPackage'], 'slot_uri': 'mim:hasImagingInstruments'} })
    image_data_files: Optional[list[MIMImageData]] = Field(default=None, description="""Registry of MIMImageData files referenced by wells and acquisition processes.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMHCSPackage'], 'slot_uri': 'mim:hasImageDataFiles'} })
    screening_libraries: Optional[list[MIMScreeningLibrary]] = Field(default=None, description="""Reusable perturbation library metadata referenced by screens.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMHCSPackage'], 'slot_uri': 'mim:hasScreeningLibraries'} })
    screening_reagents: Optional[list[MIMScreeningReagent]] = Field(default=None, description="""Reusable perturbation reagent definitions referenced by MIMScreenTreatment records.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMHCSPackage'], 'slot_uri': 'mim:hasScreeningReagents'} })
    screen_treatments: Optional[list[MIMScreenTreatment]] = Field(default=None, description="""Registry of screen treatments. Each distinct treatment (reagent, dose, duration, vehicle and protocol) is declared once and referenced from every well it was applied to. A shared record describes what was applied, not one treatment event, so it has no performed_on or performers.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMHCSPackage'], 'slot_uri': 'mim:hasScreenTreatments'} })
    project: MIMProject = Field(default=..., description="""Embedded top-level project hierarchy (investigations, studies, assays, processes).""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasProject'} })
    profile_specific_metadata: Optional[list[MIMProfileSpecificMetadata]] = Field(default=None, description="""Profile-scoped metadata records describing conformance and profile versions.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasProfileSpecificMetadata'} })
    agents: Optional[list[Union[MIMSoftwareAgent,MIMInstitution,MIMDepartment,MIMGroup,MIMPerson]]] = Field(default=None, description="""Registry of reusable agent records (persons, departments, groups, software) referenced by ID. Institutions are agents too, but are declared in institutions.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasAgents'} })
    institutions: Optional[list[MIMInstitution]] = Field(default=None, description="""Registry of reusable institution records referenced by ID, for example from affiliations, funders, projects, or contributors.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMProject'], 'slot_uri': 'mim:hasInstitutions'} })
    protocols: Optional[list[Union[MIMProtocol,MIMSOP]]] = Field(default=None, description="""Registry of reusable protocol and SOP records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasProtocols'} })
    samples: Optional[list[MIMSample]] = Field(default=None, description="""Registry of reusable biological or experimental sample records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMAssay'], 'slot_uri': 'mim:hasSamples'} })
    sample_characteristic_definitions: Optional[list[MIMSampleCharacteristicDefinition]] = Field(default=None, description="""Registry of reusable sample characteristic definitions referenced by ID from samples[].characteristics[].definition.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'],
         'slot_uri': 'mim:hasSampleCharacteristicDefinitions'} })
    organisms: Optional[list[MIMOrganism]] = Field(default=None, description="""Registry of reusable organism and strain records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasOrganisms'} })
    factors: Optional[list[MIMFactor]] = Field(default=None, description="""Registry of reusable experimental factor records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMStudyDesign'], 'slot_uri': 'mim:hasFactors'} })
    publications: Optional[list[MIMPublication]] = Field(default=None, description="""Registry of reusable publication records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMPublicationsMixin'],
         'slot_uri': 'mim:hasPublications'} })
    funding: Optional[list[MIMFunding]] = Field(default=None, description="""Registry of reusable funding award records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage', 'MIMFundingMixin'], 'slot_uri': 'mim:hasFunding'} })
    licenses: Optional[list[MIMLicense]] = Field(default=None, description="""Registry of reusable license records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasLicenses'} })
    data_files: Optional[list[Union[MIMDataFile,MIMImageData]]] = Field(default=None, description="""Registry of reusable digital data file records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasDataFiles'} })
    ontology_sources: Optional[list[MIMOntologySource]] = Field(default=None, description="""Registry of ontology and controlled-vocabulary release metadata referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasOntologySources'} })
    documents: Optional[list[MIMDocument]] = Field(default=None, description="""Registry of reusable document asset records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasDocuments'} })
    models: Optional[list[MIMModel]] = Field(default=None, description="""Registry of reusable computational or mathematical model records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasModels'} })
    presentations: Optional[list[MIMPresentation]] = Field(default=None, description="""Registry of reusable presentation asset records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasPresentations'} })
    workflows: Optional[list[MIMWorkflow]] = Field(default=None, description="""Registry of reusable computational workflow records referenced by ID.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMPackage'], 'slot_uri': 'mim:hasWorkflows'} })
    id: str = Field(default=..., description="""Identifier of the package. The software that writes the package (for example the MIM Portal or the HCS workbook reader) fills it in, as a urn:uuid:<uuid> or as a URI in the namespace where the software is deployed; researchers do not enter it. The schema and profile that the package follows are named in its profile_specific_metadata, not in this identifier.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMIdentifiedMixin'], 'slot_uri': 'mim:hasId'} })
    title: Optional[str] = Field(default=None, description="""Human-readable title or name of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMNamedMixin'], 'slot_uri': 'jerm:title'} })
    description: Optional[str] = Field(default=None, description="""Free-text description of the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMDescribedMixin'], 'slot_uri': 'jerm:description'} })
    version: Optional[str] = Field(default=None, description="""Version string of the entity or artifact.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMVersionedMixin'], 'slot_uri': 'jerm:version'} })
    comments: Optional[list[str]] = Field(default=None, description="""Free-text notes or curator comments associated with the entity.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMCommentedMixin'], 'slot_uri': 'mim:hasComments'} })
    created_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was created.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:createdOn'} })
    modified_on: Optional[datetime ] = Field(default=None, description="""Date and time when the metadata record was last modified.""", json_schema_extra = { "linkml_meta": {'domain_of': ['MIMProvenanceMixin'], 'slot_uri': 'mim:modifiedOn'} })
    license: Optional[str] = Field(default=None, description="""License governing the use, reuse, and distribution of this record and its outputs.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:termsOfDistribution'],
         'domain_of': ['MIMLicenseMixin'],
         'slot_uri': 'mim:hasLicense'} })
    contributors: Optional[list[MIMContribution]] = Field(default=None, description="""Agents who contributed to this record, each with the roles the agent had in it, for example creating or curating a research asset, or designing or carrying out a study, assay, or investigation.""", json_schema_extra = { "linkml_meta": {'close_mappings': ['jerm:hasContributor'],
         'domain_of': ['MIMContributorsMixin'],
         'slot_uri': 'mim:hasContributors'} })


# Model rebuild
# see https://pydantic-docs.helpmanual.io/usage/models/#rebuilding-a-model
MIMProvenanceMixin.model_rebuild()
MIMIdentifiedMixin.model_rebuild()
MIMSeekIDMixin.model_rebuild()
MIMInternalIdMixin.model_rebuild()
MIMNamedMixin.model_rebuild()
MIMDescribedMixin.model_rebuild()
MIMCommentedMixin.model_rebuild()
MIMVersionedMixin.model_rebuild()
MIMCatalogItemMixin.model_rebuild()
MIMManufacturerMixin.model_rebuild()
MIMProfileSpecificMetadata.model_rebuild()
MIMAgent.model_rebuild()
MIMSoftwareAgent.model_rebuild()
MIMContributorsMixin.model_rebuild()
MIMContribution.model_rebuild()
MIMInstitution.model_rebuild()
MIMPartOfMixin.model_rebuild()
MIMDepartment.model_rebuild()
MIMGroup.model_rebuild()
MIMPerson.model_rebuild()
MIMFileMixin.model_rebuild()
MIMFormatMixin.model_rebuild()
MIMFileFormat.model_rebuild()
MIMFactor.model_rebuild()
MIMValue.model_rebuild()
MIMAssignedValueMixin.model_rebuild()
MIMOntologyTerm.model_rebuild()
MIMUnitMixin.model_rebuild()
MIMSampleCharacteristicDefinition.model_rebuild()
MIMQuantityValue.model_rebuild()
MIMCategoricalValue.model_rebuild()
MIMDateValue.model_rebuild()
MIMTextValue.model_rebuild()
MIMOntologySource.model_rebuild()
MIMPublicationsMixin.model_rebuild()
MIMFunding.model_rebuild()
MIMFundingMixin.model_rebuild()
MIMProject.model_rebuild()
MIMLicense.model_rebuild()
MIMLicenseMixin.model_rebuild()
MIMPackage.model_rebuild()
MIMOrganism.model_rebuild()
MIMStrain.model_rebuild()
MIMImagingChannel.model_rebuild()
MIMAssayReferenceMixin.model_rebuild()
MIMReplicateMixin.model_rebuild()
MIMSitesPerWellMixin.model_rebuild()
MIMScreeningLibrary.model_rebuild()
MIMExternalReference.model_rebuild()
MIMExternalReferencesMixin.model_rebuild()
MIMProtocolComponent.model_rebuild()
MIMHardwareComponent.model_rebuild()
MIMSoftwareComponent.model_rebuild()
MIMReagentComponent.model_rebuild()
MIMAsset.model_rebuild()
MIMProtocol.model_rebuild()
MIMDataFile.model_rebuild()
MIMDocument.model_rebuild()
MIMModel.model_rebuild()
MIMPresentation.model_rebuild()
MIMSOP.model_rebuild()
MIMWorkflow.model_rebuild()
MIMPublication.model_rebuild()
MIMImageData.model_rebuild()
MIMImagingInstrument.model_rebuild()
MIMAssay.model_rebuild()
MIMPlate.model_rebuild()
MIMWell.model_rebuild()
MIMScreen.model_rebuild()
MIMProcess.model_rebuild()
MIMTreatment.model_rebuild()
MIMImageAcquisition.model_rebuild()
MIMScreeningReagent.model_rebuild()
MIMSiRNADuplex.model_rebuild()
MIMScreenTreatment.model_rebuild()
MIMParameterSpecification.model_rebuild()
MIMMaterial.model_rebuild()
MIMSample.model_rebuild()
MIMParameterValue.model_rebuild()
MIMMeasurement.model_rebuild()
MIMSampleCharacteristicValue.model_rebuild()
MIMStudyDesign.model_rebuild()
MIMStudy.model_rebuild()
MIMInvestigation.model_rebuild()
MIMHCSPackage.model_rebuild()
