#!/usr/bin/env python3
"""Smoke-test generated Pydantic and Python models.

This catches runtime regressions that a compile-only CI step misses, especially
around type-designator slots and enum-valued discriminators.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

from linkml_runtime.loaders import yaml_loader

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas" / "mim.yaml"
MERGED = ROOT / "build" / "mim.merged.yaml"
EXAMPLE = ROOT / "tests" / "data" / "20230120_V3h_LEI-MIHCSME_iMV01sMV03aMV01_MIM_subset.yaml"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load generated module from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def generate(command: list[str]) -> str:
    return subprocess.check_output(command, cwd=ROOT, text=True)


def main() -> int:
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_merged_schema.py")],
        cwd=ROOT,
        check=True,
    )

    with tempfile.TemporaryDirectory(prefix="mim_smoke_") as tmp_dir:
        tmp = Path(tmp_dir)

        # Pydantic runtime
        pydantic_path = tmp / "mim_pydantic.py"
        pydantic_path.write_text(
            generate(["gen-pydantic", "--extra-fields", "allow", str(SCHEMA)]), encoding="utf-8"
        )
        pydantic = load_module(pydantic_path, "mim_pydantic_smoke")

        pydantic_quantity = pydantic.MIMQuantityValue(numeric_value=1.5)
        assert str(pydantic_quantity.value_type) == "MIMQuantityValue"

        pydantic_file = pydantic.MIMDataFile(id="file-1")
        assert pydantic_file.asset_type == "MIMDataFile"

        pydantic_component = pydantic.MIMHardwareComponent(id="instrument-1")
        assert pydantic_component.component_type == "MIMHardwareComponent"

        # Every class allows extra slots; the Pydantic models must accept them too.
        pydantic_project = pydantic.MIMProject(id="project-1", lab_notebook_page="p. 12")
        assert pydantic_project.model_extra == {"lab_notebook_page": "p. 12"}

        # Python dataclass runtime
        python_path = tmp / "mim_generated.py"
        python_path.write_text(generate(["gen-python", str(MERGED)]), encoding="utf-8")
        python_model = load_module(python_path, "mim_python_smoke")

        # The generated source must not contain the "unknown_<designator>"
        # attributes that the legacy SchemaLoader produced for class-local
        # attributes (fixed by build_merged_schema.py converting them to slots).
        assert "unknown_" not in python_path.read_text(encoding="utf-8")

        # value_type, asset_type and component_type are required designators:
        # the dataclasses (like JSON Schema) require them to be supplied.
        python_quantity = python_model.MIMQuantityValue(numeric_value=1.5, value_type="MIMQuantityValue")
        assert str(python_quantity.value_type) == "MIMQuantityValue"
        python_text = python_model.MIMValue(value_type="MIMTextValue", text_value="x")
        assert type(python_text).__name__ == "MIMTextValue"

        python_file = python_model.MIMDataFile(id="file-1", asset_type="MIMDataFile")
        assert python_file.asset_type == "MIMDataFile"
        python_image = python_model.MIMImageData(id="img-1", asset_type="MIMImageData")
        assert python_image.asset_type == "MIMImageData"

        python_component = python_model.MIMHardwareComponent(id="instrument-1", component_type="MIMHardwareComponent")
        assert python_component.component_type == "MIMHardwareComponent"
        python_reagent = python_model.MIMScreeningReagent(id="rgt-1", component_type="MIMScreeningReagent")
        assert python_reagent.component_type == "MIMScreeningReagent"

        # assay_category and process_type are optional designators (ifabsent).
        assert python_model.MIMScreen(id="screen-1").assay_category == "MIMScreen"
        assert python_model.MIMImageAcquisition(id="acq-1").process_type == "MIMImageAcquisition"
        assert python_model.MIMScreenTreatment(id="trt-1").process_type == "MIMScreenTreatment"

        # slot_usage narrowing of an inherited slot (MIMScreenTreatment.reagent).
        treatment = python_model.MIMScreenTreatment(id="trt-2", reagent="rgt-1")
        assert type(treatment.reagent).__name__ == "MIMScreeningReagentId"

        # A complete example instance loads with correct polymorphic dispatch.
        package = yaml_loader.load(str(EXAMPLE), target_class=python_model.MIMHCSPackage)
        screen = package.project.investigations[0].studies[0].assays[0]
        assert type(screen).__name__ == "MIMScreen"
        assert type(screen.processes[0]).__name__ == "MIMImageAcquisition"
        # Wells reference the treatments declared once in screen_treatments.
        assert type(package.screen_treatments[0]).__name__ == "MIMScreenTreatment"
        assert type(screen.plates[0].wells[0].treatments[0]).__name__ == "MIMScreenTreatmentId"
        assert type(package.image_data_files[0]).__name__ == "MIMImageData"

    print("Generated Pydantic and Python runtime smoke tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
