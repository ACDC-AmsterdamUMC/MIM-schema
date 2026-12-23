#!/usr/bin/env python3
"""Check identifier uniqueness and cross-references in MIM instance files.

Run this next to ``linkml-validate``: the validator checks the shape of each
object, this script checks the links between objects (duplicate ids, dangling or
wrongly typed references, back-references that disagree with the embedding
parent, HCS registry placement, well coordinates). Keys that the schema does
not define are reported as warnings; they are valid because every MIM class
allows extra slots, but they are often typos.

Examples:
    python scripts/check_instance_integrity.py -C MIMHCSPackage examples/bioimaging/hcs/*_MIM*.yaml
    python scripts/check_instance_integrity.py --strict my_package.yaml

Exit status: 0 when no errors were found (warnings allowed unless --strict), 1 otherwise.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml
from linkml_runtime import SchemaView

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from mim_schema.integrity import IntegrityChecker, summarize  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+", type=Path, help="YAML or JSON instance files")
    parser.add_argument("-s", "--schema", type=Path, default=REPO_ROOT / "schemas" / "mim.yaml")
    parser.add_argument("-C", "--target-class", default="MIMPackage")
    parser.add_argument("--strict", action="store_true", help="report warnings as errors")
    parser.add_argument("--max-issues", type=int, default=50, help="issues printed per file (0 = all)")
    args = parser.parse_args()

    checker = IntegrityChecker(SchemaView(str(args.schema)))
    failed = False
    for path in args.files:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        issues = checker.check(data, args.target_class, strict=args.strict)
        errors, warnings = summarize(issues)
        shown = issues if args.max_issues == 0 else issues[: args.max_issues]
        for issue in shown:
            print(f"{path}: {issue}")
        if len(shown) < len(issues):
            print(f"{path}: ... {len(issues) - len(shown)} more issue(s) not shown")
        print(f"{path}: {errors} error(s), {warnings} warning(s)")
        failed = failed or errors > 0
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
