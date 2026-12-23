#!/usr/bin/env python3
"""Regenerate the bundled Pydantic models in ``mim_schema/models.py``.

Every MIM class allows extra slots (``extra_slots: {allowed: true}``), so the
models are generated with ``--extra-fields allow``; with the generator default
(``forbid``) Pydantic would reject instances that ``linkml-validate`` accepts.

The schema path recorded in the generated metadata is normalized to POSIX form
so the file is identical whether it is generated on Windows or Linux.

``tests/test_models.py`` fails when the models no longer match the schema;
run this script after every schema change.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "mim_schema" / "models.py"


def main() -> int:
    source = subprocess.check_output(
        ["gen-pydantic", "--extra-fields", "allow", "schemas/mim.yaml"],
        cwd=ROOT,
        text=True,
        encoding="utf-8",
    )
    source = source.replace("'source_file': 'schemas\\\\mim.yaml'", "'source_file': 'schemas/mim.yaml'")
    OUTPUT.write_text(source, encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
