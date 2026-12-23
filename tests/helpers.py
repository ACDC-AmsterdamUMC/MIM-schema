"""Paths and small builders shared by the tests."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas" / "mim.yaml"
# Five wells of one MIHCSME screen, generated from its MIHCSME workbook; the data owner's email is replaced.
TEST_PACKAGE = ROOT / "tests" / "data" / "20230120_V3h_LEI-MIHCSME_iMV01sMV03aMV01_MIM_subset.yaml"

AGENT = {"id": "ex:alice", "agent_type": "MIMPerson", "title": "Alice"}


def codes(issues) -> list[str]:
    return sorted(issue.code for issue in issues)


def package(**registries) -> dict:
    """A minimal valid MIMPackage, plus the given top-level keys."""
    pkg = {"id": "ex:pkg", "project": {"id": "ex:project"}}
    pkg.update(registries)
    return pkg


def project_with_assays(*assays) -> dict:
    return {
        "id": "ex:project",
        "investigations": [{"id": "ex:inv", "studies": [{"id": "ex:study", "assays": list(assays)}]}],
    }


def hcs_package(well_overrides: dict | None = None, treatment_assay: str | None = "ex:screen") -> dict:
    """A minimal valid MIMHCSPackage with one screen, plate and well, and one treatment the well references."""
    treatment = {"id": "ex:treatment"}
    if treatment_assay is not None:
        treatment["assay_reference"] = treatment_assay
    well = {
        "id": "ex:well",
        "well_address": "B03",
        "row_coordinate": "B",
        "column_coordinate": 3,
        "treatments": ["ex:treatment"],
    }
    well.update(well_overrides or {})
    screen = {
        "id": "ex:screen",
        "assay_category": "MIMScreen",
        "study_reference": "ex:study",
        "plates": [{"id": "ex:plate", "wells": [well]}],
    }
    return {"id": "ex:pkg", "project": project_with_assays(screen), "screen_treatments": [treatment]}
